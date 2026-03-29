"""OAuth token management for AgentCore Gateway via Cognito."""

import time

import httpx

from agenta.config import Settings

_token_cache: dict[str, object] = {}


def get_oauth_token(settings: Settings) -> str:
    """Acquire or refresh an OAuth token from Cognito.

    Uses client_credentials grant against the Cognito token endpoint
    discovered from the OIDC discovery URL.
    """
    cached = _token_cache.get("token")
    if cached and _token_cache.get("expires_at", 0) > time.time():
        return cached

    discovery_url = settings.gateway_discovery_url.rstrip("/")
    well_known = f"{discovery_url}/.well-known/openid-configuration"

    with httpx.Client(timeout=10) as client:
        oidc_config = client.get(well_known).raise_for_status().json()
        token_endpoint = oidc_config["token_endpoint"]

        response = client.post(
            token_endpoint,
            data={
                "grant_type": "client_credentials",
                "client_id": settings.gateway_client_id,
                "client_secret": settings.gateway_client_secret,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        response.raise_for_status()
        token_data = response.json()

    access_token = token_data["access_token"]
    expires_in = token_data.get("expires_in", 3600)
    _token_cache["token"] = access_token
    _token_cache["expires_at"] = time.time() + expires_in - 60  # refresh 60s early

    return access_token
