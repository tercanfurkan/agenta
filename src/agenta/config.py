from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"env_prefix": "AGENTA_", "protected_namespaces": ()}

    aws_region: str = "us-east-1"
    model_id: str = "anthropic.claude-sonnet-4-20250514"
    model_provider: str = "bedrock"  # bedrock | anthropic
    gateway_url: str = ""
    gateway_client_id: str = ""
    gateway_client_secret: str = ""
    gateway_discovery_url: str = ""
    memory_id: str = ""
    dangerous_mode: bool = False
