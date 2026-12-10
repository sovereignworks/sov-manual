"""MCP extra. Stdio only — HTTP lives in server.py."""

from __future__ import annotations

from typing import Any

from sov_manual.errors import Refusal
from sov_manual.local import LocalManualPort
from sov_manual.port import ManualPort


def _require_mcp():
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:
        raise SystemExit(
            "sov-manual: the MCP server needs the 'mcp' extra (mcp>=1.2.0,<2).\n"
            f"    pip install 'sov-manual[mcp]'\n  (missing: {exc.name})"
        ) from exc
    return FastMCP


def bind_tools(mcp: Any, port: ManualPort) -> Any:
    @mcp.tool()
    def health(deep: bool = False) -> dict:
        return port.health(deep=deep)

    @mcp.tool()
    def inspect(repository: str, ref: str | None = None, output: str | None = None) -> dict:
        try:
            return port.inspect(repository, ref=ref, output=output)
        except Refusal as exc:
            return exc.as_dict()

    @mcp.tool()
    def build(repository: str, ref: str | None = None, output: str | None = None) -> dict:
        try:
            return port.build(repository, ref=ref, output=output)
        except Refusal as exc:
            return exc.as_dict()

    @mcp.tool()
    def exercise(repository: str, ref: str | None = None, output: str | None = None) -> dict:
        try:
            return port.exercise(repository, ref=ref, output=output)
        except Refusal as exc:
            return exc.as_dict()

    @mcp.tool()
    def verify(build_directory: str) -> dict:
        try:
            return port.verify(build_directory)
        except Refusal as exc:
            return exc.as_dict()

    @mcp.tool()
    def rules_index() -> dict:
        try:
            return port.rules_index()
        except Refusal as exc:
            return exc.as_dict()

    @mcp.tool()
    def rules_search(query: str, limit: int = 8) -> dict:
        try:
            return port.rules_search(query, limit=limit)
        except Refusal as exc:
            return exc.as_dict()

    @mcp.tool()
    def rules_get(section_id: str) -> dict:
        try:
            return port.rules_get(section_id)
        except Refusal as exc:
            return exc.as_dict()

    @mcp.tool()
    def rules_example(kind: str) -> dict:
        try:
            return port.rules_example(kind)
        except Refusal as exc:
            return exc.as_dict()

    @mcp.tool()
    def writer_brief() -> dict:
        try:
            return port.writer_brief()
        except Refusal as exc:
            return exc.as_dict()

    @mcp.tool()
    def get_evidence(build_directory: str, name: str) -> dict:
        try:
            return port.get_evidence(build_directory, name)
        except Refusal as exc:
            return exc.as_dict()

    @mcp.tool()
    def list_sources(build_directory: str) -> dict:
        try:
            return port.list_sources(build_directory)
        except Refusal as exc:
            return exc.as_dict()

    @mcp.tool()
    def put_chapter(build_directory: str, chapter_id: str, markdown: str) -> dict:
        try:
            return port.put_chapter(build_directory, chapter_id, markdown)
        except Refusal as exc:
            return exc.as_dict()

    @mcp.tool()
    def lint(build_directory: str) -> dict:
        try:
            return port.lint(build_directory)
        except Refusal as exc:
            return exc.as_dict()

    return mcp


def run_stdio(port: ManualPort | None = None) -> None:
    FastMCP = _require_mcp()
    mcp = FastMCP("sov-manual")
    bind_tools(mcp, port or LocalManualPort())
    mcp.run()
