"""Gateway cleanup utilities."""

import logging

import boto3

logger = logging.getLogger(__name__)


def teardown_gateway(region: str, pool_id: str, gateway_name: str = "agenta-incident-gateway") -> None:
    """Remove Gateway and associated Cognito resources."""
    try:
        from bedrock_agentcore_starter_toolkit import gateway as gw_toolkit
    except ImportError:
        raise RuntimeError(
            "bedrock-agentcore-starter-toolkit is required for gateway teardown."
        )

    logger.info("Tearing down gateway '%s' in %s...", gateway_name, region)

    # Delete gateway
    gw_toolkit.delete_gateway(region=region, name=gateway_name)

    # Delete Cognito resources
    cognito = boto3.client("cognito-idp", region_name=region)

    # List and delete domain
    pool = cognito.describe_user_pool(UserPoolId=pool_id)
    domain = pool["UserPool"].get("Domain")
    if domain:
        cognito.delete_user_pool_domain(Domain=domain, UserPoolId=pool_id)

    cognito.delete_user_pool(UserPoolId=pool_id)

    logger.info("Teardown complete.")
