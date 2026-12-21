# cloud/ollama_backend.py
import httpx
import ollama

from config import CHAT_MODEL, NUM_CTX, LLM_CHAT_TIMEOUT_SEC, LLM_CONNECT_TIMEOUT_SEC
from ollama_retry import chat_with_retry


class OllamaBackend:
    """Local generation, same client settings and retry wrapper as chat.py (Phase 14)."""

    def __init__(self, client=None, model: str | None = None):
        self._model = model or CHAT_MODEL
        self._client = client if client is not None else ollama.Client(timeout=httpx.Timeout(
            connect=LLM_CONNECT_TIMEOUT_SEC,
            read=LLM_CHAT_TIMEOUT_SEC,
            write=LLM_CONNECT_TIMEOUT_SEC,
            pool=LLM_CONNECT_TIMEOUT_SEC,
        ))

    def generate(self, system: str, messages: list) -> str:
        full = [{'role': 'system', 'content': system}] + list(messages)
        response = chat_with_retry(self._client, model=self._model, messages=full,
                                   options={'num_ctx': NUM_CTX})
        return response.message.content
