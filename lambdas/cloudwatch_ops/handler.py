"""CloudWatch operations Lambda handler for AgentCore Gateway."""

import json
from datetime import datetime, timedelta, timezone

import boto3


def handler(event, context):
    """Route to the appropriate CloudWatch tool function."""
    tool_name = context.client_context.custom["bedrockAgentCoreToolName"].split("___")[1]
    routes = {
        "get_active_alarms": get_active_alarms,
        "get_alarm_history": get_alarm_history,
        "get_metric_data": get_metric_data,
    }
    if tool_name not in routes:
        return {"error": f"Unknown tool: {tool_name}"}

    params = json.loads(event["body"]) if isinstance(event.get("body"), str) else event.get("body", {})
    return routes[tool_name](params)


def get_active_alarms(params: dict) -> dict:
    """List all CloudWatch alarms currently in ALARM state."""
    client = boto3.client("cloudwatch")
    kwargs = {"StateValue": "ALARM"}
    namespace = params.get("namespace")
    if namespace:
        kwargs["AlarmNamePrefix"] = ""  # API doesn't filter by namespace directly

    response = client.describe_alarms(**kwargs)
    alarms = response["MetricAlarms"]

    if namespace:
        alarms = [a for a in alarms if a.get("Namespace") == namespace]

    return {
        "alarms": [
            {
                "name": a["AlarmName"],
                "metric": a["MetricName"],
                "namespace": a.get("Namespace", ""),
                "state": a["StateValue"],
                "reason": a.get("StateReason", ""),
                "updated": a.get("StateUpdatedTimestamp", "").isoformat()
                if isinstance(a.get("StateUpdatedTimestamp"), datetime)
                else str(a.get("StateUpdatedTimestamp", "")),
            }
            for a in alarms
        ],
        "count": len(alarms),
    }


def get_alarm_history(params: dict) -> dict:
    """Get recent alarm state changes."""
    client = boto3.client("cloudwatch")
    alarm_name = params.get("alarm_name", "")
    hours = params.get("hours", 24)

    kwargs = {
        "HistoryItemType": "StateUpdate",
        "StartDate": datetime.now(timezone.utc) - timedelta(hours=hours),
        "EndDate": datetime.now(timezone.utc),
        "MaxRecords": params.get("max_records", 50),
    }
    if alarm_name:
        kwargs["AlarmName"] = alarm_name

    response = client.describe_alarm_history(**kwargs)

    return {
        "history": [
            {
                "alarm_name": item["AlarmName"],
                "timestamp": item["Timestamp"].isoformat()
                if isinstance(item["Timestamp"], datetime)
                else str(item["Timestamp"]),
                "summary": item.get("HistorySummary", ""),
            }
            for item in response["AlarmHistoryItems"]
        ]
    }


def get_metric_data(params: dict) -> dict:
    """Query CloudWatch metric data points."""
    client = boto3.client("cloudwatch")
    namespace = params["namespace"]
    metric_name = params["metric_name"]
    period = params.get("period", 300)
    hours = params.get("hours", 1)
    stat = params.get("stat", "Average")
    dimensions = params.get("dimensions", [])

    end_time = datetime.now(timezone.utc)
    start_time = end_time - timedelta(hours=hours)

    response = client.get_metric_statistics(
        Namespace=namespace,
        MetricName=metric_name,
        StartTime=start_time,
        EndTime=end_time,
        Period=period,
        Statistics=[stat],
        Dimensions=[{"Name": d["name"], "Value": d["value"]} for d in dimensions],
    )

    datapoints = sorted(response["Datapoints"], key=lambda x: x["Timestamp"])

    return {
        "metric": metric_name,
        "namespace": namespace,
        "datapoints": [
            {
                "timestamp": dp["Timestamp"].isoformat()
                if isinstance(dp["Timestamp"], datetime)
                else str(dp["Timestamp"]),
                "value": dp.get(stat, 0),
                "unit": dp.get("Unit", ""),
            }
            for dp in datapoints
        ],
    }
