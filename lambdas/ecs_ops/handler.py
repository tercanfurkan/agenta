"""ECS operations Lambda handler for AgentCore Gateway."""

import json

import boto3


def handler(event, context):
    """Route to the appropriate ECS tool function."""
    tool_name = context.client_context.custom["bedrockAgentCoreToolName"].split("___")[1]
    routes = {
        "list_services": list_services,
        "describe_service": describe_service,
        "restart_service": restart_service,
    }
    if tool_name not in routes:
        return {"error": f"Unknown tool: {tool_name}"}

    params = json.loads(event["body"]) if isinstance(event.get("body"), str) else event.get("body", {})
    return routes[tool_name](params)


def list_services(params: dict) -> dict:
    """List ECS services in a cluster."""
    client = boto3.client("ecs")
    cluster = params["cluster"]

    service_arns = []
    paginator = client.get_paginator("list_services")
    for page in paginator.paginate(cluster=cluster):
        service_arns.extend(page["serviceArns"])

    if not service_arns:
        return {"services": [], "count": 0}

    # Describe in batches of 10 (API limit)
    services = []
    for i in range(0, len(service_arns), 10):
        batch = service_arns[i : i + 10]
        response = client.describe_services(cluster=cluster, services=batch)
        for svc in response["services"]:
            services.append(
                {
                    "name": svc["serviceName"],
                    "status": svc["status"],
                    "desired_count": svc["desiredCount"],
                    "running_count": svc["runningCount"],
                    "pending_count": svc["pendingCount"],
                    "task_definition": svc["taskDefinition"].split("/")[-1],
                }
            )

    return {"services": services, "count": len(services)}


def describe_service(params: dict) -> dict:
    """Get detailed info about a specific ECS service."""
    client = boto3.client("ecs")
    cluster = params["cluster"]
    service_name = params["service"]

    response = client.describe_services(cluster=cluster, services=[service_name])

    if not response["services"]:
        return {"error": f"Service '{service_name}' not found in cluster '{cluster}'"}

    svc = response["services"][0]
    deployments = [
        {
            "id": d["id"],
            "status": d["status"],
            "desired_count": d["desiredCount"],
            "running_count": d["runningCount"],
            "pending_count": d["pendingCount"],
            "task_definition": d["taskDefinition"].split("/")[-1],
            "rollout_state": d.get("rolloutState", ""),
        }
        for d in svc.get("deployments", [])
    ]

    events = [
        {"timestamp": e["createdAt"].isoformat(), "message": e["message"]}
        for e in svc.get("events", [])[:10]
    ]

    return {
        "name": svc["serviceName"],
        "status": svc["status"],
        "desired_count": svc["desiredCount"],
        "running_count": svc["runningCount"],
        "pending_count": svc["pendingCount"],
        "task_definition": svc["taskDefinition"].split("/")[-1],
        "launch_type": svc.get("launchType", ""),
        "deployments": deployments,
        "recent_events": events,
    }


def restart_service(params: dict) -> dict:
    """Force a new deployment of an ECS service (rolling restart)."""
    client = boto3.client("ecs")
    cluster = params["cluster"]
    service_name = params["service"]

    response = client.update_service(
        cluster=cluster,
        service=service_name,
        forceNewDeployment=True,
    )

    svc = response["service"]
    return {
        "message": f"Rolling restart initiated for {service_name}",
        "service": svc["serviceName"],
        "status": svc["status"],
        "desired_count": svc["desiredCount"],
        "running_count": svc["runningCount"],
    }
