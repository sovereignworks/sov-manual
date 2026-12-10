"""Static product inspection. Bounded: not a code audit."""

from __future__ import annotations

import json
import re
from pathlib import Path

SKIP_DIRS = {
    ".git",
    "node_modules",
    "dist",
    "build",
    "__pycache__",
    ".venv",
    "venv",
    "target",
    "vendor",
    "tests",
}


def _read(path: Path, limit: int = 200_000) -> str:
    try:
        data = path.read_bytes()[:limit]
    except OSError:
        return ""
    return data.decode("utf-8", errors="replace")


def _walk_top(root: Path) -> list[str]:
    names = []
    try:
        for p in sorted(root.iterdir()):
            names.append(p.name + ("/" if p.is_dir() else ""))
    except OSError:
        pass
    return names


def _readme_commands(text: str) -> list[str]:
    found: list[str] = []
    for block in re.findall(r"```(?:bash|sh|shell|text|console)?\r?\n(.*?)```", text, re.S):
        for line in block.splitlines():
            line = line.strip().lstrip("$").strip()
            if line and not line.startswith("#"):
                found.append(line)
    for m in re.finditer(r"`([a-zA-Z0-9._-]+(?:\s+[a-zA-Z0-9._-]+){0,4})`", text):
        found.append(m.group(1))
    return found


def _argparse_entries(root: Path) -> list[tuple[str, str]]:
    """(subcommand, help text) from argparse add_parser string literals."""
    found: list[tuple[str, str]] = []
    pat = re.compile(
        r'add_parser\(\s*["\']([^"\']+)["\'](?:\s*,\s*help\s*=\s*["\']([^"\']*)["\'])?'
    )
    for py in root.rglob("*.py"):
        if any(part in SKIP_DIRS for part in py.parts):
            continue
        for m in pat.finditer(_read(py)):
            found.append((m.group(1), (m.group(2) or "").strip()))
    # last help wins per name
    by_name: dict[str, str] = {}
    for name, help_ in found:
        if name not in by_name or help_:
            by_name[name] = help_
    return sorted(by_name.items())


def _argparse_subcommands(root: Path) -> list[str]:
    return [name for name, _ in _argparse_entries(root)]


def _console_scripts(pyproject: str) -> list[str]:
    # [project.scripts] name = "module:func"
    scripts = []
    in_scripts = False
    for line in pyproject.splitlines():
        if line.strip() == "[project.scripts]":
            in_scripts = True
            continue
        if in_scripts:
            if line.startswith("[") and line.strip() != "[project.scripts]":
                break
            m = re.match(r"\s*([A-Za-z0-9._-]+)\s*=", line)
            if m:
                scripts.append(m.group(1))
    return scripts


def _main_metadata(pyproject: str) -> str:
    """Classify from core project metadata, not optional extras (server/mcp)."""
    return re.split(r"\[project\.optional-dependencies\]", pyproject, maxsplit=1)[0]


def _classify(root: Path, pyproject: str, pkg_json: str) -> str:
    blob = _main_metadata(pyproject) + pkg_json
    lower = blob.lower()
    if any(k in lower for k in ("electron", "tkinter", "pyqt", "godot", "wxpython")):
        return "desktop"
    if _console_scripts(pyproject):
        return "cli"
    if any(k in lower for k in ("fastapi", "flask", "django", "starlette", "express", "nextjs")):
        return "web"
    if (root / "package.json").exists() and "bin" in pkg_json:
        return "cli"
    return "cli"


def inspect_repository(root: Path) -> dict:
    """Inventory user-facing surfaces. Does not execute the product."""
    pyproject = _read(root / "pyproject.toml")
    pkg_json = _read(root / "package.json")
    readme = ""
    for name in ("README.md", "README.txt", "README"):
        if (root / name).exists():
            readme = _read(root / name)
            break

    m = re.search(r'(?m)^description\s*=\s*"([^"]+)"', pyproject)
    promise = (m.group(1).strip() if m else "") or ""
    if not promise:
        for line in readme.splitlines():
            line = line.strip()
            if line and not line.startswith("#") and not line.startswith("|"):
                promise = line
                break

    scripts = _console_scripts(pyproject)
    entries = _argparse_entries(root)
    subcmds = [name for name, _ in entries]
    helps = {name: help_ for name, help_ in entries if help_}
    readme_cmds = _readme_commands(readme)
    surface = _classify(root, pyproject, pkg_json)

    name = None
    m = re.search(r'(?m)^name\s*=\s*"([^"]+)"', pyproject)
    if m:
        name = m.group(1)
    if not name:
        m = re.search(r'"name"\s*:\s*"([^"]+)"', pkg_json)
        name = m.group(1) if m else root.name

    # Prefer implemented subcommands over README claims.
    implemented = set(subcmds)
    readme_tokens: list[tuple[str, str]] = []
    for cmd in readme_cmds:
        parts = cmd.split()
        if len(parts) >= 2:
            readme_tokens.append((cmd, parts[1]))
        elif parts:
            readme_tokens.append((cmd, parts[0]))

    conflicts = []
    stale_readme = []
    for raw, token in readme_tokens:
        if implemented and token not in implemented and token not in scripts:
            if token in {name, "pip", "python", "install", ".", "git"}:
                continue
            if re.match(r"^[a-z][a-z0-9-]*$", token):
                stale_readme.append(raw)
                conflicts.append(
                    {
                        "kind": "stale_command",
                        "readme": raw,
                        "token": token,
                        "implemented": sorted(implemented),
                        "selected": sorted(implemented),
                    }
                )

    primary_cmd = scripts[0] if scripts else name
    jobs = []
    if primary_cmd:
        jobs.append({"id": "install", "outcome": f"Install {name}", "kind": "setup"})
        jobs.append({"id": "first-run", "outcome": f"Run {name} successfully", "kind": "tutorial"})
    for sc in subcmds[:15]:
        outcome = helps.get(sc) or f"Run {sc}"
        if outcome.lower().startswith("use "):
            outcome = outcome[4:].strip() or outcome
        jobs.append({"id": f"task-{sc}", "outcome": outcome, "kind": "cookbook", "command": sc})

    product_map = {
        "product": {
            "name": name,
            "primary_surface": surface,
            "entry_points": scripts,
            "subcommands": subcmds,
            "command_help": helps,
            "promise": promise,
            "top_level": _walk_top(root),
        },
        "primary_reader": (
            f"A person comfortable with a {surface} who has never used {name}."
        ),
        "jobs": jobs,
        "readme_commands": readme_cmds,
        "conflicts": conflicts,
        "stale_readme_commands": stale_readme,
    }
    return product_map


def write_inspect(build_dir: Path, product_map: dict) -> None:
    ev = build_dir / "evidence"
    ev.mkdir(parents=True, exist_ok=True)
    (ev / "product-map.json").write_text(
        json.dumps(product_map, indent=2) + "\n", encoding="utf-8"
    )
    questions = build_dir / "questions.md"
    limitations = build_dir / "limitations.md"
    conflicts = product_map.get("conflicts") or []
    if conflicts:
        lines = ["# Questions\n", "Conflicts were recorded and the implemented command won.\n"]
        for c in conflicts:
            lines.append(f"- README said `{c['readme']}`; code implements `{c['implemented']}`.\n")
        questions.write_text("".join(lines), encoding="utf-8")
    else:
        questions.write_text(
            "# Questions\n\nNo unresolved questions remain after inspection.\n",
            encoding="utf-8",
        )
    limitations.write_text(
        "# Limitations\n\n"
        "This build has not exercised the product yet. Runtime evidence is UNKNOWN until "
        "`sov-manual exercise` or `build` runs (execute_product=venv by default).\n",
        encoding="utf-8",
    )
