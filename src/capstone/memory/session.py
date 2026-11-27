from collections import deque


class SessionMemory:
    """Keep the three most recent completed exchanges for one conversation."""

    def __init__(self) -> None:
        self._exchanges: deque[tuple[str, str]] = deque(maxlen=3)

    def record_exchange(self, user_message: str, assistant_reply: str) -> None:
        self._exchanges.append((user_message, assistant_reply))

    def history(self) -> list[dict[str, str]]:
        messages: list[dict[str, str]] = []
                
        for user_message, assistant_reply in self._exchanges:
            messages.append({"role": "user", "content": user_message})
            messages.append({"role": "assistant", "content": assistant_reply})
        return messages