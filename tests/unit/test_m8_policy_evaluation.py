from scripts.run_evaluation import score_policy_citations


def test_m8_correct_policy_citation():
    citations = [
        {"source": "category-electronics.md"},
        {"source": "returns-policy.md"},
    ]

    assert score_policy_citations(
        citations,
        "category-electronics.md",
    ) is True


def test_m8_incorrect_policy_citation():
    citations = [{"source": "category-apparel.md"}]

    assert score_policy_citations(
        citations,
        "category-electronics.md",
    ) is False


def test_m8_missing_policy_citation():
    assert score_policy_citations(
        [],
        "refund-authority.md",
    ) is False