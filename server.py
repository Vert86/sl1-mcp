"""
MCP server that bridges Claude Code to ScienceLogic SL1 (Skylar One) 12.x.
"""
import json

from mcp.server.fastmcp import FastMCP

from sl1_client import SL1Client, SL1Error
from ssh_client import SL1SSHClient, SSHError

mcp = FastMCP("sciencelogic-sl1")


def _client():
    return SL1Client()


def _ssh_client():
    return SL1SSHClient()


@mcp.tool()
def get_active_events(
    limit: int = 50,
    severity: str | None = None,
    organization: str | None = None,
    device_id: str | None = None,
) -> str:
    """Fetch active (non-cleared) events/alerts from SL1."""
    try:
        client = _client()
        params = {"limit": str(limit), "hide_filterinfo": "1"}
        idx = 0
        if severity is not None:
            params[f"filter.{idx}.severity.eq"] = str(severity)
            idx += 1
        if organization is not None:
            params[f"filter.{idx}.organization.eq"] = str(organization)
            idx += 1
        if device_id is not None:
            params[f"filter.{idx}.device.eq"] = str(device_id)

        events = client.get("/api/event", params=params)
        if isinstance(events, list) and len(events) <= 20:
            detailed = []
            for ev in events:
                event_id = ev.get("URI", "").rstrip("/").split("/")[-1]
                if event_id:
                    detail = client.get(f"/api/event/{event_id}")
                    detailed.append({
                        "id": event_id,
                        "uri": ev.get("URI"),
                        "message": detail.get("message") or ev.get("description"),
                        "severity": detail.get("severity"),
                        "organization": detail.get("organization"),
                        "aligned_resource": detail.get("aligned_resource"),
                        "aligned_resource_name": detail.get("aligned_resource_name"),
                        "date_first": detail.get("date_first"),
                        "date_last": detail.get("date_last"),
                        "event_policy": detail.get("event_policy"),
                    })
            return json.dumps(detailed, indent=2, default=str)

        return json.dumps(events, indent=2, default=str)
    except SL1Error as exc:
        return f"SL1 error: {exc}"
    except Exception as exc:
        return f"Unexpected error: {exc}"


@mcp.tool()
def get_cleared_events(
    limit: int = 50,
    severity: str | None = None,
    organization: str | None = None,
) -> str:
    """Fetch cleared events/alerts from SL1."""
    try:
        client = _client()
        params = {"limit": str(limit), "hide_filterinfo": "1"}
        idx = 0
        if severity is not None:
            params[f"filter.{idx}.severity.eq"] = str(severity)
            idx += 1
        if organization is not None:
            params[f"filter.{idx}.organization.eq"] = str(organization)

        events = client.get("/api/cleared_event", params=params)
        return json.dumps(events, indent=2, default=str)
    except SL1Error as exc:
        return f"SL1 error: {exc}"
    except Exception as exc:
        return f"Unexpected error: {exc}"


@mcp.tool()
def get_event_detail(event_id: str) -> str:
    """Fetch full details for a single SL1 event by its ID."""
    try:
        client = _client()
        event = client.get(f"/api/event/{event_id}")
        return json.dumps(event, indent=2, default=str)
    except SL1Error as exc:
        return f"SL1 error: {exc}"
    except Exception as exc:
        return f"Unexpected error: {exc}"


@mcp.tool()
def run_sl1_script(script: str, timeout: int = 120) -> str:
    """Run a Python script on the SL1 appliance via SSH."""
    try:
        ssh = _ssh_client()
        result = ssh.run_script(script, timeout=timeout)
        return json.dumps(result, indent=2, default=str)
    except SSHError as exc:
        return f"SSH error: {exc}"
    except Exception as exc:
        return f"Unexpected error: {exc}"


if __name__ == "__main__":
    mcp.run(transport="stdio")
