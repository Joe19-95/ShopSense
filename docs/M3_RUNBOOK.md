# M3 — Memory and Policy Indexing

## Reproduce the checks

Run from the starter repo root. Install dependencies from
`requirements-lock.txt`. The live procedure demo and index build use the
project's configured Gemini credentials.

```powershell
python -m pip install -r .\requirements-lock.txt
python -m pip check
python -m pytest tests/unit -q
python scripts/demo_m3_procedure.py T3
python scripts/demo_m3_procedure.py T6
python -u scripts/build_index.py
```

The index build reads the 14 Markdown policies under
`data/shopsense/corpus/markdown` and stores their passages in local Qdrant.

## Observed evidence

| Criterion | Result |
|---|---|
| C1 — Working memory | Same-session follow-up recalled the order reference. The unit tests verified the three-exchange history limit. |
| C2 — Episodic memory | A fresh chat retrieved refund review case 1 and reported its stored opening time. |
| C3 — Semantic memory | An explicit standing refund preference was saved to SQLite. A fresh chat used it when presenting eligible options. |
| C4 — Procedural memory | Live T3 and T6 runs selected `electronics_damaged_on_arrival` in separate Python processes. Both followed the saved sequence: 15-day reporting window, original packaging with the serial-numbered carton, and photographic evidence. |
| C5 — Durable and isolated memory | A new Python process recovered the refund event for its owning customer. A different customer received no event for the same case ID. |
| C6 — Semantic index | All 14 policies produced 95 passages and 95 Qdrant points. The opened-headphones query returned electronics clause 4.2.3 at rank 2 with source metadata. The automated index test passed. |

A fresh Windows virtual environment installed the pinned dependencies,
reported no broken requirements, and passed all 70 unit tests.

## Final implementation audit

| Criterion | Status |
|---|---|
| M3.C1 Working memory | Verified |
| M3.C2 Episodic memory | Verified |
| M3.C3 Semantic memory | Verified |
| M3.C4 Procedural memory | Verified |
| M3.C5 Persistence and isolation | Verified |
| M3.C6 Qdrant indexing | Verified |

## Latest results

- Working memory: 2/2 unit tests passed.
- Episodic memory: 2/2 unit tests and live recall passed.
- Semantic memory: unit test and live preference recall passed.
- Procedural memory: 3/3 live procedure selections passed.
- Process restart and customer isolation verified.
- Qdrant: 14 documents, 95 passages, 3072 dimensions.
- Vector and metadata validation passed.

## Procedural memory expansion

The procedure catalog now contains:

- electronics_damaged_on_arrival
- apparel_change_of_mind
- disputed_delivered_shipment

All procedures use the same generic get_procedure tool.
No additional MCP tools are required.

## Evaluation evidence

- evaluation/m3_evaluation_summary.json
- scripts/demo_m3_memory.py
- scripts/demo_m3_procedure.py

## Limitations

- Working memory retains three completed exchanges.
- Semantic memory supports resolution preferences only.
- Procedural memory contains three policy-backed procedures.
- The new consolidated memory demo is syntax-validated;
  its individual scenarios were verified separately.
- Official IIT sign-off remains unconfirmed.
