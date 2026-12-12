"""Vision-based past-test importer: serve real papers WHOLE, with their images.

The text importer (`past_test_import.parse_items`) reads `pypdf` text only. That drops what
makes some events hard: specimen-photo stations (the photo is the question), and multiple
choice whose key is marked only by formatting (bold / circle / colour), which text extraction
cannot see. Here every PDF page is rendered to an image and read by a vision model, so the
model sees the photos, the layout and the key's visual marks.

Design points that keep the output honest:

  * **Figures are measured, not guessed.** Embedded image objects and their page bounding
    boxes come from the PDF itself. Each is tagged on the page image shown to the model
    ("p3.F2"); the model only says which tags belong to which item. Crops are cut from a
    render at the measured bbox, so a figure is the real pixels of the real photo.
  * **Stems are checked against the text layer.** The model is asked to quote verbatim; the
    quote is verified against the page text wherever the PDF has text. A stem that is not a
    near-substring is held as a draft, never served.
  * **Completeness is enforced.** Extracted points are compared with the paper's own stated
    total; under 90% the build is refused.
  * **Serving is not decided here.** Items become the same dicts `build_questions` consumes,
    so answer_confidence / is_gradeable / classify_exam still decide what is served.
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

LICENSE_NOTE = "from published past test — internal practice use"
PROMPT_VERSION = "vision-import-v1"
VISION_IMPORT_VERSION = 1   # bump when extraction/build semantics change; part of idempotence
COVERAGE_FLOOR = 0.90
TYPES = {"identify", "classify", "single_choice", "short_answer", "numeric", "ranking"}

MODEL_SCALE = 1.5        # page render shown to the model
CROP_SCALE = 2.5         # render the figure crops are cut from
WINDOW_PAGES = 3         # new pages per extraction call (plus one context page)
MIN_FIGURE_PT = 45       # smaller embedded images are icons / bullets
MAX_PAGE_FRACTION = 0.92  # an image covering the whole page is a scan, not a figure


class VisionProvider(Protocol):
    def generate_json_vision(self, system: str, user: str, images: list[bytes], **kw): ...


# --------------------------------------------------------------------------- rendering

@dataclass
class FigureBox:
    page: int                      # 1-based
    tag: str                       # "p3.F2"
    bbox: tuple[float, float, float, float]   # PDF points, origin bottom-left
    kind: str = "embedded"         # embedded | crop
    specimen_label: str = ""       # caption such as "1A", filled in from the model's reading
    path: str = ""
    sha256: str = ""
    width: int = 0
    height: int = 0


@dataclass
class PageRender:
    page: int
    width_pt: float
    height_pt: float
    text: str
    png: bytes                     # tagged, shown to the model
    figures: list[FigureBox] = field(default_factory=list)


def _norm_tokens(text: str) -> list[str]:
    text = unicodedata.normalize("NFKD", text or "").replace("\u200b", "")  # subscripts -> digits
    return re.findall(r"[a-z0-9]+", text.lower())


def render_pdf(pdf_bytes: bytes, tag_figures: bool = True) -> list[PageRender]:
    """Render each page for the model and measure its embedded images.

    Needs `pypdfium2` (pinned in pyproject). Images that recur at the same place on 3+ pages
    are letterhead/furniture and are not tagged.
    """
    import pypdfium2 as pdfium
    import pypdfium2.raw as raw
    from PIL import Image, ImageDraw, ImageFont

    doc = pdfium.PdfDocument(pdf_bytes)
    raw_boxes: list[list[tuple]] = []
    sizes: list[tuple[float, float]] = []
    for index in range(len(doc)):
        page = doc[index]
        w, h = page.get_size()
        sizes.append((w, h))
        boxes = []
        for obj in page.get_objects(filter=[raw.FPDF_PAGEOBJ_IMAGE]):
            l, b, r, t = obj.get_bounds()
            if (r - l) < MIN_FIGURE_PT or (t - b) < MIN_FIGURE_PT:
                continue
            if (r - l) * (t - b) > MAX_PAGE_FRACTION * w * h:
                continue
            boxes.append((l, b, r, t))
        raw_boxes.append(boxes)
    recurring = Counter(tuple(round(v / 4) for v in box) for boxes in raw_boxes for box in boxes)

    pages: list[PageRender] = []
    for index in range(len(doc)):
        page = doc[index]
        w, h = sizes[index]
        text = page.get_textpage().get_text_range()
        image = page.render(scale=MODEL_SCALE).to_pil().convert("RGB")
        figures: list[FigureBox] = []
        keep = [b for b in raw_boxes[index]
                if recurring[tuple(round(v / 4) for v in b)] < 3 or len(doc) < 3]
        # reading order: top-to-bottom, then left-to-right, so F1.. follow the page
        keep.sort(key=lambda b: (-round(b[3] / 20), b[0]))
        for n, box in enumerate(keep, 1):
            figures.append(FigureBox(page=index + 1, tag=f"p{index + 1}.F{n}", bbox=box))
        if tag_figures and figures:
            draw = ImageDraw.Draw(image)
            try:
                font = ImageFont.load_default(size=16)
            except TypeError:                  # very old Pillow
                font = ImageFont.load_default()
            for fig in figures:
                l, b, r, t = fig.bbox
                x, y = l * MODEL_SCALE, (h - t) * MODEL_SCALE
                label = fig.tag
                draw.rectangle([x, y, x + 8 * len(label) + 10, y + 20], fill=(220, 0, 0))
                draw.text((x + 4, y + 1), label, fill=(255, 255, 255), font=font)
        buf = io.BytesIO()
        image.save(buf, "PNG", optimize=True)
        pages.append(PageRender(page=index + 1, width_pt=w, height_pt=h, text=text,
                                png=buf.getvalue(), figures=figures))
    return pages


def crop_region(pdf_bytes: bytes, page_no: int, bbox: tuple[float, float, float, float],
                pad_pt: float = 2.0) -> tuple[bytes, int, int]:
    """JPEG crop of a page region (PDF points, origin bottom-left) from a high-res render."""
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(pdf_bytes)
    page = doc[page_no - 1]
    w, h = page.get_size()
    image = page.render(scale=CROP_SCALE).to_pil().convert("RGB")
    l, b, r, t = bbox
    box = (max(0, int((l - pad_pt) * CROP_SCALE)), max(0, int((h - t - pad_pt) * CROP_SCALE)),
           min(image.width, int((r + pad_pt) * CROP_SCALE)),
           min(image.height, int((h - b + pad_pt) * CROP_SCALE)))
    cropped = image.crop(box)
    buf = io.BytesIO()
    cropped.save(buf, "JPEG", quality=86)
    return buf.getvalue(), cropped.width, cropped.height


def stamp_label(jpeg: bytes, label: str) -> bytes:
    """Burn the printed specimen caption ('5C') into the crop's corner.

    The caption is page text next to the photo, not part of it, so a crop shown on its own
    would not say which specimen it is. Only the paper's own printed label is stamped.
    """
    from PIL import Image, ImageDraw, ImageFont
    image = Image.open(io.BytesIO(jpeg)).convert("RGB")
    size = max(18, image.width // 14)
    try:
        font = ImageFont.load_default(size=size)
    except TypeError:
        font = ImageFont.load_default()
    draw = ImageDraw.Draw(image)
    box = draw.textbbox((0, 0), label, font=font)
    w, h = box[2] - box[0] + 14, box[3] - box[1] + 12
    draw.rectangle([0, 0, w, h], fill=(255, 255, 255))
    draw.text((7, 3), label, fill=(0, 0, 0), font=font)
    out = io.BytesIO()
    image.save(out, "JPEG", quality=86)
    return out.getvalue()


# --------------------------------------------------------------------------- prompts

_SYSTEM_ITEMS = (
    "You transcribe Science Olympiad exams from page images into structured items. Return "
    "STRICT JSON {\"stated_total_points\": number|null, \"sections\": [{\"name\": str, "
    "\"stated_points\": number|null}], \"items\": [...]}. "
    "You see consecutive pages; each embedded photo/figure carries a red tag like 'p3.F2'. "
    "Page numbers are given in the text before each image. The first image may be marked "
    "CONTEXT ONLY: use it to understand continuing sections, but only emit items whose number "
    "is printed on the NEW pages. Emit one item per smallest answerable unit, in printed "
    "order. If one printed number asks for several separate answers (e.g. 'identify rocks "
    "1A-1F' or 'name the rock and its group'), emit one item per answer, labelled e.g. '1A' "
    "or '1a'/'1b', dividing the points equally. Item fields: "
    "label (string as printed), section (station/part name, e.g. 'Station 1' or 'Part 1'), "
    "type (identify | classify | single_choice | short_answer | numeric | ranking), "
    "stem (the question text copied VERBATIM, character for character as printed, including "
    "punctuation; do not paraphrase, expand or correct. EXCEPTION: when one printed number is "
    "split into several items, write a short sub-question for each, e.g. 'Identify the "
    "rock/mineral shown.' or 'What group is the specimen classified under?', and set "
    "synthetic_stem=true), "
    "synthetic_stem (boolean), "
    "source_quote (the printed text this item is based on, copied VERBATIM; for a split number "
    "the printed instruction, e.g. 'For numbers 1-21, identify the rock/mineral and what group "
    "it is classified under.'; equals stem when the stem is verbatim), "
    "shared_context (verbatim shared lead-in such as 'Questions 33-37 refer to the mineral "
    "below.' or '' ), "
    "choices (array of option texts WITHOUT their letters; [] unless multiple choice), "
    "points (number printed for this item; if only a group total is printed, divide it; null "
    "if nothing is stated), "
    "page (the page number where the item starts), "
    "figure_tags (array of tags like 'p3.F2' of the photos/figures this item needs ON ITS OWN "
    "PAGES; for a specimen-ID item, the one photo above/beside its number; [] if none), "
    "specimen_refs (array of printed specimen captions the item depends on that are on "
    "ANOTHER page, e.g. ['1A','1D'] for 'differentiate Rocks 1A and 1D'; [] otherwise), "
    "crop_boxes (array of {page, box:[x0,y0,x1,y1]} with coordinates 0-1000 of the page "
    "image, ONLY for a figure/diagram/map with no tag, e.g. a vector drawing; [] normally), "
    "captions (array of {tag, label}: for EVERY tagged photo on the NEW pages, the printed "
    "caption/number beside it, e.g. {\"tag\":\"p2.F1\",\"label\":\"1A\"}; put these on the "
    "first item of each page, [] elsewhere). "
    "Never include an answer in the stem. If the page prints the answer next to the question "
    "(an answer-marked copy), still quote only the question. Do not invent items or text. "
    "stated_total_points: the exam's total points if printed anywhere on these pages, else null. "
    "sections: any section/station headings on the NEW pages with their printed point value."
)

_SYSTEM_KEY = (
    "You read a Science Olympiad ANSWER KEY from page images and match it to a list of exam "
    "items. Return STRICT JSON {\"answers\": [...]} with one entry per item you can answer "
    "from these pages (skip items not covered): "
    "{id, answer (string: the official answer text; for a list covering several items such as "
    "'1A: breccia; 1B: arkose' give each item only its own part), "
    "accepted (array of other accepted answers/synonyms stated in the key), "
    "correct_choice (0-based index into the item's choices when it is multiple choice, else null), "
    "evidence (how you know: 'bold', 'circled', 'red text', 'highlight', 'letter printed', "
    "'text answer', ...), certain (true only if the marking is unambiguous), "
    "points (the points the key gives this item, dividing a shared total equally among the "
    "listed items it covers; null if not shown), rubric (grading notes, '' if none)}. "
    "For multiple choice the right option is often marked ONLY visually (bold, circled, "
    "coloured, underlined, a tick) with no printed letter: read that mark. If two options look "
    "marked, or none, set certain=false and correct_choice=null. Never guess from subject knowledge."
)


def _page_blocks(pages: list[PageRender], context_page: int | None = None) -> tuple[str, list[bytes]]:
    lines, images = [], []
    for p in pages:
        note = " (CONTEXT ONLY)" if p.page == context_page else ""
        tags = ", ".join(f.tag for f in p.figures) or "none"
        lines.append(f"IMAGE {len(images) + 1} = PAGE {p.page}{note}; tagged figures: {tags}")
        images.append(p.png)
    return "\n".join(lines), images


# --------------------------------------------------------------------------- model calls

class _Cache:
    def __init__(self, directory: Path | None):
        self.dir = directory
        if directory:
            directory.mkdir(parents=True, exist_ok=True)

    def key(self, system: str, user: str, images: list[bytes], salt: str) -> str:
        h = hashlib.sha256()
        for part in (PROMPT_VERSION, salt, system, user):
            h.update(part.encode())
        for blob in images:
            h.update(hashlib.sha256(blob).digest())
        return h.hexdigest()[:40]

    def get(self, key: str):
        if self.dir and (self.dir / f"{key}.json").exists():
            return json.loads((self.dir / f"{key}.json").read_text())
        return None

    def put(self, key: str, payload: dict) -> None:
        if self.dir:
            (self.dir / f"{key}.json").write_text(json.dumps(payload))


def _call(provider: VisionProvider, cache: _Cache, system: str, user: str,
          images: list[bytes], model: str | None, salt: str = "", retries: int = 2) -> dict:
    key = cache.key(system, user, images, salt + (model or ""))
    hit = cache.get(key)
    if hit is not None:
        return hit
    last: Exception | None = None
    for _ in range(retries + 1):
        try:
            result = provider.generate_json_vision(system, user, images, model=model)
            payload = result.payload
            if isinstance(payload, dict):
                cache.put(key, payload)
                return payload
        except Exception as exc:       # model/transport errors: retry, then surface
            last = exc
    raise RuntimeError(f"vision call failed after retries: {last}")


# --------------------------------------------------------------------------- pure logic

def stem_verbatim_score(stem: str, page_text: str) -> float:
    """Fraction of the stem's word 3-grams found in the page text (1.0 = verbatim).

    Tolerant of whitespace, case, punctuation and ligature differences, which is all a text
    layer vs a transcription legitimately differ by. A paraphrase or a hallucinated stem
    scores low.
    """
    s, t = _norm_tokens(stem), _norm_tokens(page_text)
    if not s:
        return 0.0
    if len(s) < 3:
        return 1.0 if " ".join(s) in " ".join(t) else 0.0
    grams = {tuple(t[i:i + 3]) for i in range(len(t) - 2)}
    want = [tuple(s[i:i + 3]) for i in range(len(s) - 2)]
    return sum(1 for g in want if g in grams) / len(want)


def has_text_layer(page_text: str) -> bool:
    return len(_norm_tokens(page_text)) >= 12


def check_verbatim(items: list[dict], pages: list[PageRender], threshold: float = 0.8) -> None:
    """Annotate each item with verbatim_score / verbatim_ok using page text where it exists.

    The model's `page` is a hint, not trusted: the stem is searched on its stated page and its
    neighbours first, then on every page (a wrong page number must not fail a real quote).
    """
    by_page = {p.page: p for p in pages}
    textual = [p for p in pages if has_text_layer(p.text)]
    for item in items:
        stem = (item.get("source_quote") or item.get("stem", "")) if item.get("synthetic_stem") \
            else item.get("stem", "")
        page = item.get("page")
        near = [by_page[n] for n in (page, (page or 0) + 1, (page or 0) - 1) if n in by_page]
        near_text = " ".join(p.text for p in near if has_text_layer(p.text))
        if not textual:
            item["verbatim_score"], item["verbatim_ok"] = None, None   # nothing to check against
            continue
        score = stem_verbatim_score(stem, near_text) if near_text else 0.0
        if score < threshold:
            for i, pg in enumerate(textual):
                pair = pg.text + " " + (textual[i + 1].text if i + 1 < len(textual) else "")
                score = max(score, stem_verbatim_score(stem, pair))
        item["verbatim_score"] = round(score, 3)
        item["verbatim_ok"] = score >= threshold


def answer_leaks_into_stem(stem: str, answer: str) -> bool:
    a, s = _norm_tokens(answer), _norm_tokens(stem)
    if not a or len("".join(a)) < 4:
        return False
    joined_s = " ".join(s)
    return " ".join(a) in joined_s


def completeness(items: list[dict], stated_total: float | None,
                 floor: float = COVERAGE_FLOOR) -> dict:
    """Is the paper whole? Refuse under `floor`.

    Basis 1 (preferred): extracted points against the paper's own stated total.
    Basis 2 (when the paper prints no total, e.g. a blank 'Total: ___/'): the paper's own
    numbering — distinct printed item numbers present against the highest number printed,
    with every gap listed. Items whose points were not stated count 1 and are reported.
    """
    kept = [i for i in items if (i.get("stem") or "").strip()]
    pts = sum(float(i.get("points") or 0) for i in kept)
    assumed = sum(1 for i in kept if i.get("points_assumed"))
    labels = [str(i.get("label") or "") for i in kept]
    nums = sorted({int(m.group(1)) for l in labels if (m := re.match(r"^\s*(\d+)", l))})
    top = nums[-1] if nums else 0
    missing = [n for n in range(1, top + 1) if n not in nums]
    if stated_total:
        coverage, basis = pts / stated_total, "points"
    elif top:
        coverage, basis = len(nums) / top, "numbering"
    else:
        coverage, basis = None, "none"
    ok = coverage is not None and coverage >= floor
    return {
        "items": len(kept), "extracted_points": round(pts, 2), "points_assumed_items": assumed,
        "stated_total_points": stated_total, "highest_item_number": top,
        "distinct_numbers": len(nums), "basis": basis,
        "coverage": round(coverage, 4) if coverage is not None else None,
        "ok": ok, "floor": floor, "missing_item_numbers": missing,
        "reason": ("" if ok else
                   "no stated total and no numbered items; pass --total-points" if coverage is None
                   else f"{basis} coverage {coverage:.0%} < {floor:.0%} "
                        f"(extracted {pts:g} points, stated {stated_total})"),
    }


def figure_manifest(figures: list[FigureBox], paper: str, pdf_name: str, slug: str) -> dict:
    """Manifest recording where each saved figure came from (see media/<slug>-real/)."""
    return {
        "paper": paper, "source_pdf": pdf_name, "event_slug": slug,
        "license": LICENSE_NOTE, "prompt_version": PROMPT_VERSION,
        "figures": [{
            "id": f.tag, "file": Path(f.path).name, "url": f"/static/media/{slug}-real/{Path(f.path).name}",
            "page": f.page, "bbox_pt": [round(v, 1) for v in f.bbox], "kind": f.kind,
            "specimen_label": f.specimen_label, "sha256": f.sha256,
            "width": f.width, "height": f.height,
            "source_paper": paper, "license": LICENSE_NOTE,
        } for f in figures],
    }


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60] or "paper"


# --------------------------------------------------------------------------- extraction

@dataclass
class Extraction:
    items: list[dict]
    stated_total: float | None
    sections: list[dict]
    figures: dict[str, FigureBox]
    test_pages: list[PageRender]
    key_pages: list[PageRender]
    uncertain_keys: list[str]
    model: str | None


def _windows(pages: list[PageRender], size: int) -> list[list[PageRender]]:
    return [pages[i:i + size] for i in range(0, len(pages), size)]


def _clean_item(raw: dict) -> dict | None:
    stem = str(raw.get("stem") or "").strip()
    if not stem:
        return None
    qtype = str(raw.get("type") or raw.get("question_type") or "short_answer").lower()
    if qtype not in TYPES:
        qtype = "short_answer"
    choices = [str(c).strip() for c in (raw.get("choices") or []) if str(c).strip()]
    if qtype == "single_choice" and len(choices) < 2:
        qtype = "short_answer"
        choices = []
    try:
        points = float(raw["points"]) if raw.get("points") is not None else None
    except (TypeError, ValueError):
        points = None
    return {
        "label": str(raw.get("label") or "").strip(), "section": raw.get("section"),
        "type": qtype, "stem": stem, "synthetic_stem": bool(raw.get("synthetic_stem")),
        "source_quote": str(raw.get("source_quote") or "").strip(), "shared_context": str(raw.get("shared_context") or "").strip(),
        "choices": choices, "points": points, "page": raw.get("page") if isinstance(raw.get("page"), int) else None,
        "figure_tags": [str(t) for t in (raw.get("figure_tags") or [])],
        "specimen_refs": [str(t).strip() for t in (raw.get("specimen_refs") or [])],
        "crop_boxes": [c for c in (raw.get("crop_boxes") or []) if isinstance(c, dict)],
        "captions": [c for c in (raw.get("captions") or []) if isinstance(c, dict)],
    }


def extract_paper(test_pdf: bytes, key_pdf: bytes | None, provider: VisionProvider, *,
                  model: str | None = None, cache_dir: Path | None = None,
                  key_votes: int = 2, workers: int = 4) -> Extraction:
    cache = _Cache(cache_dir)
    test_pages = render_pdf(test_pdf)
    key_pages = render_pdf(key_pdf, tag_figures=False) if key_pdf else []
    figures = {f.tag: f for p in test_pages for f in p.figures}

    # ---- pass 1: items, per window with one context page of lookback
    windows = _windows(test_pages, WINDOW_PAGES)
    jobs = []
    for wi, win in enumerate(windows):
        first = win[0].page
        ctx = test_pages[first - 2] if first >= 2 else None
        shown = ([ctx] if ctx else []) + win
        header, images = _page_blocks(shown, ctx.page if ctx else None)
        user = (f"{header}\nNEW pages: {win[0].page}-{win[-1].page}. Transcribe every item whose "
                "number is printed on the NEW pages. JSON only.")
        jobs.append((user, images))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(lambda j: _call(provider, cache, _SYSTEM_ITEMS, j[0], j[1], model),
                                jobs))
    items: list[dict] = []
    totals: list[float] = []
    sections: list[dict] = []
    seen: set[tuple] = set()
    for payload in results:
        if isinstance(payload.get("stated_total_points"), (int, float)):
            totals.append(float(payload["stated_total_points"]))
        sections += [s for s in (payload.get("sections") or []) if isinstance(s, dict)]
        for raw in payload.get("items") or []:
            item = _clean_item(raw) if isinstance(raw, dict) else None
            if not item:
                continue
            ident = (str(item["section"] or "").lower(), item["label"].lower(), item["stem"][:60])
            if ident in seen:
                continue
            seen.add(ident)
            items.append(item)
    for n, item in enumerate(items, 1):
        item["id"] = f"i{n}"

    # captions read from the page ("1A" beside a photo) -> specimen_label on the figure
    for item in items:
        for cap in item.pop("captions", []):
            fig = figures.get(str(cap.get("tag")))
            if fig and cap.get("label"):
                fig.specimen_label = str(cap["label"]).strip()
    stated_total = Counter(totals).most_common(1)[0][0] if totals else None
    if stated_total is not None and totals:
        stated_total = max(totals) if len(set(totals)) > 1 else stated_total

    # ---- pass 2: key, per key window, N votes
    uncertain: list[str] = []
    if key_pages:
        compact = json.dumps([{"id": i["id"], "section": i["section"], "label": i["label"],
                               "stem": i["stem"][:200], "choices": i["choices"]} for i in items])
        key_jobs = []
        for win in _windows(key_pages, WINDOW_PAGES + 1):
            header, images = _page_blocks(win)
            user = (f"{header}\nITEMS: {compact}\nReturn the key's answer for each item these "
                    "pages cover. JSON only.")
            for vote in range(max(1, key_votes)):
                key_jobs.append((user, images, vote))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            key_results = list(pool.map(
                lambda j: _call(provider, cache, _SYSTEM_KEY, j[0], j[1], model, salt=f"vote{j[2]}"),
                key_jobs))
        votes: dict[str, list[dict]] = {}
        for payload in key_results:
            for ans in payload.get("answers") or []:
                if isinstance(ans, dict) and ans.get("id"):
                    votes.setdefault(str(ans["id"]), []).append(ans)
        by_id = {i["id"]: i for i in items}
        for item_id, answers in votes.items():
            item = by_id.get(item_id)
            if item:
                _merge_key(item, answers, key_votes, uncertain)
    for item in items:
        if item.get("points") is None:
            item["points"], item["points_assumed"] = 1.0, True
    return Extraction(items=items, stated_total=stated_total, sections=sections, figures=figures,
                      test_pages=test_pages, key_pages=key_pages, uncertain_keys=uncertain,
                      model=model)


_LABEL_CHOICE = re.compile(r"^\s*\d+[A-Za-z]\s*$")


def _picked_labels(item: dict, vote: dict) -> tuple | None:
    """The set of choices one key read selects, for choice lists that are specimen labels
    ('6A'..'6F') where several may be right. None when the read does not establish a set."""
    choices = item["choices"]
    pick = vote.get("correct_choice")
    idx: set[int] = set()
    if isinstance(pick, list) and all(isinstance(i, int) for i in pick):
        idx = set(pick)
    elif isinstance(pick, int):
        idx = {pick}
    else:
        words = set(re.findall(r"[0-9]*[A-Za-z]\b", str(vote.get("answer") or "")))
        words = {w.upper() for w in words}
        idx = {n for n, c in enumerate(choices) if c.strip().upper() in words}
    if not idx or any(not 0 <= i < len(choices) for i in idx) or not vote.get("certain", True):
        return None
    return tuple(sorted(idx))


def _merge_key(item: dict, answers: list[dict], key_votes: int, uncertain: list[str]) -> None:
    first = answers[0]
    item["key_evidence"] = str(first.get("evidence") or "")
    labels_only = item["type"] == "single_choice" and bool(item["choices"]) and (
        all(_LABEL_CHOICE.match(c) for c in item["choices"])
        or any(isinstance(a.get("correct_choice"), list) for a in answers))
    if labels_only:
        sets = [_picked_labels(item, a) for a in answers]
        if len(answers) >= max(1, key_votes) and sets[0] and all(x == sets[0] for x in sets):
            chosen = [item["choices"][i].strip() for i in sets[0]]
            if len(chosen) == 1:
                item["correct_index"] = sets[0][0]
            else:
                # several specimens are right: not a single-choice item. Typed answer, with
                # the usual orderings/separators accepted.
                item["type"], item["choices"] = "short_answer", []
                item["multi_select"] = True
                item["reference_answer"] = ", ".join(chosen)
                accepted = set()
                for sep in (", ", ",", " ", " and "):
                    accepted.add(sep.join(chosen))
                    accepted.add(sep.join(reversed(chosen)))
                item["accepted"] = sorted(accepted - {item["reference_answer"]})
                item["acceptance_notes"] = "list every matching specimen label"
        else:
            item["correct_index"] = None
            uncertain.append(f"{item['label']} ({item['section']}): label-set votes={sets}")
    elif item["type"] == "single_choice":
        picks = {a.get("correct_choice") if isinstance(a.get("correct_choice"), (int, type(None)))
                 else repr(a.get("correct_choice")) for a in answers if a.get("certain")}
        n_choices = len(item["choices"])
        agree = (len(answers) >= max(1, key_votes) and len(picks) == 1
                 and all(a.get("certain") for a in answers))
        pick = next(iter(picks)) if picks else None
        if agree and isinstance(pick, int) and 0 <= pick < n_choices and item["key_evidence"].strip():
            item["correct_index"] = pick
        else:
            item["correct_index"] = None
            uncertain.append(
                f"{item['label']} ({item['section']}): votes={[a.get('correct_choice') for a in answers]}")
    else:
        answer = str(first.get("answer") or "").strip()
        item["reference_answer"] = answer
        acc = []
        for a in answers:
            acc += [str(x).strip() for x in (a.get("accepted") or []) if str(x).strip()]
        item["accepted"] = sorted(set(acc))
        item["acceptance_notes"] = str(first.get("rubric") or "")
        if not answer:
            uncertain.append(f"{item['label']} ({item['section']}): empty answer")
    if item.get("points") is None and first.get("points") is not None:
        try:
            item["points"] = float(first["points"])
        except (TypeError, ValueError):
            pass


# --------------------------------------------------------------------------- figures

def resolve_figures(ext: Extraction, test_pdf: bytes, out_dir: Path, slug: str, paper: str,
                    pdf_name: str) -> list[FigureBox]:
    """Crop and save every figure any item uses; attach descriptors; write the manifest."""
    out_dir.mkdir(parents=True, exist_ok=True)
    by_label = {}
    for fig in ext.figures.values():
        if fig.specimen_label:
            by_label.setdefault(fig.specimen_label.upper(), fig)
    used: dict[str, FigureBox] = {}

    def save(fig: FigureBox) -> FigureBox:
        if fig.tag in used or fig.path:
            used[fig.tag] = fig
            return fig
        blob, w, h = crop_region(test_pdf, fig.page, fig.bbox)
        if fig.specimen_label:
            blob = stamp_label(blob, fig.specimen_label)
        fig.sha256 = hashlib.sha256(blob).hexdigest()
        fig.width, fig.height = w, h
        name = f"{_slug(paper)}-{fig.tag.replace('.', '-')}.jpg"
        (out_dir / name).write_bytes(blob)
        fig.path = str(out_dir / name)
        used[fig.tag] = fig
        return fig

    page_by_no = {p.page: p for p in ext.test_pages}
    for item in ext.items:
        figs: list[FigureBox] = []
        for tag in item.get("figure_tags", []):
            if tag in ext.figures:
                figs.append(save(ext.figures[tag]))
        for ref in item.get("specimen_refs", []):
            fig = by_label.get(ref.upper())
            if fig:
                figs.append(save(fig))
            else:
                item.setdefault("unresolved_refs", []).append(ref)
        for n, crop in enumerate(item.get("crop_boxes", [])):
            pg, box = crop.get("page"), crop.get("box")
            page = page_by_no.get(pg) if isinstance(pg, int) else None
            if page and isinstance(box, list) and len(box) == 4:
                x0, y0, x1, y1 = [float(v) / 1000 for v in box]
                bbox = (x0 * page.width_pt, (1 - y1) * page.height_pt,
                        x1 * page.width_pt, (1 - y0) * page.height_pt)
                fig = FigureBox(page=pg, tag=f"p{pg}.C{item['id']}-{n}", bbox=bbox, kind="crop")
                figs.append(save(fig))
        figs.sort(key=lambda f: (f.page, f.specimen_label, int(re.sub(r"\D", "", f.tag.split(".")[-1]) or 0)))
        seen, uniq = set(), []
        for f in figs:
            if f.tag not in seen:
                seen.add(f.tag)
                uniq.append(f)
        item["figures_resolved"] = uniq
        if (item.get("figure_tags") or item.get("specimen_refs") or item.get("crop_boxes")) \
                and not uniq:
            item["figure_problem"] = "referenced_figure_not_found"

    figures = sorted(used.values(), key=lambda f: (f.page, f.tag))
    import fcntl
    manifest_path = out_dir / "manifest.json"
    with open(out_dir / ".manifest.lock", "w") as lock:       # parallel batch runs share a folder
        fcntl.flock(lock, fcntl.LOCK_EX)
        manifest = {"papers": {}}
        if manifest_path.exists():
            try:
                manifest = json.loads(manifest_path.read_text())
            except ValueError:
                pass
        manifest.setdefault("papers", {})[_slug(paper)] = figure_manifest(
            figures, paper, pdf_name, slug)
        manifest_path.write_text(json.dumps(manifest, indent=1))
    return figures


# --------------------------------------------------------------------------- build bridge

# A stem that points at something to look at. If no figure was attached, the question cannot
# be answered from the paper we hold (the photos live in a separate slideshow / image sheet),
# so it is held as a draft instead of being served as an unanswerable "identify specimen A".
VISUAL_STEM_RE = re.compile(
    r"\b(specimens?|shown|pictured|photos?|photographs?|images?|pictures?|diagrams?|illustrated|"
    r"depicted|figure\s*\d+|the figure|this figure|(?:map|graph|chart|diagram|figure)s?\s+(?:above|below))\b",
    re.I)


def to_import_items(ext: Extraction, slug: str, paper: str, has_key: bool) -> list[dict]:
    """Convert vision items to the dicts `past_test_import.build_questions` consumes.

    Anything the checks distrust (stem not verbatim, answer leaked into the stem, figure
    referenced but missing) has its answer removed, so the existing confidence gates keep it
    a draft instead of serving it.
    """
    out = []
    for item in ext.items:
        figs = item.get("figures_resolved", [])
        stem = item["stem"]
        if item.get("shared_context") and not item.get("synthetic_stem"):
            stem = f"{item['shared_context']}\n{stem}"
        holds = []
        if item.get("verbatim_ok") is False:
            holds.append("stem_not_verbatim")
        if item.get("figure_problem"):
            holds.append(item["figure_problem"])
        if not figs and not item.get("figure_problem") and VISUAL_STEM_RE.search(item["stem"]):
            holds.append("visual_stem_without_figure")
        ref = str(item.get("reference_answer") or "")
        if item["type"] != "single_choice" and answer_leaks_into_stem(item["stem"], ref):
            holds.append("answer_in_stem")
        qtype = "single_choice" if item["type"] == "single_choice" else (
            "numeric" if item["type"] == "numeric" else "short_answer")
        needs_image = bool(figs) or "visual_stem_without_figure" in holds or bool(item.get("figure_tags") or item.get("specimen_refs")
                                         or item.get("crop_boxes"))
        assets = [{
            "kind": "figure", "url": f"/static/media/{slug}-real/{Path(f.path).name}",
            "alt": (f"Specimen {f.specimen_label}" if f.specimen_label
                    else f"Figure from the published test (page {f.page})"),
            "attribution": (f"Specimen {f.specimen_label} · " if f.specimen_label else "")
            + f"Published past test: {paper}", "license": LICENSE_NOTE,
            "page": f.page, "sha256": f.sha256, "width": f.width, "height": f.height,
            "content_type": "image/jpeg", "specimen_label": f.specimen_label,
        } for f in figs]
        d = {
            "section": item["section"], "label": item["label"], "stem": stem,
            "question_type": qtype, "choices": item["choices"] if qtype == "single_choice" else [],
            "correct_index": None if holds else item.get("correct_index"),
            "reference_answer": "" if holds else ref,
            "accepted": [] if holds else item.get("accepted", []),
            "acceptance_notes": item.get("acceptance_notes", ""),
            "points": item.get("points") if item.get("points") is not None else 1,
            "image_dependent": needs_image,
            "figures": assets, "figure_match": "label_matched" if assets else "none",
            "page": None if item.get("verbatim_ok") is False else item.get("page"),
            "has_key_source": has_key, "vision_type": item["type"],
            "hold_reasons": holds, "vision_id": item["id"],
        }
        out.append(d)
    return out


def build_into_db(db, event, exam_source, key_source, ext: Extraction, slug: str, paper: str,
                  comp: dict, feedback_mode: str = "after_submit", *, published: bool = True,
                  provenance: dict | None = None) -> dict:
    """Build Questions + a mock Exam via the existing path; refuse an incomplete paper."""
    from app.services.past_test_import import build_exam, build_questions
    from app.services.scoring import is_gradeable
    from app.services.student_visibility import classify_exam

    if not comp["ok"]:
        raise ValueError(f"refusing to build: {comp['reason']}")
    items = to_import_items(ext, slug, paper, key_source is not None)
    questions = build_questions(db, event, exam_source, key_source, items,
                                include_image_dependent=True)
    # an item that needs a figure it does not have is never served, even if it is keyed
    servable = [q for q in questions if is_gradeable(q.question_type, q.answer_spec)
                and (q.assets or not q.generation_provenance.get("image_dependent"))]
    exam = build_exam(db, event, exam_source, servable, feedback_mode) if servable else None
    if exam is not None and provenance:
        exam.blueprint = {**(exam.blueprint or {}), "vision_import": provenance}
        for q in questions:
            q.generation_provenance = {**(q.generation_provenance or {}), "vision_import": provenance}
    if exam is not None and not published:
        exam.published = False
    db.flush()
    disposition = classify_exam(db, exam) if exam else None
    # The disposition is whatever build_exam gives every transcribed past test
    # (`imported_practice`: answerable, keyed, labelled as unreviewed). The classifier's verdict is
    # reported alongside, not stored: it would mark every draft-status import `unreviewed_practice`,
    # which refuses new attempts, so no vision-imported paper could ever be started.
    return {"questions": len(questions), "served": len(servable),
            "drafts": len(questions) - len(servable),
            "with_images": sum(1 for q in servable if q.assets),
            "exam_id": exam.id if exam else None, "published": exam.published if exam else None,
            "stored_disposition": exam.disposition if exam else None,
            "classify_exam_says": disposition,
            "served_points": sum(float((q.answer_spec or {}).get("points", 0)) for q in servable)}


# --------------------------------------------------------------------------- production path

def paper_provenance(*, paper: str, pdf_sha256: str, key_sha256: str | None, tournament: str,
                     year: int | None, division: str, key_source: str, event_slug: str,
                     completeness_info: dict, model: str | None) -> dict:
    return {
        "import_kind": "past_test", "vision_import_version": VISION_IMPORT_VERSION,
        "prompt_version": PROMPT_VERSION, "source_paper": paper, "pdf_sha256": pdf_sha256,
        "key_sha256": key_sha256, "tournament": tournament, "year": year,
        "division": division, "key_source": key_source, "event_slug": event_slug,
        "extracted_points": completeness_info.get("extracted_points"),
        "stated_points": completeness_info.get("stated_total"), "model": model,
    }


def find_vision_exams(db, event, pdf_sha256: str) -> list:
    """Vision-imported exams of this event built from exactly this PDF (any state)."""
    from sqlalchemy import select
    from app.models.entities import Exam
    out = []
    for exam in db.scalars(select(Exam).where(Exam.event_id == event.id)).all():
        vi_meta = (exam.blueprint or {}).get("vision_import") or {}
        if vi_meta.get("pdf_sha256") == pdf_sha256:
            out.append(exam)
    return out


def import_unpublished(db, event, ext: Extraction, *, slug: str, paper: str, pdf_bytes: bytes,
                       key_bytes: bytes | None, comp: dict, meta: dict, replace: bool = False) -> dict:
    """Idempotent production import. The new exam is ALWAYS unpublished.

    Same PDF + same vision_import_version already present -> skipped. With `replace`, the old
    vision exam is retired (unpublished + audit row), never deleted, then rebuilt.
    """
    from app.models.entities import AuditLog, Source

    if not comp["ok"]:
        raise ValueError(f"refusing to build: {comp['reason']}")
    sha = hashlib.sha256(pdf_bytes).hexdigest()
    key_sha = hashlib.sha256(key_bytes).hexdigest() if key_bytes else None
    existing = [e for e in find_vision_exams(db, event, sha)
                if not (e.blueprint or {}).get("retired")]
    current = [e for e in existing
               if ((e.blueprint or {}).get("vision_import") or {}).get("vision_import_version")
               == VISION_IMPORT_VERSION]
    if current and not replace:
        return {"action": "skipped_exists", "exam_ids": [e.id for e in current]}
    for old in existing:
        old.published = False
        old.blueprint = {**(old.blueprint or {}), "retired": True,
                         "retired_reason": "superseded by vision re-import"}
        db.add(AuditLog(actor_user_id=None, action="vision_import_exam_retired",
                        entity_type="exam", entity_id=str(old.id),
                        details={"paper": paper, "reversible": "clear blueprint.retired, republish"}))
    from sqlalchemy import select
    def source(url, title):
        found = db.scalar(select(Source).where(Source.url == url))
        if found:
            return found
        found = Source(url=url, title=title, publisher="vision-import")
        db.add(found)
        db.flush()
        return found
    exam_src = source(f"vision-import://{sha}", paper)
    key_src = source(f"vision-import://{key_sha}", f"{paper} KEY") if key_sha else None
    provenance = paper_provenance(paper=paper, pdf_sha256=sha, key_sha256=key_sha,
                                  completeness_info=comp, model=ext.model, **meta)
    result = build_into_db(db, event, exam_src, key_src, ext, slug, paper, comp,
                           published=False, provenance=provenance)
    db.add(AuditLog(actor_user_id=None, action="vision_import_exam_created_unpublished",
                    entity_type="exam", entity_id=str(result["exam_id"]),
                    details={"paper": paper, "retired": [e.id for e in existing], **provenance}))
    return {"action": "created_unpublished" if result["exam_id"] else "no_servable_items",
            "retired": [e.id for e in existing], **result}


_DIV_RE = re.compile(r"division\s*[:\-]?\s*(b\s*/\s*c|b\s*&\s*c|bc|b|c)\b|\bdiv(?:ision)?\.?\s*(b\s*/\s*c|bc|b|c)\b",
                     re.I)


def detect_division(pages: list[PageRender]) -> str | None:
    """Division printed on the paper's own cover text (first two pages), else None.

    Returns "B", "C", "B/C", or "B+C?" when the cover mentions both letters inconsistently.
    """
    text = "\n".join(p.text for p in pages[:2])
    found = set()
    for m in _DIV_RE.finditer(text):
        tok = re.sub(r"[^a-z]", "", (m.group(1) or m.group(2)).lower())
        found.add("B/C" if tok == "bc" else tok.upper())
    if not found:
        return None
    return found.pop() if len(found) == 1 else "B+C?"
