---
name: nova-companion
description: Extract sov.manual.factpack@1 via Python AST and produce drift-verified Nova tech-lead technical companions.
---

# Nova Tech-Lead Companion Workflow

1. Run `manual.extract_factpack` over the target repository set to emit deterministic `sov.manual.factpack@1` (git SHAs, FastAPI routes, SQLAlchemy models, `sov-app.toml` manifests, MCP tool tiers, JSON Schema contracts, and file line counts).
2. Draft top-down architecture, trust-boundary, and concrete source-level request-trace chapters citing exact `repo/path.py:line` anchors.
3. Run `manual.verify_drift` until `verdict == "PASS"` and `drifts == []`.
4. Render browsable HTML5 + instant search + Markdown + manifest with `manual.render_book` (`profile="nova"`).
