"""Tests for cloudwatch_ops Lambda handler."""

from datetime import datetime, timezone
from unittest.mock import patch

from tests.conftest import make_lambda_context

from lambdas.cloudwatch_ops.handler import handler


@patch("lambdas.cloudwatch_ops.handler.boto3")
def test_get_active_alarms(mock_boto3):
    mock_cw = mock_boto3.client.return_value
    mock_cw.describe_alarms.return_value = {
        "MetricAlarms": [
            {
                "AlarmName": "HighCPU",
                "MetricName": "CPUUtilization",
                "Namespace": "AWS/EC2",
                "StateValue": "ALARM",
                "StateReason": "Threshold crossed",
                "StateUpdatedTimestamp": datetime(2026, 1, 1, tzinfo=timezone.utc),
            }
        ]
    }

    context = make_lambda_context("get_active_alarms")
    result = handler({"body": "{}"}, context)

    assert result["count"] == 1
    assert result["alarms"][0]["name"] == "HighCPU"
    assert result["alarms"][0]["state"] == "ALARM"


@patch("lambdas.cloudwatch_ops.handler.boto3")
def test_get_active_alarms_with_namespace_filter(mock_boto3):
    mock_cw = mock_boto3.client.return_value
    mock_cw.describe_alarms.return_value = {
        "MetricAlarms": [
            {
                "AlarmName": "HighCPU",
                "MetricName": "CPUUtilization",
                "Namespace": "AWS/EC2",
                "StateValue": "ALARM",
                "StateReason": "",
                "StateUpdatedTimestamp": datetime(2026, 1, 1, tzinfo=timezone.utc),
            },
            {
                "AlarmName": "HighMem",
                "MetricName": "MemoryUtilization",
                "Namespace": "AWS/ECS",
                "StateValue": "ALARM",
                "StateReason": "",
                "StateUpdatedTimestamp": datetime(2026, 1, 1, tzinfo=timezone.utc),
            },
        ]
    }

    context = make_lambda_context("get_active_alarms")
    result = handler({"body": '{"namespace": "AWS/EC2"}'}, context)

    assert result["count"] == 1
    assert result["alarms"][0]["name"] == "HighCPU"


@patch("lambdas.cloudwatch_ops.handler.boto3")
def test_get_alarm_history(mock_boto3):
    mock_cw = mock_boto3.client.return_value
    mock_cw.describe_alarm_history.return_value = {
        "AlarmHistoryItems": [
            {
                "AlarmName": "HighCPU",
                "Timestamp": datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc),
                "HistorySummary": "Alarm went to ALARM",
            }
        ]
    }

    context = make_lambda_context("get_alarm_history")
    result = handler({"body": '{"alarm_name": "HighCPU", "hours": 12}'}, context)

    assert len(result["history"]) == 1
    assert result["history"][0]["alarm_name"] == "HighCPU"


@patch("lambdas.cloudwatch_ops.handler.boto3")
def test_get_metric_data(mock_boto3):
    mock_cw = mock_boto3.client.return_value
    mock_cw.get_metric_statistics.return_value = {
        "Datapoints": [
            {
                "Timestamp": datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc),
                "Average": 75.5,
                "Unit": "Percent",
            }
        ]
    }

    context = make_lambda_context("get_metric_data")
    result = handler(
        {"body": '{"namespace": "AWS/EC2", "metric_name": "CPUUtilization"}'},
        context,
    )

    assert result["metric"] == "CPUUtilization"
    assert len(result["datapoints"]) == 1
    assert result["datapoints"][0]["value"] == 75.5


def test_unknown_tool():
    context = make_lambda_context("nonexistent_tool")
    result = handler({"body": "{}"}, context)
    assert "error" in result
