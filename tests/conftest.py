"""Shared test fixtures."""

import os
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest


@pytest.fixture(autouse=True)
def _aws_credentials():
    """Set dummy AWS credentials for moto."""
    os.environ["AWS_ACCESS_KEY_ID"] = "testing"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
    os.environ["AWS_SECURITY_TOKEN"] = "testing"
    os.environ["AWS_SESSION_TOKEN"] = "testing"
    os.environ["AWS_DEFAULT_REGION"] = "us-east-1"


def make_lambda_context(tool_name: str) -> MagicMock:
    """Create a mock Lambda context with bedrockAgentCoreToolName set."""
    context = MagicMock()
    context.client_context = SimpleNamespace(
        custom={"bedrockAgentCoreToolName": f"domain___{tool_name}"}
    )
    return context
