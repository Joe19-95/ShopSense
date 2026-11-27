# from decimal import Decimal

# from capstone.tools.refund_checks import check_auto_refund_limit


# # Explicit test fixture based on the authority record you supplied.
# auto_limit = Decimal("2000")

# for amount_text in ("1999", "2000", "2999"):
#     result = check_auto_refund_limit(
#         refund_amount_inr=Decimal(amount_text),
#         max_refund_inr=auto_limit,
#     )

#     print(f"INR {amount_text}: {result['status']}")

from decimal import Decimal

from capstone.tools.lookups import get_auto_refund_authority
from capstone.tools.refund_checks import check_auto_refund_limit


authority = get_auto_refund_authority()
auto_limit = Decimal(str(authority["max_refund_inr"]))

print("Approver:", authority["approver"])
print("Loaded limit in INR:", auto_limit)

for amount_text in ("1999", "2000", "2999"):
    result = check_auto_refund_limit(
        refund_amount_inr=Decimal(amount_text),
        max_refund_inr=auto_limit,
    )

    print(f"INR {amount_text}: {result['status']}")