from capstone.settings import Settings


settings = Settings()

print("Model:", settings.llm_model)
print("Max tokens:", settings.llm_max_tokens)
print("Timeout:", settings.llm_timeout_seconds)
print("Max tokens type:", type(settings.llm_max_tokens).__name__)