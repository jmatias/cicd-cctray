from __future__ import annotations

from dataclasses import dataclass
from typing import Optional
import xml.etree.ElementTree as ET
from datetime import datetime, timezone


@dataclass(frozen=True)
class CCProject:
    name: str
    activity: str
    last_build_status: str
    last_build_label: str
    last_build_time: str
    web_url: str


def run_to_project(
    *,
    display_name: str,
    status: str,
    conclusion: Optional[str],
    label: str,
    updated_at: Optional[str],
    created_at: Optional[str],
    web_url: str,
) -> CCProject:
    activity = "Building" if status in ("in_progress", "queued") else "Sleeping"
    last_build_status = _map_status(status=status, conclusion=conclusion)

    t = _iso8601(updated_at) or _iso8601(created_at) or ""
    return CCProject(
        name=display_name,
        activity=activity,
        last_build_status=last_build_status,
        last_build_label=label,
        last_build_time=t,
        web_url=web_url,
    )


def _map_status(*, status: str, conclusion: Optional[str]) -> str:
    if status != "completed":
        return "Unknown"
    if conclusion is None:
        return "Unknown"

    c = conclusion.lower()
    if c == "success":
        return "Success"
    if c == "failure":
        return "Failure"
    if c in ("cancelled", "timed_out", "action_required", "stale"):
        return "Exception"
    if c in ("skipped", "neutral"):
        return "Success"
    return "Unknown"


def _iso8601(s: Optional[str]) -> Optional[str]:
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    except Exception:
        return None


def render_xml(projects: list[CCProject]) -> bytes:
    root = ET.Element("Projects")
    for p in projects:
        ET.SubElement(
            root,
            "Project",
            attrib={
                "name": p.name,
                "activity": p.activity,
                "lastBuildStatus": p.last_build_status,
                "lastBuildLabel": p.last_build_label,
                "lastBuildTime": p.last_build_time,
                "webUrl": p.web_url,
            },
        )
    # ElementTree doesn't pretty-print by default; CCTray consumers don't require it.
    return ET.tostring(root, encoding="utf-8", xml_declaration=False) + b"\n"
