"""Local diagnostic tools that run on the agent host (not via Gateway)."""

import socket
import subprocess

from strands import tool


@tool
def curl_endpoint(url: str, timeout: int = 10) -> dict:
    """Check if an HTTP endpoint is reachable and measure response time.

    Use this to verify that a service endpoint is responding and to check
    HTTP status codes, response times, and basic connectivity.

    Args:
        url: The URL to check (e.g., https://api.example.com/health).
        timeout: Request timeout in seconds. Default: 10.
    """
    try:
        result = subprocess.run(
            [
                "curl",
                "-s",
                "-o", "/dev/null",
                "-w", '{"status_code":%{http_code},"time_total":%{time_total},"time_connect":%{time_connect},"time_starttransfer":%{time_starttransfer}}',
                "-m", str(timeout),
                "-L",
                url,
            ],
            capture_output=True,
            text=True,
            timeout=timeout + 5,
        )

        import json
        metrics = json.loads(result.stdout)
        return {
            "url": url,
            "reachable": metrics["status_code"] != 0,
            "status_code": metrics["status_code"],
            "time_total_s": metrics["time_total"],
            "time_connect_s": metrics["time_connect"],
            "time_first_byte_s": metrics["time_starttransfer"],
        }
    except subprocess.TimeoutExpired:
        return {"url": url, "reachable": False, "error": f"Timed out after {timeout}s"}
    except Exception as e:
        return {"url": url, "reachable": False, "error": str(e)}


@tool
def dns_lookup(hostname: str) -> dict:
    """Perform DNS resolution for a hostname.

    Use this to verify DNS is resolving correctly, check what IP addresses
    a hostname resolves to, and diagnose DNS-related connectivity issues.

    Args:
        hostname: The hostname to resolve (e.g., api.example.com).
    """
    try:
        results = socket.getaddrinfo(hostname, None)
        unique_ips = list({result[4][0] for result in results})
        families = list({
            "IPv4" if result[0] == socket.AF_INET else "IPv6"
            for result in results
        })

        return {
            "hostname": hostname,
            "resolved": True,
            "addresses": unique_ips,
            "address_families": families,
        }
    except socket.gaierror as e:
        return {
            "hostname": hostname,
            "resolved": False,
            "error": str(e),
        }
