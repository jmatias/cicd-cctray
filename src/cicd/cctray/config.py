from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import os
import yaml


@dataclass(frozen=True)
class Account:
    token_env: str
    api_base_url: str = "https://api.github.com"
    api_version: str = "2022-11-28"


@dataclass(frozen=True)
class Target:
    account: str
    owner: str
    repo: str
    workflow: Optional[str] = None
    name: Optional[str] = None


@dataclass(frozen=True)
class Server:
    listen: str = "0.0.0.0"
    port: int = 8080


@dataclass(frozen=True)
class Config:
    server: Server
    cache_ttl_seconds: int
    accounts: Dict[str, Account]
    targets: List[Target]


def load_config(path: str) -> Config:
    with open(path, "r", encoding="utf-8") as f:
        raw: Dict[str, Any] = yaml.safe_load(f) or {}

    srv_raw = raw.get("server") or {}
    server = Server(
        listen=str(srv_raw.get("listen", "0.0.0.0")),
        port=int(srv_raw.get("port", 8080)),
    )

    cache_ttl_seconds = int(raw.get("cache_ttl_seconds", 15))
    if cache_ttl_seconds <= 0:
        cache_ttl_seconds = 15

    accounts_raw = raw.get("accounts") or {}
    accounts: Dict[str, Account] = {}
    for k, v in accounts_raw.items():
        v = v or {}
        accounts[str(k)] = Account(
            token_env=str(v.get("token_env", "")),
            api_base_url=str(v.get("api_base_url", "https://api.github.com")),
            api_version=str(v.get("api_version", "2022-11-28")),
        )

    targets_raw = raw.get("targets") or []
    targets: List[Target] = []
    for t in targets_raw:
        t = t or {}
        targets.append(
            Target(
                account=str(t.get("account", "")),
                owner=str(t.get("owner", "")),
                repo=str(t.get("repo", "")),
                workflow=(str(t.get("workflow")) if t.get("workflow") is not None else None),
                name=(str(t.get("name")) if t.get("name") is not None else None),
            )
        )

    return Config(server=server, cache_ttl_seconds=cache_ttl_seconds, accounts=accounts, targets=targets)


def config_path() -> str:
    return os.environ.get("CONFIG_PATH", "/etc/cicd.cctray/config.yaml")
