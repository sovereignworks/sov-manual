"""Replay commands taught in the composed manual against the disposable workspace."""

from __future__ import annotations

import json
import re
from pathlib import Path

from sov_manual.exercise import _product_argv, _run, _venv_bin, _venv_python, scrubbed_env


def taught_program_commands(markdown: str, prog: str) -> list[list[str]]:
    """Argv fragments taught as `{prog} ...`, excluding uninstall."""
    found: list[list[str]] = []
    seen: set[tuple[str, ...]] = set()
    pat = re.compile(r"`" + re.escape(prog) + r" ([^`]+)`")
    for m in pat.finditer(markdown):
        parts = m.group(1).split()
        if not parts or parts[0] in {"uninstall", "remove"}:
            continue
        key = tuple(parts)
        if key in seen:
            continue
        seen.add(key)
        found.append(parts)
    return found


def mark_observed(claims: list[dict], summary: dict) -> list[dict]:
    observed_subs = {
        r.get("subcommand")
        for r in summary.get("runs") or []
        if r.get("subcommand") and r.get("exit_code") == 0
    }
    out = []
    for claim in claims:
        c = dict(claim)
        src = dict(c.get("source") or {})
        text = c.get("claim") or ""
        for sc in observed_subs:
            if not sc:
                continue
            if f"the {sc} command" in text or text.endswith(f" {sc} command."):
                c["status"] = "observed"
                src["kind"] = "runtime-replay"
                src["path"] = f"evidence/runs/cmd-{sc}.json"
                c["source"] = src
                break
        out.append(c)
    return out


def replay_manual(
    build_dir: Path,
    *,
    markdown: str,
    product_map: dict,
    summary: dict,
) -> dict:
    scripts = product_map["product"].get("entry_points") or [product_map["product"]["name"]]
    prog = scripts[0]
    workspace = Path(summary["workspace"])
    venv = workspace / ".venv"
    bin_dir = _venv_bin(venv)
    tmp = workspace / ".tmp"
    env = scrubbed_env(bin_dir, tmp)
    taught = taught_program_commands(markdown, prog)
    results = []
    for args in taught:
        rec = _run(_product_argv(bin_dir, prog, args), cwd=workspace, env=env, timeout=60)
        rec["taught"] = f"{prog} {' '.join(args)}"
        rec["ok"] = rec.get("exit_code") == 0
        results.append(rec)
    failed = [r for r in results if not r["ok"]]
    report = {
        "program": prog,
        "taught_count": len(taught),
        "ok": not failed and bool(taught),
        "failed": [r["taught"] for r in failed],
        "results": results,
        "isolation": summary.get("isolation"),
        "venv_python": str(_venv_python(venv)),
    }
    qa = build_dir / "qa"
    qa.mkdir(parents=True, exist_ok=True)
    (qa / "procedure-replay.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report
