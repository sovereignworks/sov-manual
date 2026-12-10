# sov-manual — Writer pass (Galaxy)

**Status:** host tools in this slice; sov-agent dispatch is optional.  
**Does not replace** `docs/PRODUCT.md`. That file is the rulebook. This file is how a writer agent uses it.

The template draft is not a Galaxy book. An agentic writer (via [sov-agent](https://github.com/markcromwell/sov-agent) over HTTP, never `import sov_agent`) drafts from **evidence** and **looked-up rules**. The host still derives `completed`.

---

## 1. Split of labour

| Who | Owns |
|---|---|
| Host (`sov-manual`) | Pin, inspect, exercise, transcripts, compose, lint, replay, render, manifest |
| Writer agent | Prose in `source/chapters/`, after looking up rules and evidence |
| Compositor | Page geometry, CSS, red/gray, PDFs — the agent does not look up millimetres |

The agent **must not** mutate the product git checkout. It writes only inside the build directory.

Do not expose `build` as a writer tool. That recurses.

---

## 2. Brief (stays small)

On inspect/plan/build the host writes `source/writer-brief.md` (also `sov_manual/style/galaxy-84/WRITER-BRIEF.md` in the package).

The brief says:

- You are the Galaxy technical writer for one pinned product.
- Call **evidence** tools, not a dump of the tree.
- Call **rulebook** tools; pick sections. Required lookups: voice (`16`) before Welcome; cookbook spread (`13.5`) and rewrite example (`voice`) before each cookbook page.
- Use only the five tags below. `put_chapter` then the host lints.
- Do not invent commands or screens. Do not copy Apple identity.
- Cap: 12 `rules_get` per build. Skip §13.1–13.2 and §24 unless verify failed on layout.

---

## 3. Rulebook tools

Corpus: `docs/PRODUCT.md`, indexed by `##` / `###` headings (`13.5`, `16.6`, …). The installed wheel ships a copy at `sov_manual/style/galaxy-84/PRODUCT.md`; tests assert the two files match.

| Tool | Port / HTTP / MCP |
|---|---|
| `rules_index` | Table of contents: id, title, level |
| `rules_search(query)` | Ranked sections; query is words, not a prompt |
| `rules_get(id)` | Full text of one section |
| `rules_example(kind)` | `voice` \| `cookbook` \| `concept` |
| `writer_brief` | The brief text |

Search is literal term overlap on title + body (stdlib). No embedding model.

---

## 4. Evidence and chapter tools

| Tool | Does |
|---|---|
| `inspect` / `exercise` | Already on the port. Prefer an existing build directory. |
| `get_evidence(build, name)` | `pin`, `product-map`, `claims`, `limitations`, `questions`, `transcripts`, `runs`, `writer-brief` — not the product tree |
| `list_sources(build)` | Allowlisted paths inspect named (README, MANUAL, pyproject, CLI module), byte and file cap |
| `put_chapter(build, id, markdown)` | Writes `source/chapters/{id}.md`. `id` is `[a-z0-9-]+`. `users-guide` is the full reader book |
| `lint(build)` | Heuristic Galaxy lint → `qa/galaxy-lint.json` |
| `verify(build)` | Host re-derives `completed` |

`list_sources` refuses paths outside the pinned repository and skips `.git`, `node_modules`, secrets-shaped names.

---

## 5. Tags (the writer uses these; lint enforces them)

Five tags. No others.

| Tag | Markdown | Meaning |
|---|---|---|
| Action | `**Type**` / `**Press**` / `**Run**` … or a taught `` `{prog} …` `` | Red/bold: something the reader does |
| Optional | A `>` blockquote | Gray; skippable; not a numbered required step |
| Result | `**You should now see:**` plus observed screen/transcript | Must match a captured id when execute was on |
| Recovery | `**If you see` / `**If installation fails:**` / `**Warning:**` | At most one compact recovery per cookbook task |
| Term | Glossary `- **Term** — definition` and first introduction | One preferred word |

Cookbook skeleton (also `rules_example("cookbook")`):

```markdown
### Greet someone

Say hello when that is the job in front of you.

1. **Open** a terminal.
2. **Type** `hello-cli start`.
3. **Press** Return.

**You should now see:**

![hello-cli start](screens/cmd-start.svg)

```
Hello, friend.
```

> Optional: add `--name` only after the command succeeds without it.
```

Missing **You should now see:** on a cookbook page is a **fail** when transcripts exist; a **warning** when execute was off. Invented tag names (`:::wizard`) fail. Unfaithful omission fails the same as a bad word — not a style nit.

---

## 6. Heuristic linters (`galaxy-lint`)

Host-side, no model. Writes `qa/galaxy-lint.json`.

**Fail (blocks `completed`):**

- Banned filler as whole words: `obviously`, `simply`, `easy`, `trivial`, `pile of flags`, `configure as needed`, `IMPORTANT!!!`
- Cookbook title matching `Use {subcommand}` (not a reader job)
- Taught `` `{prog} token` `` that inspect marked stale, in the tutorial/cookbook
- Image href that is not a captured screen
- Extra/unknown fence tags (`:::`)
- `just click`

**Warn (do not block):**

- `\bjust\b` outside `just click`
- Sentence over ~28 words in Welcome or cookbook
- Cookbook with fewer than 3 or more than 7 numbered steps
- Missing result when execute was off
- Welcome that never uses `you`

**Not a linter** (agent + human): warmth, earned analogy, “feels like a magazine.”

---

## 7. sov-agent

Optional. `drafting: template | agent` (default `template`).

When `agent`: host writes the brief into the build, then calls **sov-agent HTTP** (urllib) with `--dir` = build directory if the operator attached file tools, **or** the agent uses this package’s MCP/HTTP tools from elsewhere. Same Port.

If sov-agent is unreachable, refuse `drafting=agent` (`agent_unavailable`). Do not silently fall back to pretending the template is agent prose. Operator may set `drafting=template`.

---

## 8. Giant repos

Inspect still picks one product. `get_evidence` never returns the monorepo. `list_sources` is capped. `rules_get` is capped. If inspect cannot name a primary reader and a core job, stop and ask — the writer does not “go explore.”
