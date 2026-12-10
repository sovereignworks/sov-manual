"""Is the installed wheel the source HEAD? UNKNOWN is a real answer."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

SKEW_ENV = "SOV_MANUAL_SOURCE"

_SOURCE_CANDIDATES = (
    Path.home() / "Projects" / "sov-manual",
    Path(__file__).resolve().parents[1],
)


def _git(args: list[str], cwd: Path) -> str | None:
    try:
        out = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if out.returncode != 0:
        return None
    return (out.stdout or "").strip()


def source_tree() -> Path | None:
    env = os.environ.get(SKEW_ENV)
    if env:
        p = Path(env)
        return p if p.is_dir() else None
    for cand in _SOURCE_CANDIDATES:
        if (cand / "sov_manual").is_dir() and (cand / ".git").exists():
            return cand
    return None


def installed_sha() -> str | None:
    from sov_manual import __version__

    # setuptools_scm: 0.1.0.dev3+gabc1234 or 0.1.0.dev3+gabc1234.d20260829
    ver = __version__
    if "+g" not in ver:
        return None
    rest = ver.split("+g", 1)[1]
    sha = rest.split(".", 1)[0].split("+", 1)[0]
    return sha or None


def version_skew(source: str | Path | None = None) -> dict:
    from sov_manual import __version__

    src = Path(source) if source else source_tree()
    out: dict = {
        "installed": __version__,
        "installed_sha": installed_sha(),
        "source": str(src) if src else None,
        "head": None,
        "dirty": None,
        "status": "unknown",
        "why": "",
        "fix": "",
    }
    if src is None:
        out["why"] = f"no source checkout on this host (set {SKEW_ENV} to point at one)"
        return out
    if out["installed_sha"] is None:
        out["why"] = (
            f"installed version {__version__!r} carries no commit -- "
            "it cannot be compared"
        )
        out["fix"] = f"pip install --force-reinstall {src}"
        return out
    head = _git(["rev-parse", "HEAD"], src)
    if head is None:
        out["why"] = "source tree is not readable by git"
        return out
    out["head"] = head[:12]
    dirty = _git(["status", "--porcelain", "--", "sov_manual"], src)
    out["dirty"] = bool(dirty)
    if head.startswith(out["installed_sha"]) and not out["dirty"]:
        out["status"] = "current"
        out["why"] = "installed build is source HEAD"
        return out
    out["status"] = "stale"
    reasons = []
    if not head.startswith(out["installed_sha"]):
        behind = _git(["rev-list", "--count", f"{out['installed_sha']}..HEAD"], src)
        reasons.append(
            f"installed build is {behind} commit(s) behind HEAD"
            if behind
            else "installed build is not source HEAD"
        )
    if out["dirty"]:
        reasons.append("source tree has uncommitted sov_manual changes")
    out["why"] = "; ".join(reasons)
    out["fix"] = f"pip install --force-reinstall {src}"
    return out


def format_skew(info: dict) -> str:
    status = (info.get("status") or "unknown").upper()
    lines = [
        f"installed  {info.get('installed')}",
        f"source     {info.get('source') or '(none)'}",
        f"{status:<10} {info.get('why') or ''}".rstrip(),
    ]
    if info.get("fix"):
        lines.append(f"fix        {info['fix']}")
    return "\n".join(lines)
