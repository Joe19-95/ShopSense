from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader


@dataclass(frozen=True)
class PolicyPage:
    source: str
    page_number: int | None
    text: str


def read_policy_pages(path: Path) -> list[PolicyPage]:
    """Read policy text and retain page numbers for PDF sources."""
    suffix = path.suffix.lower()

    if suffix == ".md":
        text = path.read_text(encoding="utf-8-sig").strip()
        pages = [PolicyPage(path.name, None, text)] if text else []
    elif suffix == ".pdf":
        pages = []
        for page_number, page in enumerate(PdfReader(path).pages, start=1):
            text = (page.extract_text() or "").strip()
            if not text:
                text = (page.extract_text(extraction_mode="layout") or "").strip()
            if text:
                pages.append(PolicyPage(path.name, page_number, text))
    else:
        raise ValueError(f"Unsupported policy format: {path.suffix}")

    if not pages:
        raise ValueError(f"No readable policy text found in {path.name}")

    return pages