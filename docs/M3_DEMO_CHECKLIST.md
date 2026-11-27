# M3 - Demo Checklist

## Prerequisites

- Activated Python virtual environment.
- Configured Gemini credentials.
- ShopSense policy corpus available.

## Working memory

    python -m pytest tests/unit/test_action_agent_session.py -v

Expected: 2 passed.

## Episodic and semantic memory

    python -m pytest tests/unit/test_long_term_memory.py -v
    python scripts/demo_m3_memory.py

Expected:

- Stored event recalled in a fresh conversation.
- Replacement preference saved and applied.
- Memory survives process restart.
- Another customer cannot retrieve private memories.

Manually verify the live answers against the stored values.

## Procedural memory

    python scripts/demo_m3_procedure.py T3
    python scripts/demo_m3_procedure.py T6

Show configs/procedures.json and explain how one generic
tool retrieves all three available procedures.

## Semantic index

    python -m pytest tests/unit/test_policy_index.py -v

If the Qdrant collection is missing, build it:

    python scripts/build_index.py

Expected:

- 14 policy documents.
- 95 indexed passages.
- Source and section metadata.
- 3072-dimensional vectors.

## Evidence

- evaluation/m3_evaluation_summary.json
- docs/M3_RUNBOOK.md
