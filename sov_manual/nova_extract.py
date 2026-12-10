"""Deterministic AST and SOV App contract extractor emitting sov.manual.factpack@1."""

from __future__ import annotations

import ast
import hashlib
import json
import re
import subprocess
import tomllib
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "sov.manual.factpack@1"
_SKIP_DIRS = frozenset(
    {
        ".git",
        ".venv",
        "venv",
        "__pycache__",
        "node_modules",
        "dist",
        "build",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        "manual-build",
        "htmlcov",
    }
)
_HTTP_METHODS = frozenset({"get", "post", "put", "patch", "delete", "options", "head"})
_CONTRACT_RE = re.compile(r"\bsov\.[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*@\d+\b")
_TOOL_NAME_RE = re.compile(r"^\s*-?\s*name:\s*['\"]?([a-z][a-z0-9_]*\.[a-z][a-z0-9_]*)['\"]?")
_TIER_LINE_RE = re.compile(r"^\s*tier:\s*['\"]?([a-z0-9_-]+)['\"]?")
_POLICY_KEY_RE = re.compile(r"^\s*([a-z][a-z0-9_]*\.[a-z][a-z0-9_]*)\s*:\s*([a-z0-9_-]*)")


def _git_value(repo: Path, args: list[str]) -> str:
    try:
        proc = subprocess.run(
            ["git", "-c", "core.fsmonitor=", "--no-optional-locks", *args],
            cwd=repo,
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return proc.stdout.strip() if proc.returncode == 0 else ""


def _iter_python_files(repo: Path) -> list[Path]:
    found: list[Path] = []
    for path in sorted(repo.rglob("*.py")):
        if any(part in _SKIP_DIRS for part in path.relative_to(repo).parts):
            continue
        if path.is_symlink() or not path.is_file():
            continue
        found.append(path)
    return found


def _extract_decorator_route(dec: ast.expr) -> tuple[str, str] | None:
    if not isinstance(dec, ast.Call) or not isinstance(dec.func, ast.Attribute):
        return None
    method = dec.func.attr.lower()
    if method not in _HTTP_METHODS or not dec.args:
        return None
    first = dec.args[0]
    if isinstance(first, ast.Constant) and isinstance(first.value, str):
        return method.upper(), first.value
    return None


def _is_column_expr(expr: ast.expr | None) -> bool:
    if not isinstance(expr, ast.Call):
        return False
    fn = expr.func
    name = fn.id if isinstance(fn, ast.Name) else (fn.attr if isinstance(fn, ast.Attribute) else "")
    return name in {"Column", "mapped_column"}


def _inspect_assign_item(item: ast.stmt) -> tuple[str, str]:
    if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
        return ("", item.target.id) if _is_column_expr(item.value) else ("", "")
    if not isinstance(item, ast.Assign):
        return "", ""
    for target in item.targets:
        if not isinstance(target, ast.Name):
            continue
        if target.id == "__tablename__" and isinstance(item.value, ast.Constant):
            if isinstance(item.value.value, str):
                return item.value.value, ""
        elif _is_column_expr(item.value):
            return "", target.id
    return "", ""


def _extract_model_info(node: ast.ClassDef, rel_path: str) -> dict[str, Any] | None:
    tablename = ""
    columns: list[str] = []
    for item in node.body:
        tname, col = _inspect_assign_item(item)
        if tname:
            tablename = tname
        if col:
            columns.append(col)
    if not tablename:
        return None
    return {
        "class_name": node.name,
        "table": tablename,
        "columns": columns,
        "file": rel_path,
        "line": node.lineno,
    }


def _collect_routes_and_models(
    tree: ast.Module, repo_name: str, rel: str
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    routes: list[dict[str, Any]] = []
    models: list[dict[str, Any]] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for dec in node.decorator_list:
                r = _extract_decorator_route(dec)
                if r:
                    routes.append(
                        {
                            "repo": repo_name,
                            "method": r[0],
                            "path": r[1],
                            "handler": node.name,
                            "file": rel,
                            "line": node.lineno,
                        }
                    )
        elif isinstance(node, ast.ClassDef):
            m = _extract_model_info(node, rel)
            if m:
                m["repo"] = repo_name
                models.append(m)
    return routes, models


def _inspect_python_file(
    repo_name: str, repo: Path, py_path: Path
) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]], set[str]]:
    rel = py_path.relative_to(repo).as_posix()
    text = py_path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    contracts = set(_CONTRACT_RE.findall(text))
    try:
        tree = ast.parse(text, filename=rel)
    except SyntaxError:
        return {"file": rel, "lines": len(lines), "symbols": []}, [], [], contracts

    routes, models = _collect_routes_and_models(tree, repo_name, rel)
    symbols = [
        {
            "kind": "class" if isinstance(n, ast.ClassDef) else "func",
            "name": n.name,
            "line": n.lineno,
        }
        for n in tree.body
        if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    return {"file": rel, "lines": len(lines), "symbols": symbols}, routes, models, contracts


def _parse_policy_tiers(policy_file: Path) -> dict[str, str]:
    if not policy_file.is_file():
        return {}
    tiers: dict[str, str] = {}
    current = ""
    for line in policy_file.read_text(encoding="utf-8", errors="replace").splitlines():
        tm = _TOOL_NAME_RE.match(line)
        if tm:
            current = tm.group(1)
            continue
        km = _POLICY_KEY_RE.match(line)
        if km:
            current = km.group(1)
            if km.group(2):
                tiers[current] = km.group(2)
            continue
        tier_m = _TIER_LINE_RE.match(line)
        if tier_m and current:
            tiers[current] = tier_m.group(1)
    return tiers


def _parse_pack_tools(pack_dir: Path, repo_name: str, repo: Path) -> list[dict[str, Any]]:
    tools_file = pack_dir / "tools.yaml"
    if not tools_file.is_file():
        return []
    tiers = _parse_policy_tiers(pack_dir / "policy.yaml")
    tools: list[dict[str, Any]] = []
    seen: set[str] = set()
    rel = tools_file.relative_to(repo).as_posix()
    for lineno, line in enumerate(
        tools_file.read_text(encoding="utf-8", errors="replace").splitlines(), start=1
    ):
        m = _TOOL_NAME_RE.match(line)
        if m and m.group(1) not in seen:
            name = m.group(1)
            seen.add(name)
            tools.append(
                {
                    "name": name,
                    "tier": tiers.get(name, "declared"),
                    "repo": repo_name,
                    "file": rel,
                    "line": lineno,
                }
            )
    return tools


def _extract_packs(repo_name: str, repo: Path) -> tuple[list[dict[str, Any]], set[str]]:
    packs: list[dict[str, Any]] = []
    contracts: set[str] = set()
    packs_root = repo / "packs"
    if not packs_root.is_dir():
        return packs, contracts
    for manifest in sorted(packs_root.glob("*/sov-app.toml")):
        if manifest.is_symlink():
            continue
        pack_dir = manifest.parent.resolve()
        try:
            pack_dir.relative_to(repo)
        except ValueError:
            continue
        try:
            data = tomllib.loads(manifest.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError:
            continue
        raw_app = data.get("app")
        app_block: dict[str, Any] = raw_app if isinstance(raw_app, dict) else data
        raw_c = data.get("contracts")
        cblock: dict[str, Any] = raw_c if isinstance(raw_c, dict) else {}
        consumes = [str(x) for x in cblock.get("consumes", []) if isinstance(x, str)]
        produces = [str(x) for x in cblock.get("produces", []) if isinstance(x, str)]
        contracts.update(consumes)
        contracts.update(produces)
        tools = _parse_pack_tools(pack_dir, repo_name, repo)
        packs.append(
            {
                "repo": repo_name,
                "expert_id": str(app_block.get("id") or pack_dir.name),
                "manifest": manifest.relative_to(repo).as_posix(),
                "consumes": consumes,
                "produces": produces,
                "tools": tools,
                "skills": sorted(
                    p.relative_to(pack_dir).as_posix() for p in pack_dir.rglob("SKILL.md")
                ),
            }
        )
    return packs, contracts


def extract_repo_facts(repo_path: Path) -> dict[str, Any]:
    repo = repo_path.resolve()
    name = repo.name
    sha = _git_value(repo, ["rev-parse", "--short=12", "HEAD"])
    branch = _git_value(repo, ["rev-parse", "--abbrev-ref", "HEAD"])
    dirty = bool(_git_value(repo, ["status", "--porcelain"]))

    files: list[dict[str, Any]] = []
    routes: list[dict[str, Any]] = []
    models: list[dict[str, Any]] = []
    contracts: set[str] = set()

    for py_path in _iter_python_files(repo):
        f_entry, f_routes, f_models, f_contracts = _inspect_python_file(name, repo, py_path)
        files.append(f_entry)
        routes.extend(f_routes)
        models.extend(f_models)
        contracts.update(f_contracts)

    packs, pack_contracts = _extract_packs(name, repo)
    contracts.update(pack_contracts)

    return {
        "name": name,
        "root": str(repo),
        "git_sha": sha or "untracked",
        "branch": branch or "unknown",
        "dirty": dirty,
        "python_files": len(files),
        "total_lines": sum(int(f["lines"]) for f in files),
        "routes": routes,
        "models": models,
        "packs": packs,
        "contracts": sorted(contracts),
        "files": files,
    }


def extract_factpack(repo_paths: list[Path]) -> dict[str, Any]:
    repos = [extract_repo_facts(Path(p)) for p in repo_paths]
    all_routes = [r for repo in repos for r in repo["routes"]]
    all_models = [m for repo in repos for m in repo["models"]]
    all_packs = [p for repo in repos for p in repo["packs"]]
    all_tools = [t for p in all_packs for t in p["tools"]]
    all_contracts = sorted({c for repo in repos for c in repo["contracts"]})

    payload: dict[str, Any] = {
        "schema": SCHEMA_VERSION,
        "repo_count": len(repos),
        "summary": {
            "python_files": sum(r["python_files"] for r in repos),
            "routes": len(all_routes),
            "models": len(all_models),
            "packs": len(all_packs),
            "tools": len(all_tools),
            "contracts": len(all_contracts),
        },
        "contracts": all_contracts,
        "repos": repos,
    }
    digest = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    payload["factpack_sha256"] = digest
    return payload
