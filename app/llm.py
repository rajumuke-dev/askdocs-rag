"""Client for any OpenAI-compatible chat completions API (OpenAI, Ollama, vLLM, LM Studio...)."""

import os

import httpx

from app.rag import LLM, Messages


def from_env() -> LLM | None:
    base_url = os.getenv("LLM_BASE_URL")
    if not base_url:
        return None
    model = os.getenv("LLM_MODEL", "llama3.2")
    api_key = os.getenv("LLM_API_KEY")
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    url = f"{base_url.rstrip('/')}/chat/completions"

    def complete(messages: Messages) -> str:
        response = httpx.post(
            url, json={"model": model, "messages": messages, "temperature": 0}, headers=headers, timeout=120
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]

    return complete
