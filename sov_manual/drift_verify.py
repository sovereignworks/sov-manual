"""Deterministic drift verifier checking Markdown citations against sov.manual.factpack@1."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from sov_manual.verdict import Verdict

_ANCHOR_RE = re.compile(
    r"`([a-zA-Z0-9_.-]+/[a-zA-Z0-9_./-]+\.(?:py|toml|yaml|yml|json|ts|tsx|js|html|css|sh)):L?(\d+)(?:-L?(\d+))?`"
)
_ROUTE_RE = re.compile(r"`(GET|POST|PUT|PATCH|DELETE)\s+(/[a-zA-Z0-9_./{}-]+)`")
_TOOL_RE = re.compile(r"`((?:codex|cover|publish|sovworks|manual)\.[a-z][a-z0-9_]*)`")
_CONTRACT_RE = re.compile(r"`(sov\.[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*@\d+)`")
_PARAM_RE = re.compile(r"\{[^}]+\}")


def _norm_route(path: str) -> str:
    return _PARAM_RE.sub("{}", path.rstrip("/") or "/")


def _index_factpack(factpack: dict[str, Any]) -> dict[str, Any]:
    repo_roots: dict[str, Path] = {}
    file_lines: dict[str, int] = {}
    routes: set[tuple[str, str]] = set()
    tools: set[str] = set()
    contracts: set[str] = set(factpack.get("contracts", []))

    for repo in factpack.get("repos", []):
        rname = str(repo["name"])
        repo_roots[rname] = Path(repo["root"])
        for f in repo.get("files", []):
            file_lines[f"{rname}/{f['file']}"] = int(f["lines"])
        for r in repo.get("routes", []):
            routes.add((str(r["method"]).upper(), _norm_route(str(r["path"]))))
        for p in repo.get("packs", []):
            for t in p.get("tools", []):
                tools.add(str(t["name"]))

    return {
        "repo_roots": repo_roots,
        "file_lines": file_lines,
        "routes": routes,
        "tools": tools,
        "contracts": contracts,
    }


def _resolve_file_lines(citation: str, idx: dict[str, Any]) -> tuple[int | None, str]:
    if citation in idx["file_lines"]:
        return int(idx["file_lines"][citation]), ""
    parts = citation.split("/", 1)
    if len(parts) == 2 and parts[0] in idx["repo_roots"]:
        root = idx["repo_roots"][parts[0]].resolve()
        disk = (root / parts[1]).resolve()
        try:
            disk.relative_to(root)
        except ValueError:
            return None, "path escapes repository root"
        if disk.is_file():
            return len(disk.read_text(encoding="utf-8", errors="replace").splitlines()), ""
    return None, "file not found in factpack or repository root"


def _check_anchor(
    citation: str, start_line: int, end_line: int | None, idx: dict[str, Any]
) -> dict[str, str] | None:
    label = f"{citation}:{start_line}-{end_line}" if end_line is not None else f"{citation}:{start_line}"
    max_lines, err = _resolve_file_lines(citation, idx)
    if max_lines is None:
        return {"kind": "anchor", "citation": label, "reason": err}
    if start_line < 1 or start_line > max(max_lines, 1):
        return {
            "kind": "anchor",
            "citation": label,
            "reason": f"line {start_line} exceeds file length {max_lines}",
        }
    if end_line is not None and (end_line < start_line or end_line > max(max_lines, 1)):
        return {
            "kind": "anchor",
            "citation": label,
            "reason": f"end line {end_line} invalid for file length {max_lines}",
        }
    return None


def _check_routes(routes_found: list[tuple[str, str]], idx: dict[str, Any]) -> list[dict[str, str]]:
    drifts: list[dict[str, str]] = []
    for method, rpath in routes_found:
        np = _norm_route(rpath)
        if (method.upper(), np) not in idx["routes"]:
            drifts.append(
                {
                    "kind": "route",
                    "citation": f"{method} {rpath}",
                    "reason": "exact (method, path) not found in extracted FastAPI routes",
                }
            )
    return drifts


def _check_set(
    items: list[str], known: set[str], kind: str, reason: str
) -> list[dict[str, str]]:
    return [{"kind": kind, "citation": item, "reason": reason} for item in items if item not in known]


def verify_markdown_against_factpack(markdown: str, factpack: dict[str, Any]) -> dict[str, Any]:
    idx = _index_factpack(factpack)
    anchors = _ANCHOR_RE.findall(markdown)
    routes_found = _ROUTE_RE.findall(markdown)
    tools_found = sorted(set(_TOOL_RE.findall(markdown)))
    contracts_found = sorted(set(_CONTRACT_RE.findall(markdown)))

    drifts: list[dict[str, str]] = []
    for rel_path, start_str, end_str in anchors:
        end_no = int(end_str) if end_str else None
        err = _check_anchor(rel_path, int(start_str), end_no, idx)
        if err:
            drifts.append(err)
    drifts.extend(_check_routes(routes_found, idx))
    drifts.extend(
        _check_set(tools_found, idx["tools"], "tool", "tool not declared in any pack tools.yaml")
    )
    drifts.extend(
        _check_set(
            contracts_found, idx["contracts"], "contract", "contract version not found in factpack"
        )
    )

    checked = len(anchors) + len(routes_found) + len(tools_found) + len(contracts_found)
    verdict = Verdict.UNKNOWN if checked == 0 else (Verdict.FAIL if drifts else Verdict.PASS)
    return {
        "verdict": verdict.value,
        "ok": verdict == Verdict.PASS,
        "checked": {
            "anchors": len(anchors),
            "routes": len(routes_found),
            "tools": len(tools_found),
            "contracts": len(contracts_found),
            "total": checked,
        },
        "drifts": drifts,
    }
