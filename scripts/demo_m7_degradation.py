from unittest.mock import patch

from fastapi.testclient import TestClient
from litellm.exceptions import ServiceUnavailableError

from capstone.api.main import app
from capstone.llm import client, reliability
from capstone.reliability import retries


def main():
    calls = []

    def unavailable_provider(**kwargs):
        calls.append(1)

        raise ServiceUnavailableError(
            message="SIMULATED_PROVIDER_OUTAGE",
            model="gemini/test-model",
            llm_provider="gemini",
        )

    with (
        patch.object(client, "completion", unavailable_provider),
        patch.object(reliability, "_BREAKERS", {}),
        patch.object(retries, "sleep", lambda seconds: None),
        TestClient(app) as test_client,
    ):
        assert app.state.langfuse is not None, (
            "Langfuse must be configured."
        )

        for number in range(1, 5):
            previous_calls = len(calls)

            response = test_client.post(
                "/api/v1/tickets/classify",
                json={"message": "Please track my order."},
            )

            detail = response.json()["detail"]

            expected_code = (
                "model_circuit_open"
                if number == 4
                else "model_unavailable"
            )

            assert response.status_code == 503
            assert detail["code"] == expected_code
            assert detail["used_fallback"] is True

            print({
                "request": number,
                "request_id": response.headers["X-Request-ID"],
                "provider_attempts": len(calls) - previous_calls,
                "status": response.status_code,
                "code": detail["code"],
                "used_fallback": detail["used_fallback"],
            })

        assert len(calls) == 9

    print("PASS: 4/4 requests safely handled.")
    print("Langfuse observations flushed.")


if __name__ == "__main__":
    main()
