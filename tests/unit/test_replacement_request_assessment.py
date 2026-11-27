from unittest.mock import Mock

import pytest

from capstone.tools.actions import assess_replacement_request,request_replacement,get_replacement_history


@pytest.fixture
def owned_order(monkeypatch):
    monkeypatch.setattr(
        "capstone.tools.actions.get_order",
        lambda order_ref: {
            "order_ref": order_ref,
            "customer_ref": "CUST-OWNER",
        },
    )


@pytest.mark.parametrize(
    ("record_status", "expected_status"),
    [
        ("requested", "replacement_already_open"),
        ("approved", "replacement_already_open"),
        ("dispatched", "replacement_already_open"),
        ("rejected", "requires_review"),
        ("delivered", "requires_review"),
        (None, "requires_review"),
    ],
)
def test_replacement_assessment_checks_existing_status(
    monkeypatch, owned_order, record_status, expected_status
):
    records = []
    if record_status is not None:
        records = [{"replacement_id": "RP-1", "status": record_status}]

    monkeypatch.setattr(
        "capstone.tools.actions.get_replacements", lambda order_ref: records
    )

    result = assess_replacement_request("ORD-123", "CUST-OWNER")

    assert result["status"] == expected_status
    if expected_status == "replacement_already_open":
        assert result["replacement_id"] == "RP-1"
        assert result["replacement_status"] == record_status


def test_replacement_assessment_blocks_wrong_customer(monkeypatch, owned_order):
    read_replacements = Mock()
    monkeypatch.setattr(
        "capstone.tools.actions.get_replacements", read_replacements
    )

    result = assess_replacement_request("ORD-123", "CUST-OTHER")

    assert result["status"] == "not_authorized"
    read_replacements.assert_not_called()
    
def test_replacement_action_saves_case_and_reuses_it_on_retry(
    monkeypatch, owned_order, tmp_path
):
    monkeypatch.setattr(
        "capstone.tools.actions.get_replacements", lambda order_ref: []
    )
    db_path = tmp_path / "review_cases.db"

    first = request_replacement(
        "ORD-123", "CUST-OWNER", db_path=db_path, request_id="REQ-1"
    )
    retry = request_replacement(
        "ORD-123", "CUST-OWNER", db_path=db_path, request_id="REQ-1"
    )
    duplicate = request_replacement(
        "ORD-123", "CUST-OWNER", db_path=db_path, request_id="REQ-2"
    )

    assert first["status"] == "requested"
    assert isinstance(first["case_id"], int)
    assert retry == first
    assert duplicate["status"] == "replacement_already_open"
    assert db_path.exists()


def test_replacement_action_rejects_wrong_customer_before_writing(
    owned_order, tmp_path
):
    db_path = tmp_path / "review_cases.db"

    result = request_replacement(
        "ORD-123", "CUST-OTHER", db_path=db_path, request_id="REQ-1"
    )

    assert result["status"] == "not_authorized"
    assert not db_path.exists()
    

def test_replacement_history_combines_seeded_record_and_saved_case(
    monkeypatch, owned_order, tmp_path
):
    seeded_record = {
        "replacement_id": "RP-OLD",
        "order_ref": "ORD-123",
        "status": "rejected",
    }
    monkeypatch.setattr(
        "capstone.tools.actions.get_replacements",
        lambda order_ref: [seeded_record],
    )
    db_path = tmp_path / "review_cases.db"

    opened = request_replacement(
        "ORD-123", "CUST-OWNER", db_path=db_path, request_id="REQ-1"
    )
    assert opened["status"] == "requested", opened

    history = get_replacement_history(
        "ORD-123", "CUST-OWNER", db_path=db_path
    )

    assert history["status"] == "replacement_history_retrieved", history
    assert history["replacements"] == [
        seeded_record,
        {
            "case_id": opened["case_id"],
            "order_ref": "ORD-123",
            "status": "requested",
        },
    ]