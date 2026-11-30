import pytest

from app.settings import ConfigurationError, load_settings


def test_refuses_to_start_without_a_key_or_explicit_anonymous_mode():
    with pytest.raises(ConfigurationError):
        load_settings({})


def test_negative_delay_is_refused():
    with pytest.raises(ConfigurationError):
        load_settings({"A2A_ALLOW_ANONYMOUS": "1", "STEP_DELAY_SECONDS": "-1"})


def test_defaults():
    settings = load_settings({"A2A_API_KEY": "k"})
    assert settings.auth_enabled
    assert settings.step_delay_seconds == 4.0
    assert settings.public_url == "http://localhost:8080/"
