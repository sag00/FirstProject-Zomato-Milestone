import pytest

from src.config import Settings, reset_settings
from src.infrastructure.llm import MockLLMClient, create_llm_client
from src.infrastructure.llm.base import LLMClient, LLMError


@pytest.fixture(autouse=True)
def _reset_settings():
    reset_settings()
    yield
    reset_settings()


def test_create_mock_client():
    settings = Settings(llm_provider="mock")
    client = create_llm_client(settings=settings, provider="mock")
    assert isinstance(client, MockLLMClient)
    response = client.complete([{"role": "user", "content": "hi"}])
    assert "recommendations" in response


def test_groq_factory_requires_api_key():
    settings = Settings(llm_provider="groq", llm_api_key=None)
    with pytest.raises(ValueError, match="LLM_API_KEY"):
        create_llm_client(settings=settings, provider="groq")


def test_mock_client_records_calls():
    settings = Settings(llm_provider="mock")
    client = MockLLMClient(settings, response='{"ok": true}')
    messages = [{"role": "user", "content": "test"}]
    client.complete(messages, json_mode=True)
    assert client.calls == [messages]


class _FlakyClient(LLMClient):
    def __init__(self) -> None:
        settings = Settings(llm_provider="mock", llm_max_retries=3, llm_retry_backoff_seconds=0)
        super().__init__(settings)
        self.attempts = 0

    def complete(self, messages, *, json_mode=False) -> str:
        self.attempts += 1
        if self.attempts < 3:
            raise RuntimeError("transient")
        return "success"


def test_retry_succeeds_on_third_attempt():
    client = _FlakyClient()

    def operation():
        return client.complete([])

    assert client._with_retry(operation) == "success"
    assert client.attempts == 3


def test_retry_raises_llm_error_after_max_attempts():
    client = _FlakyClient()
    client.attempts = 0

    def always_fail():
        raise RuntimeError("down")

    with pytest.raises(LLMError, match="failed after"):
        client._with_retry(always_fail)


def test_estimate_tokens():
    messages = [{"role": "user", "content": "a" * 40}]
    assert LLMClient.estimate_tokens(messages) == 10
