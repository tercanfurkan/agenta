"""Tests for agent factory and configuration."""

from unittest.mock import MagicMock, patch

import pytest

from agenta.config import Settings


def test_settings_defaults():
    settings = Settings()
    assert settings.aws_region == "us-east-1"
    assert settings.model_provider == "bedrock"
    assert settings.dangerous_mode is False
    assert settings.memory_id == ""


def test_settings_from_env(monkeypatch):
    monkeypatch.setenv("AGENTA_AWS_REGION", "eu-west-1")
    monkeypatch.setenv("AGENTA_MODEL_ID", "anthropic.claude-haiku-4-5-20251001")
    monkeypatch.setenv("AGENTA_DANGEROUS_MODE", "true")

    settings = Settings()
    assert settings.aws_region == "eu-west-1"
    assert settings.model_id == "anthropic.claude-haiku-4-5-20251001"
    assert settings.dangerous_mode is True


def test_get_local_tools_without_memory():
    from agenta.agent import get_local_tools

    settings = Settings()
    tools = get_local_tools(settings)
    assert len(tools) == 2  # curl_endpoint, dns_lookup


def test_get_local_tools_with_memory(monkeypatch):
    monkeypatch.setenv("AGENTA_MEMORY_ID", "test-memory-id")

    from agenta.agent import get_local_tools

    settings = Settings()
    tools = get_local_tools(settings)
    assert len(tools) == 4  # diagnostics + memory tools


@patch("agenta.agent.BedrockModel")
def test_build_model_bedrock(mock_bedrock):
    from agenta.agent import build_model

    settings = Settings()
    build_model(settings)

    mock_bedrock.assert_called_once_with(
        model_id=settings.model_id,
        region_name=settings.aws_region,
    )


def test_build_model_unknown_provider():
    from agenta.agent import build_model

    settings = Settings(model_provider="unknown")
    with pytest.raises(ValueError, match="Unknown model provider"):
        build_model(settings)
