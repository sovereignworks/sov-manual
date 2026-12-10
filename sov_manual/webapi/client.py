"""urllib client implementing ManualPort. dependencies=[] stays intact."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from sov_manual.errors import Refusal
from sov_manual.port import ManualPort

DEFAULT_BASE = "http://127.0.0.1:18776"


class UrlTransport:
    def __init__(self, base: str = DEFAULT_BASE, timeout: float = 120) -> None:
        self.base = base.rstrip("/")
        self.timeout = timeout

    def request(self, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
        data = None
        headers = {"Accept": "application/json"}
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base + path, data=data, method=method.upper(), headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read()
                return resp.status, json.loads(raw.decode("utf-8")) if raw else {}
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            try:
                parsed = json.loads(raw.decode("utf-8")) if raw else {}
            except json.JSONDecodeError:
                parsed = {"error": "http_error", "message": raw.decode("utf-8", errors="replace")}
            return exc.code, parsed


class HttpManualPort(ManualPort):
    def __init__(self, transport: Any | None = None, base: str = DEFAULT_BASE) -> None:
        self.transport = transport or UrlTransport(base)

    def _get(self, path: str) -> dict:
        status, body = self.transport.request("GET", path)
        if status >= 400:
            detail = body.get("detail") if isinstance(body, dict) else body
            if isinstance(detail, dict) and "error" in detail:
                raise Refusal(detail["error"], detail.get("message") or str(detail))
            raise Refusal("http_error", str(body))
        return body

    def _post(self, path: str, payload: dict) -> dict:
        status, body = self.transport.request("POST", path, payload)
        if status >= 400:
            detail = body.get("detail") if isinstance(body, dict) else body
            if isinstance(detail, dict) and "error" in detail:
                raise Refusal(detail["error"], detail.get("message") or str(detail))
            raise Refusal("http_error", str(body))
        return body

    def health(self, deep: bool = False) -> dict:
        q = "?deep=true" if deep else ""
        return self._get("/health" + q)

    def skew(self) -> dict:
        return self._get("/skew")

    def inspect(self, repository: str, *, ref=None, config=None, output=None) -> dict:
        return self._post(
            "/inspect",
            {"repository": repository, "ref": ref, "config": config, "output": output},
        )

    def plan(self, repository: str, *, ref=None, config=None, output=None) -> dict:
        return self._post(
            "/plan",
            {"repository": repository, "ref": ref, "config": config, "output": output},
        )

    def build(self, repository: str, *, ref=None, config=None, output=None) -> dict:
        return self._post(
            "/build",
            {"repository": repository, "ref": ref, "config": config, "output": output},
        )

    def verify(self, build_directory: str) -> dict:
        return self._post("/verify", {"build_directory": build_directory})

    def render(self, build_directory: str, *, fmt: str = "markdown") -> dict:
        return self._post("/render", {"build_directory": build_directory, "format": fmt})

    def exercise(self, repository: str, *, ref=None, config=None, output=None) -> dict:
        return self._post(
            "/exercise",
            {"repository": repository, "ref": ref, "config": config, "output": output},
        )

    def rules_index(self) -> dict:
        return self._get("/rules")

    def rules_search(self, query: str, *, limit: int = 8) -> dict:
        return self._post("/rules/search", {"query": query, "limit": limit})

    def rules_get(self, section_id: str) -> dict:
        return self._post("/rules/get", {"id": section_id})

    def rules_example(self, kind: str) -> dict:
        return self._post("/rules/example", {"kind": kind})

    def writer_brief(self) -> dict:
        return self._get("/writer-brief")

    def get_evidence(self, build_directory: str, name: str) -> dict:
        return self._post("/evidence", {"build_directory": build_directory, "name": name})

    def list_sources(self, build_directory: str) -> dict:
        return self._post("/sources", {"build_directory": build_directory})

    def put_chapter(self, build_directory: str, chapter_id: str, markdown: str) -> dict:
        return self._post(
            "/chapter",
            {"build_directory": build_directory, "id": chapter_id, "markdown": markdown},
        )

    def lint(self, build_directory: str) -> dict:
        return self._post("/lint", {"build_directory": build_directory})
