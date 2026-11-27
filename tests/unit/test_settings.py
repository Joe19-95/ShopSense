import pytest
from pydantic import ValidationError

from capstone.settings import Settings


def test_empty_api_key_is_rejected():
    with pytest.raises(ValidationError) as caught:
        Settings(
            _env_file=None,
            llm_model="test/model",
            llm_api_key="",
        )

    errors = caught.value.errors()

    assert errors[0]["loc"] == ("llm_api_key",)