"""EC2 operations Lambda handler for AgentCore Gateway."""

import json

import boto3


def handler(event, context):
    """Route to the appropriate EC2 tool function."""
    tool_name = context.client_context.custom["bedrockAgentCoreToolName"].split("___")[1]
    routes = {
        "list_instances": list_instances,
        "describe_instance": describe_instance,
        "reboot_instance": reboot_instance,
    }
    if tool_name not in routes:
        return {"error": f"Unknown tool: {tool_name}"}

    params = json.loads(event["body"]) if isinstance(event.get("body"), str) else event.get("body", {})
    return routes[tool_name](params)


def list_instances(params: dict) -> dict:
    """List EC2 instances with optional filters."""
    client = boto3.client("ec2")
    filters = []

    state = params.get("state")
    if state:
        filters.append({"Name": "instance-state-name", "Values": [state]})

    tag_filters = params.get("tag_filters", [])
    for tag in tag_filters:
        filters.append({"Name": f"tag:{tag['key']}", "Values": [tag["value"]]})

    kwargs = {}
    if filters:
        kwargs["Filters"] = filters

    response = client.describe_instances(**kwargs)

    instances = []
    for reservation in response["Reservations"]:
        for inst in reservation["Instances"]:
            name = ""
            for tag in inst.get("Tags", []):
                if tag["Key"] == "Name":
                    name = tag["Value"]
                    break

            instances.append(
                {
                    "instance_id": inst["InstanceId"],
                    "name": name,
                    "state": inst["State"]["Name"],
                    "type": inst["InstanceType"],
                    "private_ip": inst.get("PrivateIpAddress", ""),
                    "public_ip": inst.get("PublicIpAddress", ""),
                    "launch_time": inst["LaunchTime"].isoformat()
                    if hasattr(inst.get("LaunchTime", ""), "isoformat")
                    else str(inst.get("LaunchTime", "")),
                }
            )

    return {"instances": instances, "count": len(instances)}


def describe_instance(params: dict) -> dict:
    """Get detailed info about a specific EC2 instance."""
    client = boto3.client("ec2")
    instance_id = params["instance_id"]

    response = client.describe_instances(InstanceIds=[instance_id])

    if not response["Reservations"] or not response["Reservations"][0]["Instances"]:
        return {"error": f"Instance {instance_id} not found"}

    inst = response["Reservations"][0]["Instances"][0]
    tags = {tag["Key"]: tag["Value"] for tag in inst.get("Tags", [])}

    # Get status checks
    status_response = client.describe_instance_status(InstanceIds=[instance_id])
    status_info = {}
    if status_response["InstanceStatuses"]:
        s = status_response["InstanceStatuses"][0]
        status_info = {
            "system_status": s["SystemStatus"]["Status"],
            "instance_status": s["InstanceStatus"]["Status"],
        }

    return {
        "instance_id": inst["InstanceId"],
        "name": tags.get("Name", ""),
        "state": inst["State"]["Name"],
        "type": inst["InstanceType"],
        "private_ip": inst.get("PrivateIpAddress", ""),
        "public_ip": inst.get("PublicIpAddress", ""),
        "vpc_id": inst.get("VpcId", ""),
        "subnet_id": inst.get("SubnetId", ""),
        "security_groups": [
            {"id": sg["GroupId"], "name": sg["GroupName"]}
            for sg in inst.get("SecurityGroups", [])
        ],
        "tags": tags,
        "launch_time": inst["LaunchTime"].isoformat()
        if hasattr(inst.get("LaunchTime", ""), "isoformat")
        else str(inst.get("LaunchTime", "")),
        **status_info,
    }


def reboot_instance(params: dict) -> dict:
    """Reboot an EC2 instance."""
    client = boto3.client("ec2")
    instance_id = params["instance_id"]

    client.reboot_instances(InstanceIds=[instance_id])

    return {
        "message": f"Reboot initiated for instance {instance_id}",
        "instance_id": instance_id,
    }
