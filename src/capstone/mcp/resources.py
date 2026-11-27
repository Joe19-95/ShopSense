from typing_extensions import TypedDict

GROCERY_POLICY_URI = "shopsense://policies/groceries/damaged-deliveries"


class PolicyResource(TypedDict):
    uri: str
    text: str
