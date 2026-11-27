from fastapi.testclient import TestClient

from capstone.api.main import app


def main():
    scenarios = [
        (
            "Ticket classification",
            "/api/v1/tickets/classify",
            "I want a refund for damaged groceries in order KW-O-000000.",
            200,
        ),
        (
            "Policy question",
            "/chat",
            "What is your return policy for opened headphones?",
            200,
        ),
        (
            "Protected order operation",
            "/chat",
            "Please track my order KW-O-000000.",
            401,
        ),
    ]

    request_ids = set()

    with TestClient(app) as client:
        assert app.state.langfuse is not None, (
            "Langfuse is not configured."
        )

        for name, endpoint, message, expected in scenarios:
            response = client.post(
                endpoint,
                json={"message": message},
            )

            request_id = response.headers.get("X-Request-ID")

            print("Scenario:", name)
            print("HTTP status:", response.status_code)
            print("Request ID:", request_id)
            print("Response:", response.json())

            assert response.status_code == expected
            assert request_id
            assert request_id not in request_ids

            request_ids.add(request_id)

            print("PASS")
            print()

    print("M7 API tracing demo: 3/3 passed")
    print("Langfuse flushed on application shutdown.")


if __name__ == "__main__":
    main()
