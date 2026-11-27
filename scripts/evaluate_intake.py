import json

from capstone.agents.intake_agent import classify_ticket
from capstone.settings import PROJECT_ROOT, Settings


data_path = (
    PROJECT_ROOT / "data" / "shopsense" / "intake" / "records.jsonl"
)
expected_path = PROJECT_ROOT / "evaluation" / "m1_expected.json"

reviewed_answers = json.loads(
    expected_path.read_text(encoding="utf-8")
)

records = []

with data_path.open(encoding="utf-8") as file:
    for line in file:
        if not line.strip():
            continue

        records.append(json.loads(line))

        if len(records) == 5:
            break

# Check reference coverage before making any paid model calls.
for record in records:
    reference = reviewed_answers[record["record_id"]]
    reference["order_id"]
    reference["urgency"]

settings = Settings()

matches = {
    "issue_type": 0,
    "sentiment": 0,
    "order_id": 0,
    "urgency": 0,
}
successful = 0

for record in records:
    record_id = record["record_id"]
    print("\nRecord:", record_id)

    expected = {
        "issue_type": record["ground_truth"]["intent"],
        "sentiment": record["ground_truth"]["sentiment"],
        "order_id": reviewed_answers[record_id]["order_id"],
        "urgency": reviewed_answers[record_id]["urgency"],
    }

    try:
        ticket = classify_ticket(
            message=record["raw_text"],
            settings=settings,
        )
    except Exception as error:
        print("Classification failed:", type(error).__name__)
        continue

    successful += 1
    predicted = ticket.model_dump()

    for field, expected_value in expected.items():
        predicted_value = predicted[field]
        is_match = predicted_value == expected_value
        matches[field] += int(is_match)

        print(
            f"{field}: {predicted_value!r}"
            f" | Expected: {expected_value!r}"
            f" | Match: {is_match}"
        )

total = len(records)

print("\nRecords attempted:", total)
print("Validated responses:", successful)

for field, count in matches.items():
    print(f"{field} matches: {count}/{total}")