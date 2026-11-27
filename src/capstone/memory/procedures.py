from pathlib import Path
from pydantic import BaseModel, Field, TypeAdapter
from capstone.rag.chunking import PolicyChunk, split_markdown


ELECTRONICS_RETURN_CLAUSES = ("4.2.1", "4.2.2", "4.2.3")
class ProcedureSource(BaseModel):
    file: str = Field(min_length=1)
    clause: str = Field(min_length=1)


class ProcedureStep(BaseModel):
    instruction: str = Field(min_length=1)
    source: ProcedureSource


class Procedure(BaseModel):
    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    applies_when: str = Field(min_length=1)
    steps: list[ProcedureStep] = Field(min_length=1)


def load_procedure_catalog(catalog_path: Path) -> dict[str, Procedure]:
    records = TypeAdapter(list[Procedure]).validate_json(
        catalog_path.read_text(encoding="utf-8-sig")
    )
    by_id = {record.id: record for record in records}

    if len(by_id) != len(records):
        raise ValueError("Procedure IDs must be unique.")

    return by_id

def load_electronics_return_procedure(corpus_path: Path) -> list[PolicyChunk]:
    policy_file = corpus_path / "category-electronics.md"
    chunks = split_markdown(
        policy_file.read_text(encoding="utf-8-sig"),
        source=policy_file.name,
    )

    chunks_by_clause = {
        chunk.section.partition(" ")[0]: chunk
        for chunk in chunks
    }

    return [chunks_by_clause[clause] for clause in ELECTRONICS_RETURN_CLAUSES]