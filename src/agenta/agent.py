"""Agent factory — wires MCPClient, model, and tools together."""

from functools import partial

from mcp.client.streamable_http import streamablehttp_client
from strands import Agent
from strands.models.bedrock import BedrockModel
from strands.tools.mcp import MCPClient

from agenta.config import Settings
from agenta.gateway.auth import get_oauth_token
from agenta.system_prompt import SYSTEM_PROMPT
from agenta.tools.diagnostics import curl_endpoint, dns_lookup


def build_model(settings: Settings):
    """Build the model backend based on settings."""
    if settings.model_provider == "bedrock":
        return BedrockModel(
            model_id=settings.model_id,
            region_name=settings.aws_region,
        )
    elif settings.model_provider == "anthropic":
        from strands.models.anthropic import AnthropicModel

        return AnthropicModel(model_id=settings.model_id)
    else:
        raise ValueError(f"Unknown model provider: {settings.model_provider}")


def get_local_tools(settings: Settings) -> list:
    """Collect local (non-Gateway) tools based on settings."""
    tools = [curl_endpoint, dns_lookup]

    if settings.memory_id:
        from agenta.tools.memory import record_incident_resolution, search_past_incidents

        tools.extend([search_past_incidents, record_incident_resolution])

    return tools


def create_mcp_client(settings: Settings) -> MCPClient:
    """Create an MCPClient connected to the AgentCore Gateway."""
    token = get_oauth_token(settings)

    return MCPClient(
        partial(
            streamablehttp_client,
            url=settings.gateway_url,
            headers={"Authorization": f"Bearer {token}"},
        )
    )


def create_agent(settings: Settings) -> tuple[Agent, MCPClient]:
    """Create the incident response agent with Gateway and local tools.

    Returns (agent, mcp_client). The caller must manage the mcp_client lifecycle
    using a context manager.
    """
    model = build_model(settings)
    mcp_client = create_mcp_client(settings)
    local_tools = get_local_tools(settings)

    return (
        Agent(
            model=model,
            tools=[mcp_client, *local_tools],
            system_prompt=SYSTEM_PROMPT,
        ),
        mcp_client,
    )
