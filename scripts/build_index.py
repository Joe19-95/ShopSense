from contextlib import closing
from pathlib import Path
from tempfile import gettempdir

from qdrant_client import QdrantClient

# from capstone.rag.chunking import split_markdown
from capstone.rag.index import POLICY_COLLECTION, index_policy_chunks
from capstone.settings import PROJECT_ROOT, Settings
from capstone.rag.chunking import PolicyChunk, split_markdown, split_pdf
from capstone.rag.ingestion import read_policy_pages


# def main() -> None:
#     corpus_path = PROJECT_ROOT / "data" / "shopsense" / "corpus" / "markdown"
#     documents = sorted(corpus_path.glob("*.md"))
#     if not documents:
#         raise SystemExit(f"No Markdown policies found in {corpus_path}")

#     chunks = []
#     for document in documents:
#         document_chunks = split_markdown(
#             document.read_text(encoding="utf-8-sig"),
#             source=document.name,
#         )
#         if not document_chunks:
#             raise SystemExit(f"No passages found in {document.name}")
#         chunks.extend(document_chunks)

#     print(f"Found {len(documents)} policy documents and {len(chunks)} passages.")

#     db_path = Path(gettempdir()) / "shopsense-m3-qdrant-demo"
#     with closing(QdrantClient(path=str(db_path))) as client:
#         written = index_policy_chunks(client, chunks, settings=Settings())
#         stored = client.count(collection_name=POLICY_COLLECTION, exact=True).count

#     print(f"Wrote {written} points. Collection now contains {stored} points.")



    
    
def load_corpus_chunks(corpus_path: Path) -> tuple[int, list[PolicyChunk]]:
    documents = {
        path.stem: path for path in (corpus_path / "pdf").glob("*.pdf")
    }
    for path in (corpus_path / "markdown").glob("*.md"):
        documents[path.stem] = path

    if not documents:
        raise ValueError(f"No policy documents found in {corpus_path}")

    chunks: list[PolicyChunk] = []
    for _, path in sorted(documents.items()):
        pages = read_policy_pages(path)
        if path.suffix == ".md":
            document_chunks = split_markdown(pages[0].text, source=path.name)
        else:
            document_chunks = split_pdf(pages)

        if not document_chunks:
            raise ValueError(f"No passages found in {path.name}")
        chunks.extend(document_chunks)

    return len(documents), chunks


def main() -> None:
    corpus_path = PROJECT_ROOT / "data" / "shopsense" / "corpus"
    try:
        document_count, chunks = load_corpus_chunks(corpus_path)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc

    print(f"Found {document_count} policy documents and {len(chunks)} passages.")

    db_path = Path(gettempdir()) / "shopsense-m4-qdrant-demo"
    with closing(QdrantClient(path=str(db_path))) as client:
        written = index_policy_chunks(client, chunks, settings=Settings())
        stored = client.count(collection_name=POLICY_COLLECTION, exact=True).count
    print(f"Qdrant directory: {db_path}")
    print(f"Wrote {written} points. Collection now contains {stored} points.")
    
if __name__ == "__main__":
    main()