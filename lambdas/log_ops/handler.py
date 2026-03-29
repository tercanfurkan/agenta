"""CloudWatch Logs operations Lambda handler for AgentCore Gateway."""

import json
import time
from datetime import datetime, timedelta, timezone

import boto3


def handler(event, context):
    """Route to the appropriate log tool function."""
    tool_name = context.client_context.custom["bedrockAgentCoreToolName"].split("___")[1]
    routes = {
        "query_log_insights": query_log_insights,
        "get_recent_log_events": get_recent_log_events,
    }
    if tool_name not in routes:
        return {"error": f"Unknown tool: {tool_name}"}

    params = json.loads(event["body"]) if isinstance(event.get("body"), str) else event.get("body", {})
    return routes[tool_name](params)


def query_log_insights(params: dict) -> dict:
    """Run a CloudWatch Logs Insights query."""
    client = boto3.client("logs")
    log_group = params["log_group"]
    query = params["query"]
    hours = params.get("hours", 1)

    end_time = int(datetime.now(timezone.utc).timestamp())
    start_time = end_time - (hours * 3600)

    start_response = client.start_query(
        logGroupName=log_group,
        startTime=start_time,
        endTime=end_time,
        queryString=query,
    )
    query_id = start_response["queryId"]

    # Poll for results (max 30 seconds)
    for _ in range(30):
        result = client.get_query_results(queryId=query_id)
        if result["status"] in ("Complete", "Failed", "Cancelled"):
            break
        time.sleep(1)

    if result["status"] != "Complete":
        return {"error": f"Query {result['status']}", "query_id": query_id}

    return {
        "results": [
            {field["field"]: field["value"] for field in row}
            for row in result["results"]
        ],
        "statistics": result.get("statistics", {}),
        "count": len(result["results"]),
    }


def get_recent_log_events(params: dict) -> dict:
    """Get recent log events from a log group."""
    client = boto3.client("logs")
    log_group = params["log_group"]
    filter_pattern = params.get("filter_pattern", "")
    hours = params.get("hours", 1)
    limit = params.get("limit", 100)

    start_time = int((datetime.now(timezone.utc) - timedelta(hours=hours)).timestamp() * 1000)

    kwargs = {
        "logGroupName": log_group,
        "startTime": start_time,
        "limit": limit,
        "interleaved": True,
    }
    if filter_pattern:
        kwargs["filterPattern"] = filter_pattern

    response = client.filter_log_events(**kwargs)

    return {
        "events": [
            {
                "timestamp": datetime.fromtimestamp(
                    e["timestamp"] / 1000, tz=timezone.utc
                ).isoformat(),
                "message": e["message"].strip(),
                "log_stream": e["logStreamName"],
            }
            for e in response["events"]
        ],
        "count": len(response["events"]),
    }
