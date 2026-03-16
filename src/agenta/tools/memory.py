"""Memory tools for incident history (Phase 2 - requires AGENTA_MEMORY_ID)."""

from strands import tool


@tool
def search_past_incidents(query: str, max_results: int = 5) -> dict:
    """Search past incident records for similar patterns.

    Use when investigating an incident to find if similar issues have occurred
    before and what the resolution was.

    Args:
        query: Natural language description of the incident or symptoms to search for.
        max_results: Maximum number of past incidents to return. Default: 5.
    """
    # Phase 2: Will integrate with AgentCore Memory
    return {
        "message": "Memory integration not yet configured. Set AGENTA_MEMORY_ID to enable.",
        "results": [],
    }


@tool
def record_incident_resolution(
    title: str,
    symptoms: str,
    root_cause: str,
    resolution: str,
    services_affected: str = "",
) -> dict:
    """Record an incident resolution for future reference.

    Use after an incident is resolved to save the details for future investigations.

    Args:
        title: Short title for the incident.
        symptoms: What symptoms were observed (alarms, errors, etc.).
        root_cause: The identified root cause.
        resolution: Steps taken to resolve the incident.
        services_affected: Comma-separated list of affected services.
    """
    # Phase 2: Will integrate with AgentCore Memory
    return {
        "message": "Memory integration not yet configured. Set AGENTA_MEMORY_ID to enable.",
        "recorded": False,
    }
