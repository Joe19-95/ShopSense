import json

from capstone.agents.intake_agent import classify_ticket
from capstone.settings import PROJECT_ROOT, Settings


cases_path = PROJECT_ROOT / "evaluation" / "m1_urgency_cases.json"
cases = json.loads(cases_path.read_text(encoding="utf-8"))

settings = Settings()
matches = 0
successful = 0

for case in cases:
    print("\nCase:", case["id"])

    try:
        ticket = classify_ticket(
            message=case["message"],
            settings=settings,
        )
    except Exception as error:
        print("Classification failed:", type(error).__name__)
        continue

    successful += 1
    is_match = ticket.urgency == case["expected_urgency"]
    matches += int(is_match)

    print("Predicted urgency:", ticket.urgency)
    print("Expected urgency:", case["expected_urgency"])
    print("Predicted sentiment:", ticket.sentiment)
    print("Match:", is_match)

print("\nCases attempted:", len(cases))
print("Validated responses:", successful)
print("Urgency matches:", matches, "/", len(cases))