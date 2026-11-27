from capstone.llm.client import generate_text
from capstone.settings import Settings


settings = Settings()

messages = [
    {
        "role": "user",
        "content": "Reply with exactly: ShopSense connection successful",
    }
]

text = generate_text(messages=messages, settings=settings)

print(text)