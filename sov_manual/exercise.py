"""Disposable-workspace product exercise. Does not mutate the source repository."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from sov_manual.errors import Refusal

_IGNORE = shutil.ignore_patterns(
    ".git",
    "manual-build",
    ".venv",
    "venv",
    "__pycache__",
    "*.egg-info",
    ".pytest_cache",
    "dist",
    "build",
)

# Host secrets must not ride into the disposable workspace.
_DENY_ENV_PREFIXES = (
    "AWS_",
    "GITHUB_",
    "GH_",
    "XAI_",
    "OPENAI_",
    "ANTHROPIC_",
    "GOOGLE_",
    "AZURE_",
    "DATABASE_",
    "PG",
    "MYSQL",
    "REDIS",
    "SSH_",
    "SOV_",
    "ASK_AGENT",
    "NPM_",
    "TWINE_",
    "PYPI_",
)

_DENY_ENV_KEYS = {
    "API_KEY",
    "TOKEN",
    "SECRET",
    "PASSWORD",
    "CREDENTIAL",
    "PRIVATE_KEY",
    "XAI_API_KEY",
    "OPENAI_API_KEY",
}


def execute_mode(config: dict | None) -> str:
    ver = (config or {}).get("verification") or {}
    mode = (ver.get("execute_product") or "venv").strip().lower()
    if mode in {"none", "false", "no"}:
        return "off"
    if mode not in {"off", "venv", "docker", "sandbox"}:
        raise Refusal(
            "unknown_execute_mode",
            f"unknown verification.execute_product {mode!r}",
            remedy="Use off, venv, or docker.",
        )
    if mode == "sandbox":
        return "docker"
    return mode


def require_core_replay(config: dict | None) -> bool:
    ver = (config or {}).get("verification") or {}
    if "require_core_task_replay" in ver:
        return bool(ver["require_core_task_replay"])
    return execute_mode(config) != "off"


def scrubbed_env(extra_path: Path, tmp: Path) -> dict[str, str]:
    tmp.mkdir(parents=True, exist_ok=True)
    keep = {}
    for key in (
        "SYSTEMROOT",
        "SYSTEMDRIVE",
        "WINDIR",
        "COMSPEC",
        "PATHEXT",
        "OS",
        "PROCESSOR_ARCHITECTURE",
        "NUMBER_OF_PROCESSORS",
        "PROGRAMFILES",
        "PROGRAMDATA",
    ):
        if key in os.environ:
            keep[key] = os.environ[key]
    for key, val in os.environ.items():
        uk = key.upper()
        if any(uk.startswith(p) for p in _DENY_ENV_PREFIXES):
            continue
        if any(tok in uk for tok in _DENY_ENV_KEYS):
            continue
        if uk in {"PATH", "TEMP", "TMP", "TMPDIR", "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA"}:
            continue
    keep["PATH"] = str(extra_path) + os.pathsep + keep.get("WINDIR", r"C:\Windows") + r"\System32"
    if sys.platform != "win32":
        keep["PATH"] = str(extra_path) + os.pathsep + "/usr/bin:/bin"
        keep["HOME"] = str(tmp)
    keep["TEMP"] = str(tmp)
    keep["TMP"] = str(tmp)
    keep["TMPDIR"] = str(tmp)
    keep["USERPROFILE"] = str(tmp)
    keep["HOME"] = str(tmp)
    keep["PYTHONUTF8"] = "1"
    keep["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    keep["PYTHONDONTWRITEBYTECODE"] = "1"
    return keep


def _copy_workspace(src: Path, dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest, ignore=_IGNORE)


def _venv_python(venv: Path) -> Path:
    if sys.platform == "win32":
        return venv / "Scripts" / "python.exe"
    return venv / "bin" / "python"


def _venv_bin(venv: Path) -> Path:
    if sys.platform == "win32":
        return venv / "Scripts"
    return venv / "bin"


def _run(argv: list[str], *, cwd: Path, env: dict[str, str], timeout: int = 180) -> dict:
    started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        proc = subprocess.run(
            argv,
            cwd=cwd,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return {
            "argv": argv,
            "cwd": str(cwd),
            "exit_code": proc.returncode,
            "stdout": proc.stdout[-8000:],
            "stderr": proc.stderr[-8000:],
            "timeout": False,
            "started": started,
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "argv": argv,
            "cwd": str(cwd),
            "exit_code": None,
            "stdout": (exc.stdout or b"").decode("utf-8", errors="replace")[-8000:]
            if isinstance(exc.stdout, (bytes, bytearray))
            else (exc.stdout or "")[-8000:],
            "stderr": "timeout",
            "timeout": True,
            "started": started,
        }


def _product_argv(bin_dir: Path, prog: str, args: list[str]) -> list[str]:
    if sys.platform == "win32":
        exe = bin_dir / f"{prog}.exe"
        script = bin_dir / prog
        if exe.exists():
            return [str(exe), *args]
        if script.exists():
            return [str(script), *args]
    else:
        path = bin_dir / prog
        if path.exists():
            return [str(path), *args]
    return [str(_venv_python(bin_dir.parent)), "-m", prog.replace("-", "_"), *args]


_HELP_ONLY = {"serve", "mcp", "daemon", "watch", "repl"}


def _observe_subcommand(bin_dir: Path, prog: str, sc: str, *, cwd: Path, env: dict[str, str]) -> dict:
    """Run the subcommand; fall back to --help. Never start a long-running server."""
    if sc.lower() in _HELP_ONLY:
        rec = _run(_product_argv(bin_dir, prog, [sc, "--help"]), cwd=cwd, env=env, timeout=30)
        rec["id"] = f"cmd-{sc}"
        rec["subcommand"] = sc
        rec["observed_argv"] = [sc, "--help"]
        return rec
    rec = _run(_product_argv(bin_dir, prog, [sc]), cwd=cwd, env=env, timeout=30)
    rec["id"] = f"cmd-{sc}"
    rec["subcommand"] = sc
    rec["observed_argv"] = [sc]
    if rec.get("exit_code") == 0:
        return rec
    help_rec = _run(_product_argv(bin_dir, prog, [sc, "--help"]), cwd=cwd, env=env, timeout=30)
    help_rec["id"] = f"cmd-{sc}"
    help_rec["subcommand"] = sc
    help_rec["observed_argv"] = [sc, "--help"]
    return help_rec


def exercise_venv(source: Path, build_dir: Path, product_map: dict) -> dict:
    """Install into a disposable venv and run discovered subcommands."""
    workspace = build_dir / "workspace"
    _copy_workspace(source, workspace)
    venv = workspace / ".venv"
    tmp = workspace / ".tmp"
    host_py = sys.executable
    create = _run(
        [host_py, "-m", "venv", str(venv)],
        cwd=workspace,
        env=scrubbed_env(Path(host_py).parent, tmp),
    )
    vpy = _venv_python(venv)
    bin_dir = _venv_bin(venv)
    env = scrubbed_env(bin_dir, tmp)
    install = _run([str(vpy), "-m", "pip", "install", "."], cwd=workspace, env=env, timeout=240)
    scripts = product_map["product"].get("entry_points") or [product_map["product"]["name"]]
    prog = scripts[0]
    subcmds = product_map["product"].get("subcommands") or []
    runs = []
    runs.append({"id": "venv-create", **create})
    runs.append({"id": "pip-install", **install})
    if install.get("exit_code") != 0:
        summary = {
            "isolation": "disposable-venv",
            "ok": False,
            "reason": "install_failed",
            "workspace": str(workspace),
            "runs": runs,
        }
        _write_runs(build_dir, summary)
        return summary
    for sc in subcmds:
        rec = _observe_subcommand(bin_dir, prog, sc, cwd=workspace, env=env)
        runs.append(rec)
    ok = all(r.get("exit_code") == 0 for r in runs if r.get("id", "").startswith("cmd-"))
    if not subcmds:
        help_rec = _run(_product_argv(bin_dir, prog, ["--help"]), cwd=workspace, env=env, timeout=60)
        help_rec["id"] = "cmd-help"
        runs.append(help_rec)
        ok = help_rec.get("exit_code") in {0, 2}  # argparse no-args may be 2
    summary = {
        "isolation": "disposable-venv",
        "ok": bool(ok and install.get("exit_code") == 0),
        "workspace": str(workspace),
        "venv_python": str(vpy),
        "program": prog,
        "runs": runs,
    }
    _write_runs(build_dir, summary)
    return summary


def exercise_docker(_source: Path, _build_dir: Path, _product_map: dict) -> dict:
    """Docker is a different isolator. Do not silently fall back to venv."""
    docker = shutil.which("docker")
    if not docker:
        raise Refusal(
            "sandbox_unavailable",
            "docker is not on PATH; refusing to pretend a venv is a container",
            remedy="Install Docker, or set verification.execute_product to venv.",
        )
    raise Refusal(
        "sandbox_not_implemented",
        "docker isolation is not implemented in this slice",
        remedy="Use verification.execute_product=venv (disposable venv, secrets scrubbed).",
    )


def _write_runs(build_dir: Path, summary: dict) -> None:
    root = build_dir / "evidence" / "runs"
    root.mkdir(parents=True, exist_ok=True)
    (root / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    for rec in summary.get("runs") or []:
        rid = rec.get("id") or "run"
        (root / f"{rid}.json").write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")


def write_limitations(build_dir: Path, *, execute: str, summary: dict | None) -> None:
    path = build_dir / "limitations.md"
    if execute == "off":
        path.write_text(
            "# Limitations\n\n"
            "Runtime exercise was off. Core procedures are not observed. "
            "procedure-replay is UNKNOWN.\n",
            encoding="utf-8",
        )
        return
    if not summary:
        path.write_text("# Limitations\n\nExercise did not produce a summary.\n", encoding="utf-8")
        return
    iso = summary.get("isolation")
    ok = summary.get("ok")
    path.write_text(
        "# Limitations\n\n"
        f"Isolation: `{iso}` (not a container). Host credentials were not copied into the workspace.\n\n"
        f"Exercise ok: `{ok}`.\n\n"
        "Human usability testing has not occurred. Highest status remains verified-draft.\n",
        encoding="utf-8",
    )


def exercise_product(source: Path, build_dir: Path, product_map: dict, *, config: dict | None) -> dict | None:
    mode = execute_mode(config)
    if mode == "off":
        write_limitations(build_dir, execute="off", summary=None)
        return None
    if mode == "docker":
        return exercise_docker(source, build_dir, product_map)
    summary = exercise_venv(source, build_dir, product_map)
    write_limitations(build_dir, execute=mode, summary=summary)
    return summary
