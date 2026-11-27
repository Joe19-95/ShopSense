import argparse
import json
from unittest.mock import patch

from capstone.agents import action_agent
from capstone.memory.session import SessionMemory
from capstone.settings import PROJECT_ROOT, Settings


QUESTIONS = {
    "T3": "My headphones arrived damaged. How do I make a return claim?",
    "T6": (
        "My Bluetooth speaker was cracked when it arrived. "
        "What do you need from me to start a damage claim?"
    ),
}
EXPECTED_PROCEDURE = "electronics_damaged_on_arrival"


def main() -> None:
    parser = argparse.ArgumentParser(description="Run one live M3.C4 scenario.")
    parser.add_argument("scenario", choices=QUESTIONS)
    scenario = parser.parse_args().scenario

    with patch.object(
        action_agent, "execute_tool", wraps=action_agent.execute_tool
    ) as calls:
        result = action_agent.run_action_agent(
            QUESTIONS[scenario],
            settings=Settings(),
            session_memory=SessionMemory(),
            authenticated_customer_ref="KW-C-00246",
            procedure_catalog_path=PROJECT_ROOT / "configs" / "procedures.json",
        )

    procedure_ids = [
        json.loads(call.kwargs["arguments_json"])["procedure_id"]
        for call in calls.call_args_list
        if call.kwargs["name"] == "get_procedure"
    ]

    if not result["ok"] or EXPECTED_PROCEDURE not in procedure_ids:
        raise SystemExit(f"{scenario} failed: {procedure_ids=}, {result=}")

    print("Scenario:", scenario)
    print("Question:", QUESTIONS[scenario])
    print("Procedure:", EXPECTED_PROCEDURE)
    print("Reply:", result["answer"])


if __name__ == "__main__":
    main()