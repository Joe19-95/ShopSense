# to test a basic validation
# from capstone.schemas.intake import SupportTicket


# ticket = SupportTicket(
#     issue_type="refund_request",
#     order_id=" KW-O-000950 ",
#     sentiment="happy",
#     urgency="high",
# )

# print(ticket)
# print(ticket.model_dump_json(indent=2))

from pydantic import ValidationError

from capstone.schemas.intake import SupportTicket


try:
    ticket = SupportTicket(
        issue_type="refund_request",
        order_id=None,
        sentiment="frustrated",
        urgency="high",
    )
except ValidationError as error:
    print("Ticket validation failed:")
    print(error)
else:
    print(ticket.model_dump_json(indent=2))