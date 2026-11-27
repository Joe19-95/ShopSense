import json
import re
from pathlib import Path
from tempfile import gettempdir
from contextlib import closing

from qdrant_client import QdrantClient
from capstone.rag.answer import answer_policy_question
from capstone.settings import Settings


def main():
    db_path = Path(gettempdir()) / "shopsense-m4-qdrant-demo"

    if not db_path.exists():
        raise SystemExit("Run python scripts/build_index.py first.")

    settings = Settings()

    with closing(QdrantClient(path=str(db_path))) as client:
        question = "What fees apply if I return opened headphones because I changed my mind?"
        result = answer_policy_question(question, client, settings)

        print("T1 - Supported policy question")
        print(json.dumps(result, indent=2))

        assert re.search(r"15\s*%|15\s*percent", result["answer"], re.I)
        assert re.search(r"\b99\b", result["answer"])
        assert any(
            c["source"] == "category-electronics.md"
            and c["section"].startswith("4.2.3")
            for c in result["citations"]
        )

        print("PASS: Correct fees and policy citation")

        question = "What is the exact INR birthday bonus that ShopSense provides in addition to a standard product refund?"
        result = answer_policy_question(question, client, settings)

        print("T2 - Unsupported policy question")
        print(json.dumps(result, indent=2))

        assert result["citations"] == []
        assert result["answer"] == "I couldn't find enough policy evidence to answer that."

        print("PASS: Abstention without fabrication")

    print("M4 live demo: 2/2 passed")


if __name__ == "__main__":
    main()
