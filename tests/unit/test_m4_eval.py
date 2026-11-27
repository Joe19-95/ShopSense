from scripts.eval_m4_dense import score_ranking


def test_m4_scoring_counts_one_of_two_required_clauses_as_partial_evidence():
    matrix = ("refund-authority.md", "4.3 Refund Authorisation Matrix")
    replacement = ("refund-authority.md", "4.5 Replacement Authorisation Rules")
    unrelated = ("returns-policy.md", "2.3 Item Condition Requirements")

    result = score_ranking([unrelated, matrix], {matrix, replacement})

    assert result == {
        "precision_at_5": 0.2,
        "recall_at_5": 0.5,
        "reciprocal_rank_at_5": 0.5,
        "all_evidence_at_5": False,
    }
