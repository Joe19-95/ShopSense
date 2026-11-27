import re
from dataclasses import dataclass
from uuid import NAMESPACE_URL, uuid5
from capstone.rag.ingestion import PolicyPage

PDF_SECTION = re.compile(r"^[ \t]*(\d+(?:\.[A-Z0-9]+)+)[ \t]+(?=[A-Z])")

MARKDOWN_HEADING = re.compile(r"^ {0,3}#{1,6}[ \t]+(.+)$", re.MULTILINE)


@dataclass(frozen=True)
class PolicyChunk:
    chunk_id: str
    source: str
    section: str
    text: str
    page_number: int | None = None

def split_markdown(markdown: str, *, source: str) -> list[PolicyChunk]:
    headings = list(MARKDOWN_HEADING.finditer(markdown))
    chunks: list[PolicyChunk] = []
    occurrences: dict[str, int] = {}

    for index, heading in enumerate(headings):
        section = heading.group(1).strip()
        next_heading = headings[index + 1] if index + 1 < len(headings) else None
        end = next_heading.start() if next_heading is not None else len(markdown)
        body = markdown[heading.end():end].strip()

        if not body:
            continue

        occurrence = occurrences.get(section, 0) + 1
        occurrences[section] = occurrence
        chunk_id = str(uuid5(NAMESPACE_URL, f"{source}#{section}#{occurrence}"))

        chunks.append(
            PolicyChunk(
                chunk_id=chunk_id,
                source=source,
                section=section,
                text=f"{section}\n\n{body}",
            )
        )

    return chunks

def split_pdf(pages: list[PolicyPage]) -> list[PolicyChunk]:
    if not pages:
        return []

    source = pages[0].source
    lines: list[tuple[int | None, str]] = []
    page_starts: list[tuple[int, str]] = []

    for page in pages:
        page_starts.append((len(lines), f"Page {page.page_number}"))
        lines.extend((page.page_number, line) for line in page.text.splitlines())

    section_starts = []
    for index, (_, line) in enumerate(lines):
        match = PDF_SECTION.match(line)
        if match:
            section_starts.append((index, match.group(1)))

    if not section_starts:
        section_starts = page_starts
    elif section_starts[0][0] > 0:
        section_starts.insert(0, (0, "Introduction"))

    chunks = []
    for (start, section), (end, _) in zip(
        section_starts, section_starts[1:] + [(len(lines), "")]
    ):
        text = "\n".join(line for _, line in lines[start:end]).strip()
        if text:
            page_number = lines[start][0]
            chunks.append(
                PolicyChunk(
                    chunk_id=str(uuid5(NAMESPACE_URL, f"{source}#{section}#{page_number}#{start}")),
                    source=source,
                    section=section,
                    text=text,
                    page_number=page_number,
                )
            )

    return chunks