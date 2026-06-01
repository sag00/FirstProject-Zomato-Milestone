import pytest

from src.config import Settings, get_settings, reset_settings


@pytest.fixture(autouse=True)
def _reset_settings():
    reset_settings()
    yield
    reset_settings()


def test_settings_defaults():
    settings = Settings()
    assert settings.max_candidates == 30
    assert settings.llm_provider == "groq"


def test_validate_llm_config_requires_groq_key():
    settings = Settings(llm_provider="groq", llm_api_key=None)
    with pytest.raises(ValueError, match="LLM_API_KEY"):
        settings.validate_llm_config()


def test_validate_llm_config_ollama_no_key():
    settings = Settings(llm_provider="ollama", llm_api_key=None)
    settings.validate_llm_config()


def test_data_path_must_not_be_directory(tmp_path):
    with pytest.raises(ValueError, match="must be a file"):
        Settings(data_path=tmp_path)


def test_redacted_dict_hides_api_key():
    settings = Settings(llm_api_key="secret-key")
    redacted = settings.redacted_dict()
    assert redacted["llm_api_key"] == "***REDACTED***"


def test_get_settings_cached():
    reset_settings()
    assert get_settings() is get_settings()
