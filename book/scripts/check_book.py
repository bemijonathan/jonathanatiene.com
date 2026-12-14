"""Run fast, dependency-free checks against the book scaffold and manuscript."""

from __future__ import annotations

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_CHAPTER_COUNT = 8
EXPECTED_SECTION_COUNT = 78
CHAPTERS = sorted(ROOT.glob("chapters/[0-9][0-9]-*.qmd"))
REQUIRED_FILES = [
    ROOT / "_quarto.yml",
    ROOT / "index.qmd",
    ROOT / "preface.qmd",
    ROOT / "references.bib",
    ROOT / "editorial/BOOK_BRIEF.md",
    ROOT / "editorial/VOICE_GUIDE.md",
    ROOT / "editorial/ONE_MONTH_PLAN.md",
    *CHAPTERS,
]
def prose_word_count(text: str) -> int:
    """Count approximate prose words after removing code fences and HTML comments."""
    without_comments = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    without_code = re.sub(r"```.*?```", "", without_comments, flags=re.DOTALL)
    return len(re.findall(r"\b[\w’'-]+\b", without_code))


def main() -> int:
    errors: list[str] = []

    if len(CHAPTERS) != EXPECTED_CHAPTER_COUNT:
        errors.append(
            f"expected {EXPECTED_CHAPTER_COUNT} chapter files, found {len(CHAPTERS)}"
        )

    for path in REQUIRED_FILES:
        if not path.is_file():
            errors.append(f"missing required file: {path.relative_to(ROOT)}")

    total_words = 0
    total_sections = 0
    for chapter in CHAPTERS:
        if not chapter.is_file():
            continue
        text = chapter.read_text(encoding="utf-8")
        words = prose_word_count(text)
        total_words += words
        print(f"{chapter.relative_to(ROOT)}: {words:,} outline/manuscript words")
        if not re.search(r"^#\s+\S", text, flags=re.MULTILINE):
            errors.append(f"{chapter.relative_to(ROOT)} is missing a chapter title")
        total_sections += len(re.findall(r"^##\s+\S", text, flags=re.MULTILINE))

    print(f"Total chapter words: {total_words:,}")
    print(f"Total section outlines: {total_sections:,}")

    if total_sections != EXPECTED_SECTION_COUNT:
        errors.append(
            f"expected {EXPECTED_SECTION_COUNT} section outlines, found {total_sections}"
        )

    if errors:
        print("\nBook checks failed:")
        for error in errors:
            print(f"- {error}")
        return 1

    print("Book scaffold checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
