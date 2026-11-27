# M4 - Production RAG and Evaluation

## Objective

Retrieve relevant policy evidence, generate grounded answers
with citations, and abstain when evidence is insufficient.

## Implementation

- Markdown and PDF ingestion with fallback.
- Structure-aware chunking and metadata.
- Gemini embeddings and Qdrant.
- BM25 keyword search.
- Reciprocal Rank Fusion.
- LLM reranking with validation.
- Grounded generation and citation validation.

## Reproduction commands

    python scripts/build_index.py
    python scripts/eval_m4_dense.py
    python scripts/eval_m4_hybrid.py

Requires configured model credentials.
Evaluation scripts overwrite their output reports.

## Automated verification

    python -m pytest tests/unit/test_policy_index.py tests/unit/test_m4_retrieval.py tests/unit/test_m4_reranking.py tests/unit/test_m4_answer.py tests/unit/test_m4_eval.py tests/unit/test_m8_rag_evidence_guardrails.py -v

## Audit results

| Criterion | Result |
|---|---|
| M4.C1 | 14 documents, 95 chunks, PDF ingestion passed |
| M4.C2 | 3 retrieval and reranking tests passed |
| M4.C3 | 12 tests and live fabrication probe passed |
| M4.C4 | 11 golden questions validated |
| M4.C5 | 22 saved rankings verified; scoring test passed |

## Evaluation results

| Metric | Dense | Hybrid and reranked |
|---|---:|---:|
| Precision@5 | 18.18% | 21.82% |
| Recall@5 | 81.82% | 100% |
| MRR@5 | 71.21% | 95.45% |
| Complete evidence | 9/11 | 11/11 |

## Evidence

- evaluation/m4_evaluation_summary.json
- data/shopsense/eval/m4_golden_questions.json
- data/shopsense/eval/m4_dense_baseline.json
- data/shopsense/eval/m4_hybrid_reranked.json

## Known limitations

- BM25 is rebuilt per query.
- Citation validation alone cannot guarantee factual correctness.
- Retrieval metrics do not measure final answer accuracy.
- Retrieved-content scanning occurs after reranking.
- Three-variant latency and cost comparison is not implemented.


## Consolidated verification

- Automated tests: 17 passed in 24.74 seconds.
- Golden dataset: 11/11 validated.
- Saved evaluation rankings: 22/22 verified.
- Live RAG demonstration: 2/2 passed.

## Live demo

    python scripts/demo_m4_rag.py

Expected: correct policy fees and citations for the supported
question, and abstention for the unsupported question.

## Conclusion

All five core criteria passed the internal audit.
Estimated rubric level: 3 (Proficient).
Official evaluator sign-off remains pending.
