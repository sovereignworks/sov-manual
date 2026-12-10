"""import sov_manual must not drag FastAPI or MCP into a worker image."""

from __future__ import annotations

import subprocess
import sys

FRAMEWORKS = ("fastapi", "uvicorn", "starlette", "mcp")


def test_importing_sov_manual_loads_no_framework() -> None:
    code = (
        "import sys; import sov_manual; "
        f"bad=[m for m in {FRAMEWORKS!r} if m in sys.modules]; "
        "print(','.join(bad))"
    )
    out = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, timeout=60
    )
    assert out.returncode == 0, out.stderr[-400:]
    assert out.stdout.strip() == ""


def test_cli_help_loads_no_framework() -> None:
    code = (
        "import sys; from sov_manual.cli import _build_parser; _build_parser().format_help(); "
        f"bad=[m for m in {FRAMEWORKS!r} if m in sys.modules]; "
        "print(','.join(bad))"
    )
    out = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, timeout=60
    )
    assert out.returncode == 0, out.stderr[-400:]
    assert out.stdout.strip() == ""
