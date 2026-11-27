import json

from capstone.agents.action_agent import run_action_agent
from capstone.settings import Settings
import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from capstone.memory.session import SessionMemory
from capstone.memory.long_term import load_refund_review_event,load_resolution_preference
from capstone.tools.executor import RefundRequestContext

# result = run_action_agent(
#     message=(
#     "Which carrier handled order KW-O-000000, "
#     "what is its tracking ID, and what was its latest scan?"
#     ),
#     settings=Settings(),
# )

# print(json.dumps(result, indent=2))

with TemporaryDirectory() as temp_dir:
    db_path = Path(temp_dir) / "review_cases.db"
    refund_context = RefundRequestContext(
        order_ref="KW-O-000000",
        authenticated_customer_ref="KW-C-00246",
        delivered_on=date(2026, 11, 8),
        reported_on=date(2026, 11, 9),
        photo_verified=True,
        request_id="REQ-LIVE-REFUND-1",
        db_path=db_path,
        session_id="chat-a",
    )
    # m2
    # result = run_action_agent(
    #     "Please start a refund request for the damaged item on order KW-O-000000.",
    #     settings=Settings(),
    #     refund_context=refund_context,
    # )
    # print("Agent result:", result)

    # m3
    settings = Settings()
    session = SessionMemory()

    result = run_action_agent(
        "Please start a refund request for the damaged item on order KW-O-000000.",
        settings=settings,
        refund_context=refund_context,
        authenticated_customer_ref=refund_context.authenticated_customer_ref,
        session_memory=session,
    )
    print("Agent result:", result)

    if result["ok"]:
        follow_up = run_action_agent(
            "What order number did I mention in my previous message?",
            settings=settings,
            authenticated_customer_ref=refund_context.authenticated_customer_ref,
            session_memory=session,
        )
        print("Follow-up result:", follow_up)

    if db_path.exists():
        with closing(sqlite3.connect(db_path)) as connection:
            rows = connection.execute(
                "SELECT case_id, order_ref FROM refund_review_cases"
            ).fetchall()
        print("Saved review cases:", rows)
        for case_id, _ in rows:
            event = load_refund_review_event(
                db_path,
                authenticated_customer_ref=refund_context.authenticated_customer_ref,
                case_id=case_id,
            )
            print("Saved memory event:", event)
            new_chat_result = run_action_agent(
                f"When was refund review case {case_id} opened?",
                settings=settings,
                session_memory=SessionMemory(),
                authenticated_customer_ref=refund_context.authenticated_customer_ref,
                refund_review_db_path=db_path,
            )
            print("Fresh chat result:", new_chat_result)
        
    else:
        print("No review database was created.")
    customer_ref = refund_context.authenticated_customer_ref

    saved_result = run_action_agent(
        "Please remember that for future issues, I prefer refunds.",
        settings=settings,
        session_memory=SessionMemory(),
        authenticated_customer_ref=customer_ref,
        customer_memory_db_path=db_path,
    )
    print("Preference save reply:", saved_result)

    saved_preference = load_resolution_preference(
        db_path, authenticated_customer_ref=customer_ref
    )
    assert saved_preference == "refund", saved_preference
    print("Preference in SQLite:", saved_preference)

    fresh_chat_result = run_action_agent(
        "If a refund and a replacement are both eligible, "
        "which option should I consider first?",
        settings=settings,
        session_memory=SessionMemory(),
        authenticated_customer_ref=customer_ref,
        customer_memory_db_path=db_path,
    )
    print("Fresh chat preference reply:", fresh_chat_result)
