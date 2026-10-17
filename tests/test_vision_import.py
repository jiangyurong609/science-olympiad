"""Pure logic of the vision importer, with a stubbed model (no network, no real PDFs)."""
import json
from types import SimpleNamespace

import pypdfium2 as pdfium
import pytest
from PIL import Image

from app.core.database import SessionLocal
from app.models.entities import Event, Source
from app.services import vision_import as vi


def _item(label, points, stem="What is the name of the mineral shown here?", **kw):
    return {"label": label, "points": points, "stem": stem, **kw}


# ---------------------------------------------------------------- completeness

def test_incomplete_paper_is_refused_under_ninety_percent():
    comp = vi.completeness([_item("1", 40), _item("2", 40)], stated_total=100)
    assert comp["coverage"] == 0.8 and comp["ok"] is False
    assert "80%" in comp["reason"]


def test_complete_paper_passes_and_boundary_is_inclusive():
    assert vi.completeness([_item("1", 90)], 100)["ok"] is True
    assert vi.completeness([_item("1", 89.9)], 100)["ok"] is False


def test_no_stated_total_falls_back_to_numbering_and_lists_gaps():
    items = [_item(str(n), 1) for n in (1, 2, 3, 4, 5, 6, 7, 8, 10)]   # 9 is missing
    comp = vi.completeness(items, None)
    assert comp["basis"] == "numbering" and comp["missing_item_numbers"] == [9]
    assert comp["ok"] is True                      # 9 of 10 numbers = 90%
    sparse = vi.completeness([_item("1", 1), _item("10", 1)], None)
    assert sparse["ok"] is False and sparse["missing_item_numbers"] == list(range(2, 10))


def test_sub_items_count_once_toward_numbering():
    items = [_item("1a", 1), _item("1b", 1), _item("2", 2)]
    assert vi.completeness(items, None)["distinct_numbers"] == 2


def test_build_refuses_an_incomplete_paper(client):
    ext = SimpleNamespace(items=[])
    with SessionLocal() as db:
        event = Event(slug="x", name="X", division="B", season=2026)
        src = Source(url="local://x.pdf", title="x")
        db.add_all([event, src])
        db.flush()
        with pytest.raises(ValueError, match="refusing to build"):
            vi.build_into_db(db, event, src, None, ext, "x", "x",
                             vi.completeness([_item("1", 10)], 100))


# ---------------------------------------------------------------- verbatim stems

PAGE = ("33. What is its hardness and specific gravity? ________\n"
        "34. Aragonite and calcite both have the same chemical formula, CaCO3 , how do they "
        "differ? and a good deal more filler text so the page has a text layer at all.")


def test_verbatim_score_accepts_the_real_stem_and_rejects_a_paraphrase():
    real = "Aragonite and calcite both have the same chemical formula, CaCO₃ , how do they differ?"
    assert vi.stem_verbatim_score(real, PAGE) >= 0.95          # subscript vs digit tolerated
    paraphrase = "How are aragonite and calcite different given that they share a formula?"
    assert vi.stem_verbatim_score(paraphrase, PAGE) < 0.5


def _page(n, text):
    return vi.PageRender(page=n, width_pt=612, height_pt=792, text=text, png=b"")


def test_check_verbatim_flags_invented_stems_and_ignores_wrong_page_hint():
    items = [
        {"stem": "What is its hardness and specific gravity?", "page": 7},   # wrong page hint
        {"stem": "Name the three types of plate boundary and give an example of each."},
    ]
    vi.check_verbatim(items, [_page(1, PAGE)])
    assert items[0]["verbatim_ok"] is True
    assert items[1]["verbatim_ok"] is False


def test_check_verbatim_skips_pages_without_a_text_layer():
    items = [{"stem": "Anything at all that is long enough to matter here", "page": 1}]
    vi.check_verbatim(items, [_page(1, "")])
    assert items[0]["verbatim_ok"] is None


def test_synthetic_split_stem_is_checked_against_its_source_quote():
    item = {"stem": "Identify the rock/mineral shown.", "synthetic_stem": True,
            "source_quote": "What is its hardness and specific gravity?", "page": 1}
    vi.check_verbatim([item], [_page(1, PAGE)])
    assert item["verbatim_ok"] is True


def test_answer_leak_detection():
    assert vi.answer_leaks_into_stem("Is halite soluble in water?", "halite") is True
    assert vi.answer_leaks_into_stem("What is the name of the mineral?", "halite") is False
    assert vi.answer_leaks_into_stem("Which is it?", "a") is False      # too short to judge


# ---------------------------------------------------------------- figure manifest

def test_figure_manifest_records_source_page_and_licence():
    fig = vi.FigureBox(page=3, tag="p3.F2", bbox=(10.04, 20.0, 30.0, 40.0), path="/x/a-p3-F2.jpg",
                       sha256="ab" * 32, width=500, height=400, specimen_label="1A")
    m = vi.figure_manifest([fig], "Kraemer 2018", "k.pdf", "rocks-and-minerals-b")
    row = m["figures"][0]
    assert m["license"] == "from published past test — internal practice use"
    assert row["page"] == 3 and row["specimen_label"] == "1A" and row["bbox_pt"][0] == 10.0
    assert row["url"] == "/static/media/rocks-and-minerals-b-real/a-p3-F2.jpg"
    assert row["source_paper"] == "Kraemer 2018" and row["license"] == m["license"]


# ---------------------------------------------------------------- key recovery

def _choice_item(choices):
    return {"id": "i1", "label": "3", "section": "S", "type": "single_choice", "choices": choices}


def _vote(**kw):
    return {"id": "i1", "certain": True, "evidence": "bold", **kw}


def test_visually_marked_choice_needs_two_agreeing_certain_reads():
    item, unsure = _choice_item(["a", "b", "c", "d"]), []
    vi._merge_key(item, [_vote(correct_choice=2), _vote(correct_choice=2)], 2, unsure)
    assert item["correct_index"] == 2 and not unsure


def test_disagreeing_or_uncertain_key_reads_stay_unkeyed():
    item, unsure = _choice_item(["a", "b", "c", "d"]), []
    vi._merge_key(item, [_vote(correct_choice=1), _vote(correct_choice=2)], 2, unsure)
    assert item["correct_index"] is None and len(unsure) == 1
    item2, unsure2 = _choice_item(["a", "b"]), []
    vi._merge_key(item2, [_vote(correct_choice=0, certain=False)] * 2, 2, unsure2)
    assert item2["correct_index"] is None and unsure2


def test_choice_without_any_marking_evidence_is_not_trusted():
    item, unsure = _choice_item(["a", "b"]), []
    vi._merge_key(item, [_vote(correct_choice=0, evidence="")] * 2, 2, unsure)
    assert item["correct_index"] is None


def test_several_correct_specimens_become_a_typed_answer():
    item, unsure = _choice_item(["6A", "6B", "6C", "6D"]), []
    vi._merge_key(item, [_vote(correct_choice=[0, 2])] * 2, 2, unsure)
    assert item["type"] == "short_answer" and item["choices"] == []
    assert item["reference_answer"] == "6A, 6C" and "6C, 6A" in item["accepted"]


# ---------------------------------------------------------------- end to end, stub model

def _pdf_with_photo(path):
    doc = pdfium.PdfDocument.new()
    page = doc.new_page(612, 792)
    obj = pdfium.PdfImage.new(doc)
    obj.set_bitmap(pdfium.PdfBitmap.from_pil(Image.new("RGB", (200, 150), (200, 30, 30))))
    obj.set_matrix(pdfium.PdfMatrix().scale(200, 150).translate(100, 500))
    page.insert_obj(obj)
    page.gen_content()
    doc.save(str(path))
    return path.read_bytes()


class StubProvider:
    """Answers the item pass and the key pass from canned JSON; records the calls."""
    def __init__(self):
        self.calls = []

    def generate_json_vision(self, system, user, images, model=None, **kw):
        self.calls.append((system[:20], len(images)))
        if "ANSWER KEY" in system:
            payload = {"answers": [{"id": "i1", "answer": "hematite", "accepted": [],
                                    "evidence": "text answer", "certain": True, "points": 2}]}
        else:
            payload = {"stated_total_points": 2, "sections": [], "items": [{
                "label": "1", "section": "Part 1", "type": "identify",
                "stem": "Identify the specimen shown.", "points": 2, "page": 1,
                "figure_tags": ["p1.F1"], "captions": [{"tag": "p1.F1", "label": "1A"}]}]}
        return SimpleNamespace(payload=payload)


def test_stubbed_extraction_attaches_the_measured_photo_and_writes_a_manifest(tmp_path):
    blob = _pdf_with_photo(tmp_path / "t.pdf")
    provider = StubProvider()
    ext = vi.extract_paper(blob, blob, provider, key_votes=1, workers=1)
    assert [f.tag for f in ext.test_pages[0].figures] == ["p1.F1"]
    assert ext.stated_total == 2 and ext.items[0]["reference_answer"] == "hematite"
    vi.check_verbatim(ext.items, ext.test_pages)
    out = tmp_path / "media"
    figs = vi.resolve_figures(ext, blob, out, "ev", "Paper One", "t.pdf")
    assert len(figs) == 1 and (out / "paper-one-p1-F1.jpg").exists()
    manifest = json.loads((out / "manifest.json").read_text())
    assert manifest["papers"]["paper-one"]["figures"][0]["specimen_label"] == "1A"
    rows = vi.to_import_items(ext, "ev", "Paper One", has_key=True)
    asset = rows[0]["figures"][0]
    assert rows[0]["figure_match"] == "label_matched" and rows[0]["image_dependent"] is True
    assert asset["url"].startswith("/static/media/ev-real/")
    assert asset["license"] == vi.LICENSE_NOTE and "hematite" not in json.dumps(asset)


def test_built_exam_serves_the_item_with_its_image(tmp_path, client):
    blob = _pdf_with_photo(tmp_path / "t.pdf")
    ext = vi.extract_paper(blob, blob, StubProvider(), key_votes=1, workers=1)
    vi.check_verbatim(ext.items, ext.test_pages)
    vi.resolve_figures(ext, blob, tmp_path / "m", "ev", "Paper", "t.pdf")
    comp = vi.completeness(ext.items, ext.stated_total)
    with SessionLocal() as db:
        event = Event(slug="ev", name="Ev", division="B", season=2026)
        exam_src = Source(url="local://p.pdf", title="p")
        key_src = Source(url="local://k.pdf", title="k")
        db.add_all([event, exam_src, key_src])
        db.flush()
        out = vi.build_into_db(db, event, exam_src, key_src, ext, "ev", "Paper", comp)
        assert out["served"] == 1 and out["with_images"] == 1
        assert out["stored_disposition"] == "imported_practice"


def test_item_needing_a_missing_figure_is_not_served(tmp_path, client):
    blob = _pdf_with_photo(tmp_path / "t.pdf")
    ext = vi.extract_paper(blob, blob, StubProvider(), key_votes=1, workers=1)
    ext.items[0]["figure_tags"] = ["p9.F9"]                  # a tag that does not exist
    vi.resolve_figures(ext, blob, tmp_path / "m", "ev", "Paper", "t.pdf")
    comp = vi.completeness(ext.items, 2)
    with SessionLocal() as db:
        event = Event(slug="ev", name="Ev", division="B", season=2026)
        exam_src = Source(url="local://p.pdf", title="p")
        db.add_all([event, exam_src])
        db.flush()
        out = vi.build_into_db(db, event, exam_src, None, ext, "ev", "Paper", comp)
        assert out["served"] == 0 and out["drafts"] == 1


# ---------------------------------------------------------------- production path

def _prod_fixture(tmp_path):
    blob = _pdf_with_photo(tmp_path / "t.pdf")
    ext = vi.extract_paper(blob, blob, StubProvider(), key_votes=1, workers=1)
    vi.check_verbatim(ext.items, ext.test_pages)
    vi.resolve_figures(ext, blob, tmp_path / "m", "ev", "Paper", "t.pdf")
    comp = vi.completeness(ext.items, ext.stated_total)
    meta = dict(tournament="Test Inv", year=2026, division="B", key_source="key.pdf",
                event_slug="ev")
    return blob, ext, comp, meta


def test_prod_import_is_unpublished_idempotent_and_retires_not_deletes(tmp_path, client):
    from sqlalchemy import select
    from app.models.entities import AuditLog, Exam
    blob, ext, comp, meta = _prod_fixture(tmp_path)
    with SessionLocal() as db:
        event = Event(slug="ev", name="Ev", division="B", season=2026)
        db.add(event)
        db.flush()
        kw = dict(slug="ev", paper="Paper", pdf_bytes=blob, key_bytes=blob, comp=comp, meta=meta)
        first = vi.import_unpublished(db, event, ext, **kw)
        exam = db.get(Exam, first["exam_id"])
        assert first["action"] == "created_unpublished" and exam.published is False
        prov = exam.blueprint["vision_import"]
        assert prov["tournament"] == "Test Inv" and prov["year"] == 2026 and prov["division"] == "B"
        assert prov["vision_import_version"] == vi.VISION_IMPORT_VERSION
        assert exam.blueprint["import_kind"] == "past_test" and prov["key_source"] == "key.pdf"
        # the disposition is whatever classify_exam earned, never a hand-set value
        from app.services.student_visibility import classify_exam
        assert exam.disposition == classify_exam(db, exam)
        again = vi.import_unpublished(db, event, ext, **kw)
        assert again["action"] == "skipped_exists" and again["exam_ids"] == [exam.id]
        third = vi.import_unpublished(db, event, ext, replace=True, **kw)
        assert third["retired"] == [exam.id] and third["exam_id"] != exam.id
        assert db.get(Exam, exam.id).blueprint["retired"] is True      # kept, not deleted
        assert third["published"] is False
        assert db.scalar(select(AuditLog).where(AuditLog.action == "vision_import_exam_retired"))


def test_prod_import_refuses_an_incomplete_paper_without_retiring(tmp_path, client):
    blob, ext, comp, meta = _prod_fixture(tmp_path)
    bad = vi.completeness(ext.items, 100)
    with SessionLocal() as db:
        event = Event(slug="ev", name="Ev", division="B", season=2026)
        db.add(event)
        db.flush()
        with pytest.raises(ValueError, match="refusing to build"):
            vi.import_unpublished(db, event, ext, slug="ev", paper="Paper", pdf_bytes=blob,
                                  key_bytes=None, comp=bad, meta=meta)


def test_script_refuses_apply_without_confirmation_env(monkeypatch, tmp_path):
    from scripts import vision_import_past_test as script
    monkeypatch.delenv("SOPLAT_PROD_WRITE", raising=False)
    pdf = tmp_path / "x.pdf"
    pdf.write_bytes(b"%PDF")
    rc = script.main(["--pdf", str(pdf), "--event-slug", "ev", "--target", "prod-unpublished",
                      "--apply"])
    assert rc == 2


def test_cover_division_is_read_from_the_paper_text():
    page = lambda t: SimpleNamespace(text=t)
    assert vi.detect_division([page("Rickards Invitational\nDivision B\nRocks")]) == "B"
    assert vi.detect_division([page("Science Olympiad Division C 2026")]) == "C"
    assert vi.detect_division([page("Dynamic Planet B/C Exam")]) in (None, "B/C")
    assert vi.detect_division([page("no division printed")]) is None


# ---------------------------------------------------------------- shipped media

def test_every_real_paper_figure_url_resolves_to_a_file_in_git():
    """A clean checkout must serve every figure a vision-imported exam references.

    The `*-real` media folders are gitignored by the general specimen rule except for an
    explicit exception; an untracked crop ships an exam with a broken figure.
    """
    import subprocess
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    manifests = sorted((root / "app/static/media").glob("*-real/manifest.json"))
    tracked = set(subprocess.run(["git", "ls-files", "app/static/media"], cwd=root, check=True,
                                 capture_output=True, text=True).stdout.split("\n"))
    problems = []
    for manifest in manifests:
        rel = manifest.relative_to(root).as_posix()
        if rel not in tracked:
            problems.append(f"manifest not tracked: {rel}")
        for paper in json.loads(manifest.read_text())["papers"].values():
            for fig in paper["figures"]:
                path = "app" + fig["url"]          # /static/media/<slug>-real/<file>
                if path not in tracked:
                    problems.append(f"figure not in git: {path}")
    assert not problems, problems[:10]


def test_stem_that_points_at_a_picture_is_held_when_no_figure_was_found():
    ext = SimpleNamespace(items=[
        {"id": "i1", "label": "1", "section": "S", "stem": "Identify the specimen A.", "type": "identify",
         "choices": [], "points": 1, "reference_answer": "granite", "figures_resolved": []},
        {"id": "i2", "label": "2", "section": "S", "stem": "What is the hardness of quartz?",
         "type": "short_answer", "choices": [], "points": 1, "reference_answer": "7",
         "figures_resolved": []}])
    rows = vi.to_import_items(ext, "ev", "p", has_key=True)
    assert rows[0]["hold_reasons"] == ["visual_stem_without_figure"]
    assert rows[0]["reference_answer"] == "" and rows[0]["image_dependent"] is True
    assert rows[1]["hold_reasons"] == [] and rows[1]["reference_answer"] == "7"
