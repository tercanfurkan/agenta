"""Automated Gateway provisioning using bedrock-agentcore-starter-toolkit."""

import json
import logging
from pathlib import Path

import boto3

logger = logging.getLogger(__name__)

LAMBDA_DIR = Path(__file__).resolve().parent.parent.parent.parent / "lambdas"
SCHEMA_DIR = LAMBDA_DIR / "schemas"


def provision_gateway(region: str) -> dict:
    """Provision AgentCore Gateway with Cognito and Lambda targets.

    Returns dict with gateway_url, client_id, client_secret, discovery_url.
    """
    try:
        from bedrock_agentcore_starter_toolkit import gateway as gw_toolkit
    except ImportError:
        raise RuntimeError(
            "bedrock-agentcore-starter-toolkit is required for gateway setup. "
            "Install it with: pip install bedrock-agentcore-starter-toolkit"
        )

    logger.info("Provisioning AgentCore Gateway in %s...", region)

    # Create Cognito resources for OAuth
    cognito = boto3.client("cognito-idp", region_name=region)
    user_pool = cognito.create_user_pool(
        PoolName="agenta-gateway-pool",
        Policies={
            "PasswordPolicy": {
                "MinimumLength": 8,
                "RequireUppercase": True,
                "RequireLowercase": True,
                "RequireNumbers": True,
                "RequireSymbols": False,
            }
        },
    )
    pool_id = user_pool["UserPool"]["Id"]

    domain_prefix = f"agenta-{pool_id.split('_')[1].lower()[:8]}"
    cognito.create_user_pool_domain(Domain=domain_prefix, UserPoolId=pool_id)

    resource_server = cognito.create_resource_server(
        UserPoolId=pool_id,
        Identifier="agenta-gateway",
        Name="Agenta Gateway",
        Scopes=[{"ScopeName": "invoke", "ScopeDescription": "Invoke gateway tools"}],
    )

    app_client = cognito.create_user_pool_client(
        UserPoolId=pool_id,
        ClientName="agenta-client",
        GenerateSecret=True,
        AllowedOAuthFlows=["client_credentials"],
        AllowedOAuthScopes=["agenta-gateway/invoke"],
        AllowedOAuthFlowsUserPoolClient=True,
    )

    client_id = app_client["UserPoolClient"]["ClientId"]
    client_secret = app_client["UserPoolClient"]["ClientSecret"]
    discovery_url = f"https://cognito-idp.{region}.amazonaws.com/{pool_id}"

    # Register Lambda targets with Gateway
    lambda_client = boto3.client("lambda", region_name=region)
    targets = _discover_lambda_targets(lambda_client, region)

    gateway_config = gw_toolkit.create_gateway(
        region=region,
        name="agenta-incident-gateway",
        targets=targets,
        auth_config={
            "type": "cognito",
            "user_pool_id": pool_id,
            "client_id": client_id,
        },
    )

    gateway_url = gateway_config["gateway_url"]

    logger.info("Gateway provisioned successfully at %s", gateway_url)

    return {
        "gateway_url": gateway_url,
        "client_id": client_id,
        "client_secret": client_secret,
        "discovery_url": discovery_url,
        "pool_id": pool_id,
    }


def _discover_lambda_targets(lambda_client, region: str) -> list[dict]:
    """Build Gateway target list from Lambda functions and their schemas."""
    targets = []
    service_domains = ["cloudwatch_ops", "log_ops", "ecs_ops", "ec2_ops"]

    for domain in service_domains:
        schema_file = SCHEMA_DIR / f"{domain}.json"
        if not schema_file.exists():
            logger.warning("Schema file not found: %s", schema_file)
            continue

        with open(schema_file) as f:
            tools = json.load(f)

        function_name = f"agenta-{domain.replace('_', '-')}"
        try:
            func = lambda_client.get_function(FunctionName=function_name)
            function_arn = func["Configuration"]["FunctionArn"]
        except lambda_client.exceptions.ResourceNotFoundException:
            logger.warning("Lambda %s not found, skipping", function_name)
            continue

        for tool in tools:
            targets.append(
                {
                    "name": f"{domain}___{tool['name']}",
                    "description": tool["description"],
                    "lambda_arn": function_arn,
                    "input_schema": tool.get("inputSchema", {}),
                }
            )

    return targets
