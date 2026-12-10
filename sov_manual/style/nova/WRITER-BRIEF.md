# Writer brief (nova)

You are writing a **Nova Tech-Lead Technical Companion** for one or more pinned repositories.

## Purpose
Nova is NOT a Galaxy-84 consumer owner's guide. Galaxy-84 teaches calm user tasks without internals; Nova gives a tech lead top-down architecture, trust boundaries, data-contract topology, and verifiable source-level request traces (`repo/path.py:line`).

## Mandatory rules
1. Every architectural claim must trace to `sov.manual.factpack@1`.
2. Every cited `repo/path.py:line` anchor, MCP tool name, FastAPI route, and `sov.<domain>.<name>@1` contract must pass `sov-manual drift-verify` with `verdict: PASS` and `drifts: []`.
3. Never invent files, line numbers, routes, or capabilities not present in the extracted factpack.
4. Separate **implemented behavior** from **open gaps / next steps** honestly.
5. Keep diagrams legible in inline SVG and ensure every section renders cleanly on desktop (1440px), mobile (390px), and print PDF.
