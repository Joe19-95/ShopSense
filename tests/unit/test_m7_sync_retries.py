import pytest

from capstone.reliability import retries


def test_transient_failure_recovers(monkeypatch):
    attempts = []
    delays = []

    monkeypatch.setattr(retries, "sleep", delays.append)

    def operation():
        attempts.append(1)

        if len(attempts) < 3:
            raise TimeoutError("Temporary failure")

        return "success"

    result = retries.retry_transient_sync(
        operation,
        transient_errors=(TimeoutError,),
    )

    assert result == "success"
    assert len(attempts) == 3
    assert delays == [1.0, 2.0]


def test_permanent_failure_is_not_retried(monkeypatch):
    attempts = []
    delays = []

    monkeypatch.setattr(retries, "sleep", delays.append)

    def operation():
        attempts.append(1)
        raise ValueError("Invalid input")

    with pytest.raises(ValueError):
        retries.retry_transient_sync(
            operation,
            transient_errors=(TimeoutError,),
        )

    assert len(attempts) == 1
    assert delays == []


def test_retry_budget_is_bounded(monkeypatch):
    attempts = []
    delays = []

    monkeypatch.setattr(retries, "sleep", delays.append)

    def operation():
        attempts.append(1)
        raise TimeoutError("Persistent outage")

    with pytest.raises(TimeoutError):
        retries.retry_transient_sync(
            operation,
            transient_errors=(TimeoutError,),
        )

    assert len(attempts) == 3
    assert delays == [1.0, 2.0]
