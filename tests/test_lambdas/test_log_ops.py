"""Tests for log_ops Lambda handler."""

from unittest.mock import patch

from tests.conftest import make_lambda_context

from lambdas.log_ops.handler import handler


@patch("lambdas.log_ops.handler.boto3")
def test_query_log_insights(mock_boto3):
    mock_logs = mock_boto3.client.return_value
    mock_logs.start_query.return_value = {"queryId": "test-query-id"}
    mock_logs.get_query_results.return_value = {
        "status": "Complete",
        "results": [
            [
                {"field": "@timestamp", "value": "2026-01-01 12:00:00"},
                {"field": "@message", "value": "ERROR something failed"},
            ]
        ],
        "statistics": {"recordsMatched": 1.0},
    }

    context = make_lambda_context("query_log_insights")
    result = handler(
        {
            "body": '{"log_group": "/ecs/my-service", "query": "fields @timestamp, @message | filter @message like /ERROR/"}'
        },
        context,
    )

    assert result["count"] == 1
    assert result["results"][0]["@message"] == "ERROR something failed"


@patch("lambdas.log_ops.handler.boto3")
def test_query_log_insights_timeout(mock_boto3):
    mock_logs = mock_boto3.client.return_value
    mock_logs.start_query.return_value = {"queryId": "test-query-id"}
    mock_logs.get_query_results.return_value = {
        "status": "Running",
        "results": [],
    }

    context = make_lambda_context("query_log_insights")
    # Will timeout because status never becomes Complete
    # But we mock time.sleep so it runs fast
    with patch("lambdas.log_ops.handler.time.sleep"):
        result = handler(
            {"body": '{"log_group": "/ecs/my-service", "query": "fields @timestamp"}'},
            context,
        )

    assert "error" in result


@patch("lambdas.log_ops.handler.boto3")
def test_get_recent_log_events(mock_boto3):
    mock_logs = mock_boto3.client.return_value
    mock_logs.filter_log_events.return_value = {
        "events": [
            {
                "timestamp": 1735689600000,  # 2025-01-01 00:00:00 UTC
                "message": "ERROR: connection refused\n",
                "logStreamName": "ecs/my-service/abc123",
            }
        ]
    }

    context = make_lambda_context("get_recent_log_events")
    result = handler(
        {"body": '{"log_group": "/ecs/my-service", "filter_pattern": "ERROR"}'},
        context,
    )

    assert result["count"] == 1
    assert "connection refused" in result["events"][0]["message"]


def test_unknown_tool():
    context = make_lambda_context("nonexistent_tool")
    result = handler({"body": "{}"}, context)
    assert "error" in result
