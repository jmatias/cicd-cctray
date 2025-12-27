from __future__ import annotations

from dataclasses import dataclass
from typing import Optional
import requests


@dataclass(frozen=True)
class WorkflowRun:
    id: int
    run_number: Optional[int]
    status: str
    conclusion: Optional[str]
    html_url: str
    updated_at: Optional[str]
    created_at: Optional[str]


class GitHubClient:
    def __init__(self, api_base_url: str, api_version: str, token: str, timeout_seconds: int = 10) -> None:
        self.base = api_base_url.rstrip("/")
        self.api_version = api_version
        self.token = token
        self.timeout = timeout_seconds

    def _headers(self) -> dict:
        return {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {self.token}",
            "X-GitHub-Api-Version": self.api_version,
        }

    def latest_run_repo(self, owner: str, repo: str) -> WorkflowRun:
        url = f"{self.base}/repos/{owner}/{repo}/actions/runs"
        resp = requests.get(url, headers=self._headers(), params={"per_page": 1}, timeout=self.timeout)
        resp.raise_for_status()
        data = resp.json()
        runs = data.get("workflow_runs") or []
        if not runs:
            raise RuntimeError("no workflow runs found")
        return _parse_run(runs[0])

    def latest_run_workflow(self, owner: str, repo: str, workflow: str) -> WorkflowRun:
        url = f"{self.base}/repos/{owner}/{repo}/actions/workflows/{workflow}/runs"
        resp = requests.get(url, headers=self._headers(), params={"per_page": 1}, timeout=self.timeout)
        resp.raise_for_status()
        data = resp.json()
        runs = data.get("workflow_runs") or []
        if not runs:
            raise RuntimeError("no workflow runs found")
        return _parse_run(runs[0])


def _parse_run(r: dict) -> WorkflowRun:
    return WorkflowRun(
        id=int(r.get("id") or 0),
        run_number=(int(r["run_number"]) if r.get("run_number") is not None else None),
        status=str(r.get("status") or ""),
        conclusion=(str(r["conclusion"]) if r.get("conclusion") is not None else None),
        html_url=str(r.get("html_url") or ""),
        updated_at=(str(r["updated_at"]) if r.get("updated_at") is not None else None),
        created_at=(str(r["created_at"]) if r.get("created_at") is not None else None),
    )
