from litellm import embedding
from langfuse import get_client

from capstone.settings import Settings
from capstone.llm.reliability import call_model
from capstone.observability.learning import learning_step



def embed_texts(
    texts: list[str], *, settings: Settings
) -> list[list[float]]:
    if not texts:
        return []

    client = get_client()

    with learning_step("embedding"), client.start_as_current_observation(
        name="llm.embed_texts",
        as_type="embedding",
        model=settings.embedding_model,
    ) as observation:
        response = call_model(
            lambda: embedding(
                model=settings.embedding_model,
                input=texts,
                api_key=(settings.embedding_api_key or settings.llm_api_key).get_secret_value(),
                timeout=settings.llm_timeout_seconds,
                num_retries=0,
            ),
            dependency=f"embedding:{settings.embedding_model}",
        )

        usage = getattr(response, "usage", None)

        input_tokens = getattr(usage, "prompt_tokens", None)
        total_tokens = getattr(usage, "total_tokens", None)

        usage_details = {}

        if isinstance(input_tokens, int):
            usage_details["input"] = input_tokens

        if isinstance(total_tokens, int):
            usage_details["total"] = total_tokens

        hidden = getattr(response, "_hidden_params", None)

        if hidden is None:
            hidden = getattr(response, "hidden_params", None)

        cost = (
            hidden.get("response_cost")
            if isinstance(hidden, dict)
            else getattr(hidden, "response_cost", None)
        )

        telemetry = {}

        if usage_details:
            telemetry["usage_details"] = usage_details

        if isinstance(cost, (int, float)):
            telemetry["cost_details"] = {"total": float(cost)}

        if telemetry:
            observation.update(**telemetry)

        rows = sorted(
            response.data,
            key=lambda row: row["index"],
        )

        if [row["index"] for row in rows] != list(range(len(texts))):
            raise ValueError(
                "Expected one embedding for each input text."
            )

        return [row["embedding"] for row in rows]
