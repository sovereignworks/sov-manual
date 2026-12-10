"""HTTP extra. FastAPI imported lazily. Default bind 127.0.0.1:18776."""

from __future__ import annotations

import ipaddress
import os
from typing import Any

from sov_manual.errors import Refusal
from sov_manual.local import LocalManualPort

DEFAULT_PORT = 18776


def _require_fastapi():
    try:
        from fastapi import FastAPI, HTTPException, Query
        from fastapi.encoders import jsonable_encoder
    except ImportError as exc:
        raise SystemExit(
            "sov-manual: the HTTP API needs the 'server' extra.\n"
            "    pip install 'sov-manual[server]'\n"
            f"  (missing: {exc.name})"
        ) from exc
    return FastAPI, HTTPException, Query, jsonable_encoder


def _is_loopback(host: str) -> bool:
    if host in {"127.0.0.1", "localhost", "::1"}:
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def create_app(port: Any = None) -> Any:
    FastAPI, HTTPException, Query, jsonable_encoder = _require_fastapi()
    brain = port or LocalManualPort()
    app = FastAPI(title="sov-manual")

    def _call(fn, *a, **k):
        try:
            return fn(*a, **k)
        except Refusal as exc:
            raise HTTPException(status_code=400, detail=jsonable_encoder(exc.as_dict())) from exc

    @app.get("/health")
    def health(deep: bool = Query(False)):
        return brain.health(deep=deep)

    @app.get("/skew")
    def skew():
        return brain.skew()

    @app.post("/inspect")
    def inspect(body: dict):
        return _call(
            brain.inspect,
            body["repository"],
            ref=body.get("ref"),
            config=body.get("config"),
            output=body.get("output"),
        )

    @app.post("/plan")
    def plan(body: dict):
        return _call(
            brain.plan,
            body["repository"],
            ref=body.get("ref"),
            config=body.get("config"),
            output=body.get("output"),
        )

    @app.post("/build")
    def build(body: dict):
        return _call(
            brain.build,
            body["repository"],
            ref=body.get("ref"),
            config=body.get("config"),
            output=body.get("output"),
        )

    @app.post("/exercise")
    def exercise(body: dict):
        return _call(
            brain.exercise,
            body["repository"],
            ref=body.get("ref"),
            config=body.get("config"),
            output=body.get("output"),
        )

    @app.post("/verify")
    def verify(body: dict):
        return _call(brain.verify, body["build_directory"])

    @app.post("/render")
    def render(body: dict):
        return _call(brain.render, body["build_directory"], fmt=body.get("format") or "markdown")

    @app.get("/rules")
    def rules_index():
        return _call(brain.rules_index)

    @app.post("/rules/search")
    def rules_search(body: dict):
        return _call(brain.rules_search, body.get("query") or "", limit=body.get("limit") or 8)

    @app.post("/rules/get")
    def rules_get(body: dict):
        return _call(brain.rules_get, body.get("id") or "")

    @app.post("/rules/example")
    def rules_example(body: dict):
        return _call(brain.rules_example, body.get("kind") or "")

    @app.get("/writer-brief")
    def writer_brief():
        return _call(brain.writer_brief)

    @app.post("/evidence")
    def get_evidence(body: dict):
        return _call(brain.get_evidence, body["build_directory"], body.get("name") or "")

    @app.post("/sources")
    def list_sources(body: dict):
        return _call(brain.list_sources, body["build_directory"])

    @app.post("/chapter")
    def put_chapter(body: dict):
        return _call(
            brain.put_chapter,
            body["build_directory"],
            body.get("id") or "",
            body.get("markdown") or "",
        )

    @app.post("/lint")
    def lint(body: dict):
        return _call(brain.lint, body["build_directory"])

    return app


def serve(host: str = "127.0.0.1", port: int = DEFAULT_PORT) -> None:
    if not _is_loopback(host) and not os.environ.get("SOV_MANUAL_TOKEN"):
        raise SystemExit(
            "sov-manual: refusing non-loopback bind without SOV_MANUAL_TOKEN "
            "(gate on a real key, never attendance)."
        )
    FastAPI, *_ = _require_fastapi()
    try:
        import uvicorn
    except ImportError as exc:
        raise SystemExit(
            "sov-manual: serve needs the 'server' extra.\n"
            f"    pip install 'sov-manual[server]'\n  (missing: {exc.name})"
        ) from exc
    uvicorn.run(create_app(), host=host, port=port)
