from pathlib import Path



from pydantic import Field, SecretStr

from pydantic_settings import BaseSettings, SettingsConfigDict





PROJECT_ROOT = Path(__file__).resolve().parents[2]
MAX_CUSTOMER_MESSAGE_LENGTH = 10_000





class Settings(BaseSettings):

    model_config = SettingsConfigDict(

        env_file=PROJECT_ROOT / ".env",

        env_file_encoding="utf-8",

        extra="ignore",

    )



    llm_model: str = Field(min_length=1)

    llm_api_key: SecretStr = Field(min_length=1)

    llm_max_tokens: int = Field(default=500, gt=0)

    llm_timeout_seconds: float = Field(default=30, gt=0)
    llm_api_base: str | None = None
    embedding_model: str = Field(default="gemini/gemini-embedding-2", min_length=1)
    embedding_api_key: SecretStr | None = None

    langfuse_public_key: SecretStr | None = None

    langfuse_secret_key: SecretStr | None = None

    langfuse_base_url: str = "https://cloud.langfuse.com"