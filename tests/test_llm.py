import httpx

from app import llm


def test_from_env_disabled_without_base_url(monkeypatch):
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    assert llm.from_env() is None


def test_from_env_calls_openai_compatible_endpoint(monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "http://llm.local/v1/")
    monkeypatch.setenv("LLM_MODEL", "m")
    monkeypatch.setenv("LLM_API_KEY", "k")
    calls = {}

    def fake_post(url, json, headers, timeout):
        calls.update(url=url, json=json, headers=headers)
        return httpx.Response(
            200, json={"choices": [{"message": {"content": "hi"}}]}, request=httpx.Request("POST", url)
        )

    monkeypatch.setattr(llm.httpx, "post", fake_post)
    assert llm.from_env()([{"role": "user", "content": "q"}]) == "hi"
    assert calls["url"] == "http://llm.local/v1/chat/completions"
    assert calls["json"]["model"] == "m" and calls["json"]["temperature"] == 0
    assert calls["headers"] == {"Authorization": "Bearer k"}
