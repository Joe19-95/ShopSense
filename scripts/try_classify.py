from capstone.agents.intake_agent import classify_ticket
from capstone.settings import Settings


if __name__ == "__main__":
    ticket = classify_ticket(
        message="Where is my order KW-O-000950?",
        settings=Settings(),
    )
    print(ticket.model_dump_json(indent=2))
