from typing import Literal

from typing_extensions import TypedDict

MAX_POLICY_RETRIES = 1
PolicyReviewRoute = Literal["retry_policy", "human_review"]


class PolicyReviewDecision(TypedDict):
    policy_review_route: PolicyReviewRoute
    policy_retry_count: int
    review_reasons: list[str]


def review_policy_evidence(
    *, has_citations: bool, retries_used: int
) -> PolicyReviewDecision:
    if has_citations:
        route: PolicyReviewRoute = "human_review"
        reasons: list[str] = []
    elif retries_used < MAX_POLICY_RETRIES:
        route = "retry_policy"
        retries_used += 1
        reasons = []
    else:
        route = "human_review"
        reasons = ["policy_citations_missing"]

    return {
        "policy_review_route": route,
        "policy_retry_count": retries_used,
        "review_reasons": reasons,
    }
