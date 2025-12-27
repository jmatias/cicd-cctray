from __future__ import annotations

import base64
import hmac
from typing import Optional
from flask import Request


def check_basic_auth(request: Request, user: str, password: str) -> bool:
    # If either is empty, treat as disabled.
    if not user and not password:
        return True

    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Basic "):
        return False
    try:
        raw = base64.b64decode(auth.split(" ", 1)[1]).decode("utf-8")
        u, p = raw.split(":", 1)
    except Exception:
        return False

    return hmac.compare_digest(u, user) and hmac.compare_digest(p, password)
