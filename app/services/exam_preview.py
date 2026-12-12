"""Published source-paper previews are readable, never score-bearing attempts."""
import re


MODE = "ungraded_paper_preview"
_PAPER_URL = re.compile(r"/static/papers/[a-z0-9-]+/index\.html\Z")


def paper_preview_url(exam) -> str | None:
    blueprint = exam.blueprint or {}
    url = blueprint.get("paper_preview_url")
    if blueprint.get("publication_mode") == MODE and isinstance(url, str) and _PAPER_URL.fullmatch(url):
        return url
    return None
