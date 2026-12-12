"""Exact-input, image-aware machine critique of the two optimized mock papers."""

from scripts import review_rm_repairs as review
from app.services.rm_optimized_mocks import SPEC_PATH, OUT


def configure():
    review.MOCKS = SPEC_PATH
    review.OUT = OUT
    review.REPORT = OUT / "review.json"
    original_jobs = review.jobs
    review.jobs = lambda: [(k, p) for k, p in original_jobs() if p["kind"] == "original_2027_B"]


def require_review():
    # Configure once per process; recursive monkey-patching would otherwise loop.
    if review.MOCKS != SPEC_PATH:
        configure()
    review.require_review()


def main():
    configure()
    review.main()


if __name__ == "__main__":
    main()
