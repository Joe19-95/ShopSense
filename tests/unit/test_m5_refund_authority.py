from decimal import Decimal

import pytest

from capstone.tools import lookups


@pytest.mark.parametrize(
    ("role", "amount", "expected"),
    [
        ("agent", "2000.00", True),
        ("agent", "2001.00", False),
        ("team_lead", "2001.00", True),
        ("auto", "799.00", False),
    ],
    ids=["agent-at-cap", "agent-over-cap", "team-lead", "automation-is-not-human"],
)
def test_m5_checks_human_refund_authority(monkeypatch, role, amount, expected):
    authorities = [
        {"approver": "auto", "max_refund_inr": 2000, "is_human": False},
        {"approver": "agent", "max_refund_inr": 2000, "is_human": True},
        {"approver": "team_lead", "max_refund_inr": 10000, "is_human": True},
    ]
    monkeypatch.setattr(lookups, "load_refund_authorities", lambda: authorities)

    assert lookups.can_approve_refund(role, Decimal(amount)) is expected