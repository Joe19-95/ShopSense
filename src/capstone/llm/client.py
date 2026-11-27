from litellm import completion
from capstone.settings import Settings
from capstone.llm.reliability import call_model
from capstone.observability.logging import get_logger
from capstone.observability.tracing import trace_llm_generation
from typing import Any

logger = get_logger(__name__)


class EmptyModelResponseError(ValueError):
    """The model returned no usable text."""


def generate_text(
    messages: list[dict[str, str]],
    settings: Settings,
    *,
    json_mode: bool = False,
) -> str:
    logger.info(
        "llm_call_started model=%s",
        settings.llm_model,
    )

    with trace_llm_generation(
        settings.llm_model,
        settings.llm_max_tokens,
    ) as observation:
        response = call_model(
            lambda: completion(
                model=settings.llm_model,
                messages=messages,
                **({"response_format": {"type": "json_object"}} if json_mode else {}),
                api_key=settings.llm_api_key.get_secret_value(),
                max_tokens=settings.llm_max_tokens,
                timeout=settings.llm_timeout_seconds,
                stream=False,
                num_retries=0,
                **({"api_base": settings.llm_api_base} if settings.llm_api_base else {}),
            ),
            dependency=f"generation:{settings.llm_model}",
        )

        # Telemetry is best-effort.
        #
        # Some tests, providers, or malformed responses may not
        # contain usage information. Missing telemetry must never
        # change the application's normal response handling.
        usage = getattr(response, "usage", None)

        prompt_tokens = getattr(
            usage,
            "prompt_tokens",
            None,
        )
        completion_tokens = getattr(
            usage,
            "completion_tokens",
            None,
        )
        total_tokens = getattr(
            usage,
            "total_tokens",
            None,
        )

        usage_details = {}

        if isinstance(prompt_tokens, int):
            usage_details["input"] = prompt_tokens

        if isinstance(completion_tokens, int):
            usage_details["output"] = completion_tokens

        if isinstance(total_tokens, int):
            usage_details["total"] = total_tokens

        hidden_params = getattr(
            response,
            "_hidden_params",
            None,
        )

        if hidden_params is None:
            hidden_params = getattr(
                response,
                "hidden_params",
                None,
            )

        if isinstance(hidden_params, dict):
            response_cost = hidden_params.get(
                "response_cost"
            )
        else:
            response_cost = getattr(
                hidden_params,
                "response_cost",
                None,
            )

        telemetry_update = {}

        if usage_details:
            telemetry_update[
                "usage_details"
            ] = usage_details

        if isinstance(response_cost, (int, float)):
            telemetry_update["cost_details"] = {
                "total": float(response_cost),
            }

        if telemetry_update:
            observation.update(
                **telemetry_update,
            )

        # Preserve the original ShopSense validation behavior.
        if not response.choices:
            raise EmptyModelResponseError(
                "The model returned no answer choices."
            )

        content = response.choices[0].message.content

        if (
            not isinstance(content, str)
            or not content.strip()
        ):
            raise EmptyModelResponseError(
                "The model returned no usable text."
            )

        observation.update(
            output={"status": "success"},
        )

    logger.info(
        "llm_call_completed model=%s total_tokens=%s",
        settings.llm_model,
        total_tokens,
    )

    return content

def generate_tool_message(
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]],
    settings: Settings,
) -> dict[str, Any]:
    logger.info(
        "llm_tool_call_started model=%s",
        settings.llm_model,
    )

    with trace_llm_generation(
        settings.llm_model,
        settings.llm_max_tokens,
        operation="generate_tool_message",
    ) as observation:
        response = call_model(
            lambda: completion(
                model=settings.llm_model,
                messages=messages,
                tools=tools,
                tool_choice="auto",
                api_key=settings.llm_api_key.get_secret_value(),
                max_tokens=settings.llm_max_tokens,
                timeout=settings.llm_timeout_seconds,
                stream=False,
                num_retries=0,
                **({"api_base": settings.llm_api_base} if settings.llm_api_base else {}),
            ),
            dependency=f"generation:{settings.llm_model}",
        )

        usage = getattr(response, "usage", None)

        prompt_tokens = getattr(
            usage,
            "prompt_tokens",
            None,
        )
        completion_tokens = getattr(
            usage,
            "completion_tokens",
            None,
        )
        total_tokens = getattr(
            usage,
            "total_tokens",
            None,
        )

        usage_details = {}

        if isinstance(prompt_tokens, int):
            usage_details["input"] = prompt_tokens

        if isinstance(completion_tokens, int):
            usage_details["output"] = completion_tokens

        if isinstance(total_tokens, int):
            usage_details["total"] = total_tokens

        hidden_params = getattr(
            response,
            "_hidden_params",
            None,
        )

        if hidden_params is None:
            hidden_params = getattr(
                response,
                "hidden_params",
                None,
            )

        if isinstance(hidden_params, dict):
            response_cost = hidden_params.get(
                "response_cost"
            )
        else:
            response_cost = getattr(
                hidden_params,
                "response_cost",
                None,
            )

        telemetry_update = {}

        if usage_details:
            telemetry_update[
                "usage_details"
            ] = usage_details

        if isinstance(response_cost, (int, float)):
            telemetry_update["cost_details"] = {
                "total": float(response_cost),
            }

        if telemetry_update:
            observation.update(
                **telemetry_update,
            )

        # Preserve original ShopSense validation.
        if not response.choices:
            raise EmptyModelResponseError(
                "The model returned no answer choices."
            )

        message = response.choices[0].message

        has_text = (
            isinstance(message.content, str)
            and bool(message.content.strip())
        )

        if not message.tool_calls and not has_text:
            raise EmptyModelResponseError(
                "The model returned neither text nor tool calls."
            )

        observation.update(
            output={"status": "success"},
        )

    logger.info(
        "llm_tool_call_completed model=%s total_tokens=%s",
        settings.llm_model,
        total_tokens,
    )

    return message.model_dump(exclude_none=True)

