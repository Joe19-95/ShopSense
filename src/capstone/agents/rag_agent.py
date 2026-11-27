from collections.abc import Callable

from typing_extensions import TypedDict


class RefundPolicyUpdate(TypedDict):
    policy_citations: list[dict[str, str | int | None]]


def get_refund_policy_evidence(
    question: str, answer_policy: Callable[[str], dict]
) -> RefundPolicyUpdate:
    answer = answer_policy(question)
    return {"policy_citations": answer["citations"]}
