from __future__ import annotations

import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from flask import Flask, Response, request

from .config import load_config, config_path
from .github import GitHubClient
from .cctray import render_xml, run_to_project, CCProject
from .auth import check_basic_auth

app = Flask(__name__)

_cache_body: bytes | None = None
_cache_expires_at: float = 0.0


@app.get("/healthz")
def healthz():
    return Response("ok\n", status=200, mimetype="text/plain")


#noinspection D
@app.get("/cctray.xml")
def cctray():
    global _cache_body, _cache_expires_at

    # Optional basic auth
    user = os.environ.get("BASIC_AUTH_USER", "")
    pw = os.environ.get("BASIC_AUTH_PASS", "")
    if (user or pw) and not check_basic_auth(request, user, pw):
        return Response(
            "Unauthorized\n",
            status=401,
            headers={"WWW-Authenticate": 'Basic realm="gh-cctray"'},
            mimetype="text/plain",
        )

    now = time.time()
    if _cache_body is not None and now < _cache_expires_at:
        return Response(_cache_body, status=200, mimetype="application/xml", headers={"Cache-Control": "no-store"})

    cfg = load_config(config_path())
    ttl = cfg.cache_ttl_seconds

    projects: list[CCProject] = []
    errors: list[str] = []

    def work(target_idx: int):
        t = cfg.targets[target_idx]
        acct = cfg.accounts.get(t.account)
        if acct is None:
            raise RuntimeError(f"unknown account '{t.account}'")
        token = os.environ.get(acct.token_env, "")
        if not token:
            raise RuntimeError(f"missing token env '{acct.token_env}'")

        gh = GitHubClient(api_base_url=acct.api_base_url, api_version=acct.api_version, token=token)

        display = t.name or (f"{t.owner}/{t.repo} :: {t.workflow}" if t.workflow else f"{t.owner}/{t.repo} :: latest")

        if t.workflow:
            run = gh.latest_run_workflow(t.owner, t.repo, t.workflow)
        else:
            run = gh.latest_run_repo(t.owner, t.repo)

        label = str(run.run_number) if run.run_number is not None else str(run.id)
        web_url = run.html_url or (f"https://github.com/{t.owner}/{t.repo}/actions" + (f"/workflows/{t.workflow}" if t.workflow else ""))

        return run_to_project(
            display_name=display,
            status=run.status,
            conclusion=run.conclusion,
            label=label,
            updated_at=run.updated_at,
            created_at=run.created_at,
            web_url=web_url,
        )

    with ThreadPoolExecutor(max_workers=min(16, max(1, len(cfg.targets)))) as ex:
        futs = {ex.submit(work, i): i for i in range(len(cfg.targets))}
        for fut in as_completed(futs):
            try:
                projects.append(fut.result())
            except Exception as e:
                idx = futs[fut]
                t = cfg.targets[idx]
                display = t.name or f"{t.owner}/{t.repo}"
                web_url = f"https://github.com/{t.owner}/{t.repo}/actions"
                projects.append(
                    CCProject(
                        name=display,
                        activity="Sleeping",
                        last_build_status="Exception",
                        last_build_label="",
                        last_build_time="",
                        web_url=web_url,
                    )
                )
                errors.append(f"{display}: {e}")

    body = render_xml(projects)

    _cache_body = body
    _cache_expires_at = time.time() + ttl

    # If there were errors, surface them in a header (handy for debugging, harmless to CCTray consumers)
    headers = {"Cache-Control": "no-store"}
    if errors:
        joined = "; ".join(errors)
        # avoid huge headers
        headers["X-gh-cctray-errors"] = (joined[:900] + "...") if len(joined) > 900 else joined

    return Response(body, status=200, mimetype="application/xml", headers=headers)


if __name__ == "__main__":
    # Dev-only run (prod uses gunicorn in Dockerfile)
    cfg = load_config(config_path())
    app.run(host=cfg.server.listen, port=cfg.server.port)
