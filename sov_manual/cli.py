"""CLI. Every cmd_* returns an exit code and never calls sys.exit."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sov_manual.errors import Refusal
from sov_manual.local import LocalManualPort
from sov_manual.skew import format_skew

EXIT_OK = 0
EXIT_INPUT = 10
EXIT_INSPECT = 20
EXIT_RUNTIME = 30
EXIT_CONTENT = 40
EXIT_RENDER = 50
EXIT_PACKAGE = 60

_CODE_TO_EXIT = {
    "not_a_repository": EXIT_INSPECT,
    "unknown_ref": EXIT_INPUT,
    "dirty_worktree": EXIT_INSPECT,
    "unknown_format": EXIT_INPUT,
    "missing_build": EXIT_INPUT,
    "missing_manifest": EXIT_PACKAGE,
    "config_must_be_json": EXIT_INPUT,
    "sandbox_unavailable": EXIT_RUNTIME,
    "sandbox_not_implemented": EXIT_RUNTIME,
    "unknown_execute_mode": EXIT_INPUT,
    "unknown_section": EXIT_INPUT,
    "empty_search": EXIT_INPUT,
    "empty_section": EXIT_INPUT,
    "unknown_evidence": EXIT_INPUT,
    "bad_chapter_id": EXIT_INPUT,
    "empty_chapter": EXIT_INPUT,
    "missing_pin": EXIT_INPUT,
    "missing_rulebook": EXIT_INSPECT,
    "unknown_example": EXIT_INPUT,
    "missing_brief": EXIT_INSPECT,
}


def _merge_execute(cfg: dict | None, execute: str | None) -> dict | None:
    if not execute:
        return cfg
    out = dict(cfg or {})
    ver = dict(out.get("verification") or {})
    ver["execute_product"] = execute
    out["verification"] = ver
    return out


def _load_config(path: str | None) -> dict | None:
    if not path:
        return None
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    try:
        return json.loads(text.lstrip("\ufeff"))
    except json.JSONDecodeError as exc:
        raise Refusal(
            "config_must_be_json",
            "config file must be JSON in this slice",
            detail=str(exc),
            remedy="Pass a .json file with the same keys as the YAML example in docs/PRODUCT.md.",
        ) from exc


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="sov-manual", description="Galaxy-style user's guides")
    sub = p.add_subparsers(dest="command", required=True)

    def repo_args(c):
        c.add_argument("repository")
        c.add_argument("--ref", default=None)
        c.add_argument("--config", default=None)
        c.add_argument("--output", default=None)
        c.add_argument("--json", action="store_true")
        c.add_argument(
            "--execute",
            choices=("off", "venv", "docker"),
            default=None,
            help="Override verification.execute_product (default venv on build)",
        )
        return c

    repo_args(sub.add_parser("inspect", help="Pin and statically inspect a repository"))
    repo_args(sub.add_parser("plan", help="Inspect, then storyboard spreads"))
    repo_args(sub.add_parser("exercise", help="Install and run the product in a disposable workspace"))
    repo_args(sub.add_parser("build", help="Inspect, exercise, draft Markdown, render PDFs, replay, write manifest"))

    v = sub.add_parser("verify", help="Re-check a build directory's manifest hashes")
    v.add_argument("build_directory")
    v.add_argument("--json", action="store_true")

    r = sub.add_parser("render", help="Re-render one format from an existing build")
    r.add_argument("build_directory")
    r.add_argument("--format", dest="fmt", default="markdown")
    r.add_argument("--json", action="store_true")

    h = sub.add_parser("health", help="Liveness")
    h.add_argument("--deep", action="store_true")
    h.add_argument("--json", action="store_true")

    sub.add_parser("skew", help="Is the installed wheel source HEAD?")

    s = sub.add_parser("serve", help="HTTP API (needs the server extra)")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=18776)

    sub.add_parser("mcp", help="MCP stdio server (needs the mcp extra)")

    ru = sub.add_parser("rules", help="Look up a Galaxy rulebook section")
    ru.add_argument("action", choices=("index", "search", "get", "example", "brief"))
    ru.add_argument("query", nargs="?", default=None)
    ru.add_argument("--limit", type=int, default=8)
    ru.add_argument("--json", action="store_true")

    ev = sub.add_parser("evidence", help="Fetch one evidence artifact from a build")
    ev.add_argument("build_directory")
    ev.add_argument("name")
    ev.add_argument("--json", action="store_true")

    so = sub.add_parser("sources", help="List allowlisted source files for a pinned build")
    so.add_argument("build_directory")
    so.add_argument("--json", action="store_true")

    ch = sub.add_parser("chapter", help="Write a chapter into a build directory")
    ch.add_argument("build_directory")
    ch.add_argument("chapter_id")
    ch.add_argument("--file", dest="markdown_file", default=None)
    ch.add_argument("--json", action="store_true")

    li = sub.add_parser("lint", help="Heuristic Galaxy lint of a build users guide")
    li.add_argument("build_directory")
    li.add_argument("--json", action="store_true")

    nx = sub.add_parser("nova-extract", help="Extract sov.manual.factpack@1 via Python AST")
    nx.add_argument("repositories", nargs="+")
    nx.add_argument("--output", default=None)
    nx.add_argument("--json", action="store_true")

    dv = sub.add_parser("drift-verify", help="Verify Markdown citations against a factpack")
    dv.add_argument("markdown_file")
    dv.add_argument("--factpack", required=True)
    dv.add_argument("--json", action="store_true")

    rb = sub.add_parser("render-book", help="Render a Galaxy-84 or Nova HTML5+Markdown book bundle")
    rb.add_argument("markdown_file")
    rb.add_argument("--profile", choices=("galaxy-84", "nova"), default="nova")
    rb.add_argument("--title", required=True)
    rb.add_argument("--subtitle", default="")
    rb.add_argument("--slug", default="manual")
    rb.add_argument("--output-dir", required=True)
    rb.add_argument("--assets-dir", default=None)
    rb.add_argument("--factpack", default=None)
    rb.add_argument("--json", action="store_true")
    return p


def _dump(args, payload: dict, exit_code: int) -> int:
    if getattr(args, "json", False):
        sys.stdout.write(json.dumps(payload, indent=2) + "\n")
    else:
        completed = payload.get("manifest", {}).get("completed")
        if "build_directory" in payload:
            sys.stdout.write(f"build_directory  {payload['build_directory']}\n")
        if payload.get("product"):
            sys.stdout.write(f"product          {payload['product'].get('name')}\n")
        if completed is not None:
            sys.stdout.write(f"completed        {completed}\n")
        if "ok" in payload:
            sys.stdout.write(f"ok               {payload['ok']}\n")
        if payload.get("path"):
            sys.stdout.write(f"path             {payload['path']}\n")
        if payload.get("exercise") is not None:
            ex = payload["exercise"]
            if isinstance(ex, dict) and "ok" in ex:
                sys.stdout.write(f"exercise         {ex.get('ok')} ({ex.get('isolation') or ex.get('mode') or ''})\n")
        if payload.get("conflicts"):
            sys.stdout.write(f"conflicts        {len(payload['conflicts'])}\n")
    return exit_code


def cmd_health(args, port=None) -> int:
    port = port or LocalManualPort()
    body = port.health(deep=getattr(args, "deep", False))
    return _dump(args, body, EXIT_OK)


def cmd_skew(args, port=None) -> int:
    port = port or LocalManualPort()
    info = port.skew()
    sys.stdout.write(format_skew(info) + "\n")
    # unknown is not failure
    return 1 if info.get("status") == "stale" else 0


def cmd_inspect(args, port=None) -> int:
    port = port or LocalManualPort()
    cfg = _merge_execute(_load_config(getattr(args, "config", None)), getattr(args, "execute", None))
    body = port.inspect(args.repository, ref=args.ref, config=cfg, output=args.output)
    return _dump(args, body, EXIT_OK)


def cmd_plan(args, port=None) -> int:
    port = port or LocalManualPort()
    cfg = _merge_execute(_load_config(getattr(args, "config", None)), getattr(args, "execute", None))
    body = port.plan(args.repository, ref=args.ref, config=cfg, output=args.output)
    return _dump(args, body, EXIT_OK)


def cmd_exercise(args, port=None) -> int:
    port = port or LocalManualPort()
    cfg = _merge_execute(_load_config(getattr(args, "config", None)), getattr(args, "execute", None))
    body = port.exercise(args.repository, ref=args.ref, config=cfg, output=args.output)
    ok = True
    ex = body.get("exercise") or {}
    if isinstance(ex, dict) and ex.get("ok") is False:
        ok = False
    return _dump(args, body, EXIT_OK if ok else EXIT_RUNTIME)


def cmd_build(args, port=None) -> int:
    port = port or LocalManualPort()
    cfg = _merge_execute(_load_config(getattr(args, "config", None)), getattr(args, "execute", None))
    body = port.build(args.repository, ref=args.ref, config=cfg, output=args.output)
    code = EXIT_OK if body.get("manifest", {}).get("completed") else EXIT_PACKAGE
    return _dump(args, body, code)


def cmd_verify(args, port=None) -> int:
    port = port or LocalManualPort()
    body = port.verify(args.build_directory)
    code = EXIT_OK if body.get("ok") else EXIT_PACKAGE
    return _dump(args, body, code)


def cmd_render(args, port=None) -> int:
    port = port or LocalManualPort()
    body = port.render(args.build_directory, fmt=args.fmt)
    return _dump(args, body, EXIT_OK)


def cmd_rules(args, port=None) -> int:
    port = port or LocalManualPort()
    action = args.action
    if action == "index":
        body = port.rules_index()
    elif action == "search":
        body = port.rules_search(args.query or "", limit=getattr(args, "limit", 8))
    elif action == "get":
        body = port.rules_get(args.query or "")
    elif action == "example":
        body = port.rules_example(args.query or "")
    else:
        body = port.writer_brief()
    args.json = True
    return _dump(args, body, EXIT_OK)


def cmd_evidence(args, port=None) -> int:
    port = port or LocalManualPort()
    body = port.get_evidence(args.build_directory, args.name)
    args.json = True
    return _dump(args, body, EXIT_OK)


def cmd_sources(args, port=None) -> int:
    port = port or LocalManualPort()
    body = port.list_sources(args.build_directory)
    args.json = True
    return _dump(args, body, EXIT_OK)


def cmd_chapter(args, port=None) -> int:
    port = port or LocalManualPort()
    if args.markdown_file:
        markdown = Path(args.markdown_file).read_text(encoding="utf-8")
    else:
        markdown = sys.stdin.read()
    body = port.put_chapter(args.build_directory, args.chapter_id, markdown)
    args.json = True
    return _dump(args, body, EXIT_OK)


def cmd_lint(args, port=None) -> int:
    port = port or LocalManualPort()
    body = port.lint(args.build_directory)
    args.json = True
    code = EXIT_OK if body.get("ok") else EXIT_CONTENT
    return _dump(args, body, code)


def cmd_serve(args, port=None) -> int:
    from sov_manual.server import serve

    serve(host=args.host, port=args.port)
    return EXIT_OK


def cmd_mcp(args, port=None) -> int:
    from sov_manual.mcp_server import run_stdio

    run_stdio()
    return EXIT_OK


def cmd_nova_extract(args, port=None) -> int:
    from sov_manual.nova_extract import extract_factpack

    fp = extract_factpack([Path(r) for r in args.repositories])
    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(fp, indent=2) + "\n", encoding="utf-8")
    payload = {"ok": True, "schema": fp["schema"], "summary": fp["summary"], "factpack_sha256": fp["factpack_sha256"]}
    if args.output:
        payload["output"] = str(Path(args.output).resolve())
    return _dump(args, payload if args.output else fp, EXIT_OK)


def cmd_drift_verify(args, port=None) -> int:
    from sov_manual.drift_verify import verify_markdown_against_factpack

    md = Path(args.markdown_file).read_text(encoding="utf-8")
    fp = json.loads(Path(args.factpack).read_text(encoding="utf-8"))
    res = verify_markdown_against_factpack(md, fp)
    return _dump(args, res, EXIT_OK if res["ok"] else EXIT_CONTENT)


def cmd_render_book(args, port=None) -> int:
    from sov_manual.book_render import write_book_bundle
    from sov_manual.drift_verify import verify_markdown_against_factpack

    md = Path(args.markdown_file).read_text(encoding="utf-8")
    verif: dict | None = None
    badges: list[tuple[str, bool]] = [(f"Profile: {args.profile}", False)]
    if args.factpack:
        fp = json.loads(Path(args.factpack).read_text(encoding="utf-8"))
        verif = verify_markdown_against_factpack(md, fp)
        badges.append((f"Drift Verify: {verif['verdict']} ({verif['checked']['total']} citations)", verif["ok"]))
        if not verif["ok"]:
            return _dump(args, {"ok": False, "verification": verif}, EXIT_CONTENT)
    res = write_book_bundle(
        md,
        output_dir=Path(args.output_dir),
        slug=args.slug,
        title=args.title,
        profile=args.profile,
        subtitle=args.subtitle,
        badges=badges,
        assets_dir=Path(args.assets_dir) if args.assets_dir else None,
        verification=verif,
    )
    return _dump(args, res, EXIT_OK)


_CMDS = {
    "health": cmd_health,
    "skew": cmd_skew,
    "inspect": cmd_inspect,
    "plan": cmd_plan,
    "exercise": cmd_exercise,
    "build": cmd_build,
    "verify": cmd_verify,
    "render": cmd_render,
    "rules": cmd_rules,
    "evidence": cmd_evidence,
    "sources": cmd_sources,
    "chapter": cmd_chapter,
    "lint": cmd_lint,
    "nova-extract": cmd_nova_extract,
    "drift-verify": cmd_drift_verify,
    "render-book": cmd_render_book,
    "serve": cmd_serve,
    "mcp": cmd_mcp,
}


def main(argv: list[str] | None = None) -> int:
    if list(sys.argv[1:] if argv is None else argv) == ["mcp-list-tools"]:
        from sov_manual.mcp_server import bind_tools

        class Registry:
            def __init__(self):
                self.names = []

            def tool(self, **kwargs):
                def register(fn):
                    self.names.append(kwargs.get("name", fn.__name__))
                    return fn
                return register

        registry = Registry()
        bind_tools(registry, None)
        print(json.dumps(sorted(registry.names)))
        return 0
    parser = _build_parser()
    args = parser.parse_args(argv)
    fn = _CMDS[args.command]
    try:
        return fn(args)
    except Refusal as exc:
        sys.stderr.write(f"sov-manual: {exc.code}: {exc.message}\n")
        if exc.remedy:
            sys.stderr.write(f"  {exc.remedy}\n")
        return _CODE_TO_EXIT.get(exc.code, EXIT_INPUT)


if __name__ == "__main__":
    raise SystemExit(main())
