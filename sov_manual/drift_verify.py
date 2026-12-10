"""Deterministic drift verifier checking Markdown citations against sov.manual.factpack@1."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from sov_manual.verdict import Verdict

_ANCHOR_RE = re.compile(
    r"`([a-zA-Z0-9_.-]+/[a-zA-Z0-9_./-]+\.(?:py|toml|yaml|yml|json|ts|tsx|js|html|css|sh)):L?(\d+)(?:-\d+)?`"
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
    route_paths: set[str] = set()
    tools: set[str] = set()
    contracts: set[str] = set(factpack.get("contracts", []))

    for repo in factpack.get("repos", []):
        rname = str(repo["name"])
        repo_roots[rname] = Path(repo["root"])
        for f in repo.get("files", []):
            file_lines[f"{rname}/{f['file']}"] = int(f["lines"])
        for r in repo.get("routes", []):
            np = _norm_route(str(r["path"]))
            routes.add((str(r["method"]).upper(), np))
            route_paths.add(np)
        for p in repo.get("packs", []):
            for t in p.get("tools", []):
                tools.add(str(t["name"]))

    return {
        "repo_roots": repo_roots,
        "file_lines": file_lines,
        "routes": routes,
        "route_paths": route_paths,
        "tools": tools,
        "contracts": contracts,
    }


def _check_anchor(citation: str, line_no: int, idx: dict[str, Any]) -> dict[str, str] | None:
    if citation in idx["file_lines"]:
        max_lines = idx["file_lines"][citation]
        if 1 <= line_no <= max_lines:
            return None
        return {
            "kind": "anchor",
            "citation": f"{citation}:{line_no}",
            "reason": f"line {line_no} exceeds file length {max_lines}",
        }

    parts = citation.split("/", 1)
    if len(parts) == 2 and parts[0] in idx["repo_roots"]:
        root = idx["repo_roots"][parts[0]].resolve()
        disk = (root / parts[1]).resolve()
        try:
            disk.relative_to(root)
        except ValueError:
            return {
                "kind": "anchor",
                "citation": f"{citation}:{line_no}",
                "reason": "path escapes repository root",
            }
        if disk.is_file():
            nlines = len(disk.read_text(encoding="utf-8", errors="replace").splitlines())
            if 1 <= line_no <= max(nlines, 1):
                return None
            return {
                "kind": "anchor",
                "citation": f"{citation}:{line_no}",
                "reason": f"line {line_no} exceeds file length {nlines}",
            }

    return {
        "kind": "anchor",
        "citation": f"{citation}:{line_no}",
        "reason": "file not found in factpack or repository root",
    }


def _check_routes(routes_found: list[tuple[str, str]], idx: dict[str, Any]) -> list[dict[str, str]]:
    drifts: list[dict[str, str]] = []
    for method, rpath in routes_found:
        np = _norm_route(rpath)
        if (method, np) in idx["routes"] or np in idx["route_paths"]:
            continue
        if any(np.endswith(p) and p != "/" for _, p in idx["routes"]):
            continue
        drifts.append(
            {
                "kind": "route",
                "citation": f"{method} {rpath}",
                "reason": "route not found in extracted FastAPI routes",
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
    for rel_path, line_str in anchors:
        err = _check_anchor(rel_path, int(line_str), idx)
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
