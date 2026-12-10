# Repository-to-User-Manual System

## Product specification for a verification-first, Galaxy-style software manual generator

**Working name:** Manualsmith  
**Style profile:** `galaxy-84`  
**Specification version:** 1.0  
**Status:** Implementation-ready  
**Primary output:** A polished, illustrated, print-ready user's guide for a software product discovered in a source repository

---

## 1. Executive summary

Manualsmith takes a source repository at a fixed revision, determines what user-facing program it contains, learns how that program actually works, and produces a complete user's guide in the spirit of Apple's 1984-1991 customer manuals.

The result is not a decorated README and not an API dump. It is an owner-quality book for a smart reader who is new to the product:

- A welcoming introduction and clear routes for different readers
- A guided first-use tutorial that ends in a real success
- A cookbook built from goal-oriented, facing-page tasks
- A concise explanation of the product's mental model
- Care, recovery, troubleshooting, updating, and removal guidance
- A visual glossary, full glossary, and useful index
- Real screenshots, diagrams, and action annotations taken from the exact product version being documented

The publishing language is modeled on the Apple Publications "Galaxy" system: magazine pacing, short measure, generous white space, red as an action color, gray as an optional-detail color, strong illustrations, chapter-opening scenes, and calm Grade 8 prose. It must evoke the teaching system without becoming a facsimile of an Apple publication.

Manualsmith is verification-first. It must not infer a feature merely because a name sounds plausible, copy stale README claims without checking them, or declare success because an agent produced non-empty text. Every actionable claim must be traceable to repository evidence or observed behavior. Completion is established by an artifact manifest and validators.

---

## 2. Problem statement

Most repository documentation is organized around the implementation:

- installation notes accumulated over time;
- lists of flags, functions, or configuration keys;
- examples that assume unstated knowledge;
- screenshots from an unknown version;
- troubleshooting advice separated from the task where trouble occurs;
- developer language presented to end users;
- large gaps between what the code does and what the documentation claims.

A good user's guide is organized around a person learning and using a product. It establishes confidence, teaches a small vocabulary, demonstrates a complete outcome, and then becomes a dependable reference beside the product.

Manualsmith must bridge those two organizations without inventing anything.

---

## 3. Goals

### 3.1 Primary goals

The system shall:

1. Accept an arbitrary local repository or repository URL and pin the work to an exact revision.
2. Identify the product, its supported user interfaces, its intended readers, and its main jobs.
3. Build and run the product safely when practical.
4. distinguish verified behavior, source-supported behavior, documented-but-unverified behavior, and unresolved uncertainty.
5. Select and order content by user goals rather than repository structure.
6. Produce a coherent manual whose tutorial, cookbook, explanation, reference, glossary, and index agree with each other.
7. Render a high-quality screen PDF and print PDF, plus editable source and reusable assets.
8. Verify instructions, links, terminology, pagination, illustrations, accessibility, and output integrity.
9. Support a real novice-usability-test loop without pretending an automated review is a human test.
10. Leave an auditable evidence package so a maintainer can update the manual with the product.

### 3.2 Definition of a good result

A successful manual lets a new target user:

- understand what the product is for within two minutes;
- install or open it without outside instructions;
- complete one meaningful end-to-end task;
- recognize the important parts of its interface;
- locate a common task from the contents or index;
- recover from the most likely mistakes;
- distinguish required actions from optional refinements;
- know where their work, data, configuration, and credentials live;
- stop, update, reset, or remove the product safely.

The book should feel edited, paced, and drawn for the product. It should not feel generated.

---

## 4. Non-goals

Manualsmith is not:

- a general-purpose code documentation generator;
- a replacement for API documentation, architecture records, contributor guides, or source comments;
- a historical Apple facsimile;
- a reason to copy Apple text, illustrations, photographs, marks, logos, or proprietary page furniture;
- an automated claim that a product is safe, secure, accessible, or production-ready;
- a mechanism for repairing the product unless a separate authorization explicitly requests code changes;
- a system that executes arbitrary repository code directly on the host;
- a requirement to document every internal feature in the main user's guide;
- a requirement to fill a predetermined page count.

Dense engineering material belongs in a separate technical reference. In Apple Publications terms, the customer book stays Galaxy; the optional technical companion may use a denser Nova-like system. They must not be visually or editorially mixed within one book.

---

## 5. Reference interpretation

The attached *Macintosh Plus Owner's Guide* was reviewed as a structural and visual reference. It demonstrates several durable patterns that this specification adopts:

- an explicit welcome;
- routes for beginner, experienced, and advanced readers;
- a short account of what each chapter or companion book is for;
- chapter openings with an overview of what the reader will accomplish;
- large technical illustrations placed near the relevant explanation;
- margin labels and margin notes rather than uninterrupted walls of prose;
- restrained red rules, headings, bullets, and action marks;
- quiet, specific Important and Warning treatments;
- conceptual chapters in addition to procedural ones;
- care, service, appendices, glossary, and an index with cross-references.

The broader `galaxy-84` profile also adopts the strongest characteristics of the 1984 and 1986 beginner manuals described in the project brief:

- tutorial, cookbook, and reference as distinct reading modes;
- one ordinary task per two-page spread;
- action arrows that show rather than merely describe;
- chapter-opening product scenes in lived-in settings;
- short lines, generous leading, and generous empty space;
- visual explanation as part of authorship, not decoration.

The system must copy the method, not the artifact. It shall not reproduce page scans, historical photography, period copy, Apple logos, the rainbow mark, fake spiral holes, or a page-by-page historical layout.

---

## 6. Users and use cases

### 6.1 Manual reader roles

Every build shall define at least one primary reader and may define secondary routes:

| Reader | Need | Manual route |
| --- | --- | --- |
| First-time user | Confidence and first success | Welcome, setup, guided tour |
| Returning or experienced user | Fast task lookup | Cookbook and index |
| Administrator or operator | Install, configure, back up, update, recover | Care and operations |
| Advanced user | Complete controls and edge cases | Reference and appendices |
| Developer using an SDK | First working integration and common recipes | Developer-user edition, with separate API reference |

The primary reader must be described in one concrete sentence, such as: "A designer comfortable with desktop applications who has never used Product X." "Anyone" is not an acceptable audience description.

### 6.2 Manual builder roles

- **Maintainer:** supplies the repository and approves unresolved product facts.
- **Documentation operator:** configures and runs Manualsmith.
- **Editor:** reviews structure, language, and visual choices.
- **Tester:** verifies procedures against a clean installation.
- **Novice test participant:** attempts selected tasks without coaching.

One person may perform several roles, but an automated agent may not be recorded as a novice human participant.

---

## 7. Product-type adaptation

Manualsmith shall classify each user-facing surface and select the appropriate teaching verbs and visual evidence.

| Product type | Primary actions | Preferred illustrations | Required first success |
| --- | --- | --- | --- |
| Desktop GUI | choose, click, drag, type, open | real UI screenshots, pointer/action arrows | create or open a meaningful artifact |
| Web application | open, choose, enter, upload, share | browser screenshots cropped to product context | complete the product's principal web task |
| CLI or TUI | type, run, press, choose | faithful terminal captures, prompt diagrams | run a useful command and inspect its output |
| Self-hosted service | install, configure, start, connect, check | terminal captures, small topology diagrams, web UI | reach a healthy service and perform one real operation |
| Library or SDK | install, import, call, inspect | short code listings and result panels | run a minimal useful program |
| Plugin or extension | install, enable, invoke, disable | host-application screenshots and flow diagrams | invoke the extension successfully in its host |
| Hybrid product | surface-specific verbs | a controlled mix, kept consistent within each chapter | an end-to-end task across the necessary surfaces |

If a repository contains only internal libraries with no identifiable user, the default build shall stop after inspection and request a target user and use case. In explicit developer-user mode, Manualsmith may produce a Galaxy-style getting-started and recipes book, but exhaustive symbols and signatures remain in a separate reference artifact.

---

## 8. Input contract

### 8.1 Required input

Only one input is strictly required:

- a local repository path or repository URL.

For a dirty local worktree, the build must record whether it documents:

- `HEAD` only;
- `HEAD` plus current tracked changes;
- an explicit snapshot prepared by the user.

It shall never silently ignore or incorporate uncommitted changes.

### 8.2 Optional input

- product name and one-sentence promise;
- exact revision, release, tag, or commit;
- primary reader and assumed knowledge;
- supported operating systems and the primary edition platform;
- priority user jobs;
- excluded, experimental, or unsafe features;
- installation and launch commands;
- sample project, fixtures, or demo account;
- permitted network services;
- brand assets and font licenses;
- desired manual size: `compact`, `standard`, or `complete`;
- requested formats;
- approval mode;
- human usability-test requirement;
- output language and locale.

### 8.3 Default behavior

When optional input is absent, Manualsmith shall infer provisional values, attach confidence and evidence, and continue unless uncertainty would make the core tutorial unsafe or false.

It shall gather unresolved questions into one batch after inspection. It should not interrupt the build for cosmetic preferences that have defined defaults.

### 8.4 Example configuration

```yaml
schema_version: 1

source:
  repository: /path/to/repository
  ref: HEAD
  dirty_worktree: fail

product:
  name: null
  primary_surface: auto
  primary_platform: auto
  supported_platforms: auto
  primary_reader: null
  promise: null

content:
  edition: standard
  primary_jobs: auto
  exclude_features: []
  include_advanced_reference: true
  technical_companion: auto

verification:
  execute_product: sandbox
  network: deny
  require_core_task_replay: true
  human_usability_test: pending

style:
  profile: galaxy-84
  accent: "#C92A22"
  display_font: licensed-or-fallback
  body_font: Source Serif 4

output:
  directory: manual-build
  formats: [source, screen-pdf, print-pdf]
  locale: en-US
```

---

## 9. Repository inspection

Inspection must be broad enough to understand the product, but bounded enough to avoid turning the job into a general code audit.

### 9.1 Static discovery

Manualsmith shall inventory, at minimum when present:

- top-level files and directory structure;
- package and application manifests;
- build, install, run, test, and release commands;
- README files and existing documentation;
- command help, parser definitions, menus, routes, forms, and settings;
- example projects, fixtures, screenshots, and sample data;
- automated tests and snapshots that expose user behavior;
- configuration schemas and defaults;
- environment variables and secrets requirements;
- persistence locations and data formats;
- update, migration, backup, reset, and uninstall behavior;
- supported platforms and version constraints;
- license and third-party asset obligations;
- user-visible errors and recovery paths.

Large generated trees, dependency vendors, build output, caches, and binary assets shall be identified before deep reading and excluded unless needed as evidence.

### 9.2 Product map

Inspection shall produce a product map containing:

- product surfaces;
- entry points;
- personas;
- primary objects or documents;
- important states;
- user actions;
- outputs;
- persistent data;
- external dependencies;
- destructive or irreversible actions;
- permissions and credentials;
- likely failure states.

### 9.3 Runtime discovery

When permitted and practical, Manualsmith shall build and run the product in an isolated environment. It shall begin with the least invasive commands, such as version and help output, before exercising state-changing behavior.

Runtime discovery shall:

1. Use a clean, disposable workspace and synthetic data.
2. Record the platform, toolchain, dependency lockfiles, and exact commands.
3. Capture stdout, stderr, exit codes, visible UI state, and created files.
4. Confirm the clean-install path rather than relying only on a maintainer's existing environment.
5. Replay candidate manual tasks from their stated preconditions.
6. Reset the test environment between tasks when state could leak.
7. Prohibit destructive operations against real user data or services.

### 9.4 Evidence precedence

When sources disagree, use this order while accounting for platform and version differences:

1. Behavior reproduced at the pinned revision
2. Automated tests or machine-readable schemas at that revision
3. User-facing implementation at that revision
4. Maintained release documentation for that revision
5. Examples and comments
6. Historical documentation, issues, and unverified prose

Conflicts shall be recorded, not smoothed over. A stale README must not overrule observed behavior.

---

## 10. Evidence and truth model

### 10.1 Claim classes

Every material claim shall have one of four internal states:

- **Observed:** reproduced during the current build.
- **Supported:** directly established by source, schema, or test but not replayed.
- **Documented:** present only in existing prose or examples.
- **Unresolved:** conflicting or insufficient evidence.

The public manual normally omits these labels. They exist in the evidence package and build report.

### 10.2 Evidence record

Each instruction, prerequisite, default, side effect, limitation, and recovery claim shall map to an evidence record:

```json
{
  "claim_id": "CLM-0042",
  "claim": "Choosing Export creates a PNG in the selected folder.",
  "manual_location": "cookbook.export-image.step-5",
  "status": "observed",
  "source": {
    "kind": "runtime-replay",
    "path": "evidence/runs/export-image/run.json",
    "repository_ref": "8d34f2c"
  },
  "platform": "macOS 15",
  "verified_at": "2026-08-30T00:00:00Z"
}
```

Line numbers may supplement a source reference but shall not be the only stable anchor. Prefer a symbol, test name, route, command, schema path, or content hash.

### 10.3 Prohibited claims

The manual shall not claim that a feature is:

- safe;
- secure;
- private;
- lossless;
- reversible;
- compatible;
- fast;
- accessible;
- impossible to misuse;

unless the claim has appropriate evidence and scope. Reassurance should be concrete: "Nothing is uploaded until you choose Send" is acceptable when verified; "You cannot break anything" usually is not.

### 10.4 Core-task rule

Every action in the first-use tutorial and every data-loss, security, backup, restore, update, and uninstall procedure must be observed on each platform edition to which it applies. Supported-but-unobserved evidence is insufficient for release status.

---

## 11. Content selection and planning

### 11.1 Start with jobs, not features

Manualsmith shall convert the product map into user jobs. A job is stated as an outcome:

- "Create your first board"
- "Invite another person"
- "Run a local scan"
- "Export a report"

Feature names alone are not jobs.

### 11.2 Priority model

Tasks shall be prioritized using:

- how early the user needs them;
- expected frequency;
- importance to the product's promise;
- cost of failure;
- difficulty of discovery without help;
- dependency on earlier concepts.

The scoring is an editorial aid, not content printed in the manual.

### 11.3 Coverage

The manual must cover all applicable foundational jobs:

- obtain or install;
- launch or connect;
- orient to the interface;
- complete the first meaningful result;
- create, open, import, or select primary objects;
- save, persist, sync, or understand automatic persistence;
- find and manage prior work;
- export, share, or consume results;
- configure the few settings that materially change use;
- protect credentials and private data;
- back up and restore user-owned data;
- recognize and recover from common failures;
- update and migrate;
- stop, sign out, reset, or uninstall safely.

Inapplicable jobs shall be recorded as not applicable rather than silently omitted.

### 11.4 Size profiles

Page count follows useful content. These are planning ranges, not quotas:

| Edition | Typical use | Typical length |
| --- | --- | --- |
| Compact | one small surface and fewer than ten primary tasks | 32-64 pages |
| Standard | ordinary application or CLI with 10-30 primary tasks | 64-144 pages |
| Complete | multi-surface product with operations and reference | 128-240 pages |

If reference material would make the Galaxy book dense or repetitive, split it into a companion reference instead of compressing the main book.

---

## 12. Required manual architecture

The exact chapter names may fit the product, but the functions below are required when applicable.

### Front matter

1. Cover
2. Edition and version page
3. Contents
4. Welcome
5. About this manual
6. Routes for first-time, experienced, and advanced readers
7. Support and feedback

The edition page must state the documented product version, source revision, manual edition, platforms, publication date, and validation status.

### Part I: Meet the product

- What the product helps you do
- What you need before starting
- Installation or setup
- A visual tour of important parts
- The first successful end-to-end task
- How to stop or leave safely

The first tutorial must use realistic sample data, result in a visible outcome, and avoid optional customization.

### Part II: Cookbook

- One common task per facing-page spread
- Ordered by the reader's goals and dependencies
- Cross-references only after the reader has learned the referenced concept
- Variations kept in a gray optional zone

### Part III: How it works

- The product's mental model
- The lifecycle of the primary object or data
- Where work is stored
- What is local, remote, automatic, shared, or temporary
- Concepts required to predict behavior

This part explains behavior without exposing implementation merely because it exists in the repository.

### Part IV: Care and recovery

- data and configuration locations;
- backup and restore;
- updates and migrations;
- common symptoms and direct recovery;
- safe reset;
- uninstall or removal;
- support bundle or diagnostic collection, if applicable.

### Part V: Reference

- menus, commands, settings, or modes in a predictable order;
- keyboard shortcuts;
- files, formats, environment variables, and exit codes that users actually need;
- concise error-message guidance;
- compatibility and limits;
- platform differences.

### Back matter

- Visual glossary of interface parts, icons, gestures, or terminal conventions
- Alphabetical illustrated glossary
- Index with `see` and `see also` cross-references
- Colophon, acknowledgments, and third-party notices where needed

---

## 13. Page and spread grammar

### 13.1 Physical format

The default print object shall be:

- portrait trim: 200 x 233 mm, approximately 8 x 9.2 inches;
- full-color interior;
- lay-flat spiral or another genuinely lay-flat binding;
- card-stock cover;
- no conventional printed spine for spiral production;
- optional title flap engineered as part of the physical cover, not simulated on content pages.

The primary PDF shall contain normal pages, not printer-imposed spreads. An optional reader-spread proof may be generated for review.

Do not draw fake binding holes, paper damage, scan texture, or false aging. The book should use a historical publishing method, not vintage cosplay.

### 13.2 Page geometry

Default print geometry:

- 3 mm bleed where full-bleed art is used;
- 18 mm minimum binding-side live margin;
- 14 mm outside live margin;
- 15 mm top live margin;
- 17 mm bottom live margin;
- 4 mm baseline rhythm;
- main prose measure of approximately 50-68 characters;
- enough outside margin for second-level heads, notes, and small illustrations.

The exact grid may adjust for language and trim, but line length and margin function must survive.

### 13.3 Facing-page rule

Each ordinary topic owns a facing-page spread. A major topic or task shall not begin halfway down a page merely to save paper.

- Chapter openings begin on a recto.
- Cookbook tasks begin at the top of a verso or recto and finish within their assigned spread.
- A task too large for one spread must be divided into named phases, each with its own outcome.
- Continuation pages are permitted for reference tables and appendices, not ordinary cookbook tasks.
- Blank pages may be used deliberately for chapter rhythm, but filler text may not.

### 13.4 Chapter-opening spread

Default pattern:

- **Verso:** a full-page or full-bleed product-in-context image.
- **Recto:** chapter number, short title, one inviting paragraph, and a mini contents list of 4-8 topics.

The scene must show the product in a plausible working situation. If a generated or licensed lifestyle image is used, the actual interface shall be composited from a verified screenshot. An image model must never invent the documented UI.

### 13.5 Cookbook spread

Each spread shall contain:

1. An outcome title phrased in the reader's language.
2. A one- or two-sentence reason to perform the task.
3. `Before you begin` only when a real prerequisite exists.
4. Numbered steps beginning with concrete verbs.
5. A screenshot or diagram adjacent to the step it teaches.
6. Red action marks for the actual click, drag, typed input, keypress, or physical motion.
7. A visible result statement: what the reader should now see or possess.
8. At most one compact recovery note for the most likely failure.
9. Optional detail in gray, physically separated from the main path.

Ordinary tasks should use 3-7 steps. A long step list is evidence that the task or interface model is too broad for one spread.

### 13.6 Concept spread

A concept spread shall answer one predictive question, such as "Where does your work go?" It should combine:

- one earned analogy;
- one accurate diagram;
- no more terminology than the next tasks require;
- a short `In practice` explanation connecting the model to visible behavior.

### 13.7 Reference spread

Reference topics may be arranged in UI order, workflow order, or alphabetical order, whichever best predicts lookup. Second-level heads may sit in the outside margin. Each entry states:

- what the control or command does;
- when to use it;
- material side effects;
- related entries.

---

## 14. Visual design system

### 14.1 Design principles

- Magazine, not engineering dump
- Demonstration before abstraction
- White space as an active teaching tool
- One visual idea per composition
- Restrained, semantic color
- Clear hierarchy without card-heavy dashboard styling
- Modern production quality without nostalgia effects

### 14.2 Color tokens

| Token | Default | Use |
| --- | --- | --- |
| `ink` | `#171717` | body text, labels, diagrams |
| `paper` | `#FCFBF7` | screen-edition paper simulation; uncoated white in print |
| `action-red` | `#C92A22` | chapter rules, selected heads, action arrows, step marks |
| `optional-gray` | `#666666` | skippable detail, captions, secondary explanation |
| `hairline-gray` | `#C9C6BF` | diagram rules and quiet separators |

Red must mean action or structural emphasis. It shall not become a general decoration color. Color shall never be the only carrier of meaning: arrows, numbering, symbols, and labels must remain understandable in grayscale.

The screen edition must meet accessible contrast targets. `optional-gray` may be lightened in print only after a physical proof confirms legibility.

### 14.3 Typography

Preferred hierarchy:

| Role | Preferred | Fallback | Typical treatment |
| --- | --- | --- | --- |
| Product name and display | properly licensed ITC Garamond Condensed or equivalent | Cormorant Garamond Semibold, optically adjusted | restrained, tight, sentence case |
| Body and explanatory prose | Source Serif 4 | Charter or Noto Serif | 10-10.5 pt on 14-15 pt |
| Small labels and UI annotation | Source Sans 3 | Inter or Helvetica-compatible sans | 7.5-9 pt |
| Code and terminal literals | IBM Plex Mono | Source Code Pro | only where literal spacing matters |

Apple Garamond shall be used only if the operator can establish a valid license. The default build must ship with lawful, embeddable fonts. A fallback should suggest the period's narrow Garamond character without horizontally distorting body text.

No Courier-style typewriter aesthetic is permitted. Monospace type is a functional exception for commands, code, paths, and literal output, not a decorative voice.

### 14.4 Type behavior

- Sentence case for titles and heads
- Short headings, normally under seven words
- Generous leading
- No fully justified narrow columns unless hyphenation and spacing have been professionally tuned
- No all-caps warning paragraphs
- No widows or orphans in final output
- No heading stranded from its first paragraph or illustration
- Interface labels reproduced exactly, including capitalization

### 14.5 Rules and furniture

- A thin red horizontal rule may anchor chapter and major topic heads.
- Running heads stay quiet and carry chapter or section context.
- Page numbers remain easy to find but never compete with content.
- Margin labels identify subtopics without adding another dense heading level.
- Boxes are exceptional. Most notes should use white space, a small symbol, and a short label.

### 14.6 Note hierarchy

| Label | Meaning | Treatment |
| --- | --- | --- |
| Tip | optional shortcut | gray, no border |
| Note | useful context | gray, no border |
| Important | prevents loss of work or a broken procedure | small red symbol and black text |
| Warning | credible risk of data loss, security exposure, or irreversible change | red symbol, explicit consequence and recovery if available |

Warnings must be rare and specific. The system shall reject repetitive or generic warning language.

---

## 15. Illustration and screenshot system

### 15.1 Illustration roles

Every illustration must do at least one job:

- orient the reader;
- identify a part;
- show an action;
- show a state change;
- explain an invisible relationship;
- confirm a result;
- establish context at a chapter opening.

Decorative imagery is limited to chapter openings and the cover.

### 15.2 Evidence order for visuals

Prefer:

1. Real screenshots captured from the pinned build
2. Simplified vector redraws derived from verified UI state
3. Accurate diagrams generated from the product model
4. Licensed product photography or contextual photography
5. Generated contextual imagery with no invented product UI

Never use an AI-generated interface as evidence of how a control looks or where it appears.

### 15.3 Screenshot rules

- Capture from a clean profile using synthetic, realistic data.
- Use one platform, theme, scale, locale, and window size within an edition.
- Remove unrelated desktop clutter and notifications.
- Redact secrets before the screenshot is committed.
- Preserve enough surrounding context for orientation.
- Crop aggressively only after the reader has learned the larger interface.
- Capture at a resolution sufficient for 300 ppi at print size.
- Do not enlarge raster captures beyond their effective resolution.
- Store the raw capture separately from the annotated derivative.
- Record product revision, platform, viewport, state fixture, and capture script.

### 15.4 Action annotations

Red annotations are verbs:

- arrow to click target;
- curved arrow for drag direction;
- bracket for a selected region;
- keycap plus arrow for a keypress;
- numbered red dot where a sequence has several visible targets.

Annotations should terminate precisely at the target, avoid covering labels, and remain legible in grayscale. An arrow is not a substitute for a step that names the control.

### 15.5 Diagrams

Use simplified line art for:

- interface orientation;
- data flow;
- local versus remote state;
- plugin or service relationships;
- import/export transformations;
- backup and restore paths.

A diagram shall omit implementation details that do not help the reader predict or perform a task. Labels use the manual's canonical terminology.

### 15.6 Asset rights

Every non-original asset shall have a license record. The build shall fail before release if an image, font, icon, or illustration lacks known reuse and embedding rights.

---

## 16. Editorial voice

### 16.1 Voice qualities

The manual is:

- calm;
- direct;
- warm without being chatty;
- confident without making unsupported promises;
- written to the reader as `you`;
- respectful of a smart beginner;
- concrete about results and consequences.

Target a US Grade 7-9 reading level for ordinary prose. Necessary technical terms do not count against the reader when they are introduced clearly.

### 16.2 Sentence rules

- Prefer active voice.
- Put the action before the explanation in procedures.
- Keep one main idea per sentence.
- Keep one purpose per paragraph.
- Start numbered steps with an imperative verb.
- Name the visible control before describing its location.
- State what happens after an action when the result may not be obvious.
- Use contractions naturally.

### 16.3 Term discipline

Manualsmith shall create a terminology registry before drafting. Each concept has:

- one preferred term;
- exact UI label, if different;
- first-introduction location;
- short definition;
- prohibited synonyms that could confuse the reader;
- glossary and index forms.

Introduce a term once, define it in plain language, then use it consistently. Do not alternate among `workspace`, `project`, and `board` unless the product genuinely distinguishes them.

### 16.4 Analogies

An analogy is allowed only when it predicts behavior. It must:

- map the important parts of the concept;
- stop before the metaphor becomes inaccurate;
- be followed by the product's real term;
- never replace a factual explanation.

One strong analogy is better than recurring whimsy.

### 16.5 Prohibited language

Avoid:

- `obviously`, `simply`, `just`, `easy`, and `trivial`;
- blame such as `you entered an invalid value` when the interface can be named instead;
- vague directions such as `configure as needed`;
- unexplained acronyms;
- scare quotes around ordinary terms;
- repeated exclamation marks;
- `IMPORTANT!!!`;
- claims that the reader cannot make a mistake;
- developer implementation vocabulary when the interface has a user term;
- generic introductory filler about the modern importance of software.

### 16.6 Example rewrite pattern

Poor:

> Simply configure the backend URL as needed and hit Submit. IMPORTANT: invalid configuration may cause errors.

Required style:

> Enter the address of the server you want to use. Then choose **Connect**. When the connection succeeds, the server's name appears at the top of the window.

> **If you see "Server not found":** Check the address, including `https://`, and try again.

---

## 17. End-to-end generation workflow

### Stage 0: Pin and protect

1. Resolve the exact repository revision.
2. Detect dirty state.
3. Create an isolated read-only source snapshot and disposable runtime workspace.
4. Load configuration and policy.
5. Record environment and tool versions.

**Gate:** source identity is unambiguous and the host is protected from repository execution.

### Stage 1: Inspect

1. Inventory the repository.
2. Identify candidate products and surfaces.
3. Extract build, run, test, and help paths.
4. Discover existing user claims and assets.
5. Identify secrets, network, destructive behavior, and platform requirements.
6. Produce the first product map and uncertainty list.

**Gate:** one product target and one primary reader are selected. If not, ask one batched clarification question.

### Stage 2: Exercise

1. Build in the sandbox.
2. Launch from a clean state.
3. Capture help, visible navigation, defaults, and data locations.
4. Perform candidate core jobs using synthetic fixtures.
5. Test normal exit and recovery from the most likely errors.
6. Record an evidence trace for every observed behavior.

**Gate:** the core task is reproducible or the build stops as `core-unverified`.

### Stage 3: Model

1. Finalize reader personas.
2. Finalize canonical terminology.
3. Build the object, state, action, and data-lifecycle models.
4. Rank user jobs.
5. Map platform differences.
6. Decide what belongs in the user book, technical companion, or neither.

**Gate:** every planned chapter and task maps to a user need and evidence.

### Stage 4: Storyboard

1. Choose the manual size profile.
2. Create the table of contents.
3. Assign page archetypes and facing-page boundaries.
4. Write a purpose and outcome for every spread.
5. Plan screenshots, diagrams, and chapter-opening images.
6. Build the claim-to-page and feature-to-page matrices.

**Gate:** no ordinary task crosses a spread; no illustration lacks a teaching purpose.

### Stage 5: Draft

1. Draft the first-use tutorial.
2. Draft cookbook tasks in dependency order.
3. Draft the mental-model section.
4. Draft care and recovery.
5. Draft the reference, glossary, and index terms.
6. Apply terminology, reading-level, and voice checks.

**Gate:** every actionable sentence has evidence; unresolved facts are absent or explicitly held for review.

### Stage 6: Produce visuals

1. Reset the product to defined fixture states.
2. Capture raw screenshots.
3. Create annotated derivatives.
4. Draw explanatory diagrams.
5. Produce or obtain contextual chapter-opening images.
6. Validate rights, resolution, redaction, consistency, and captions.

**Gate:** visual assets are versioned and their UI content matches the pinned build.

### Stage 7: Compose and render

1. Flow approved source into page templates.
2. Resolve spread breaks, chapter rectos, references, and index pages.
3. Render screen and print PDFs.
4. Generate PDF outline, internal links, accessible tags, alt text, and document metadata.
5. Produce a reader-spread proof for visual review.

**Gate:** the renderer reports no overflow, missing asset, unresolved cross-reference, or font substitution.

### Stage 8: Verify

1. Replay every core procedure from the composed manual.
2. Verify all other commands and UI labels against the pinned build.
3. Check claims against the evidence ledger.
4. Render every page to an image and inspect it.
5. Extract PDF text and verify reading order, links, bookmarks, and searchability.
6. Run terminology, spelling, reading-level, index, and accessibility checks.
7. Print representative proofs, including light gray text and fine red marks.

**Gate:** all automated and editorial release criteria pass.

### Stage 9: Observe users

1. Give first-time target readers the manual and a clean product state.
2. Ask them to perform the first-use tutorial and selected high-priority tasks.
3. Do not coach; record where they stop, misread, backtrack, or succeed by accident.
4. Revise the product-independent explanation, illustration, or step at each failure point.
5. Replay the changed procedure and repeat the test as needed.

**Gate:** usability thresholds pass. If this stage has not occurred, the highest allowed status is `verified-draft`, not `user-tested` or `release`.

### Stage 10: Package

1. Generate the artifact manifest and checksums.
2. Confirm required files exist and are non-empty.
3. Confirm required validators passed for the same file hashes.
4. Freeze the evidence and run logs.
5. Publish the requested outputs.

**Gate:** completion is machine-established from artifacts. Agent narration is not an acceptance signal.

---

## 18. Output contract

### 18.1 Required deliverables

```text
manual-build/
  manual-manifest.json
  build-report.md
  questions.md
  limitations.md

  source/
    manual.yml
    front-matter.md
    chapters/
    glossary.yml
    index.yml
    terminology.yml

  assets/
    screenshots/raw/
    screenshots/annotated/
    diagrams/
    chapter-openers/
    fonts/
    licenses.yml

  evidence/
    product-map.json
    claims.jsonl
    coverage.json
    commands.jsonl
    runs/
    conflicts.md

  output/
    PRODUCT-users-guide-screen.pdf
    PRODUCT-users-guide-print.pdf
    PRODUCT-users-guide-spread-proof.pdf

  qa/
    validators.json
    rendered-pages/
    visual-review.md
    procedure-replay.json
    usability-tests/
```

`questions.md` and `limitations.md` must exist even when they contain a positive statement that no unresolved items remain.

### 18.2 Optional deliverables

- responsive HTML companion;
- EPUB adaptation, with the understanding that it cannot preserve fixed spreads;
- separate quick-start card;
- separate technical reference;
- translation kit;
- packaged print-production files;
- source design file for a supported layout application.

### 18.3 Manifest

`manual-manifest.json` is the authority for completion:

```json
{
  "schema_version": 1,
  "product": {
    "name": "Example",
    "version": "2.4.0",
    "repository_ref": "8d34f2c"
  },
  "manual": {
    "edition": "1.0",
    "status": "verified-draft",
    "platforms": ["Windows 11"],
    "locale": "en-US"
  },
  "artifacts": [
    {
      "path": "output/Example-users-guide-screen.pdf",
      "sha256": "...",
      "media_type": "application/pdf",
      "required": true
    }
  ],
  "validators": [
    {
      "name": "procedure-replay",
      "status": "passed",
      "artifact_sha256": "..."
    }
  ],
  "evidence": {
    "actionable_claims": 187,
    "observed": 154,
    "supported": 33,
    "unresolved": 0
  },
  "completed": true
}
```

The implementation shall derive `completed`; an agent may not write it directly. It is true only when:

- every required artifact exists;
- each required artifact's recorded checksum matches;
- all required validators passed against those checksums;
- no blocking uncertainty remains;
- every core procedure passed replay;
- the declared status is consistent with the testing performed.

---

## 19. Verification and quality gates

### 19.1 Content correctness

- 100% of first-use, data-loss, security, backup, restore, update, and uninstall actions are observed.
- 100% of other actionable claims have observed or supported evidence.
- 0 unresolved claims appear as facts.
- 100% of UI labels, commands, options, paths, defaults, and error strings match the documented version and platform.
- Each procedure states its preconditions and visible result.
- No procedure depends on hidden state from a previous test.

### 19.2 Structural quality

- Every chapter has a mini contents list.
- Every ordinary cookbook task occupies one spread.
- Every chapter opens on a recto.
- No major heading begins mid-page.
- Every primary job has a contents or index route.
- Every coined or necessary technical term is defined at first use and present in the terminology registry.
- The glossary and index contain no orphan entries.
- `see` and `see also` entries resolve.

### 19.3 Editorial quality

- Ordinary prose measures approximately Grade 7-9.
- No prohibited filler or blame language remains.
- Every step begins with a concrete action.
- Optional branches are visually and verbally separated from the main path.
- Warnings state the consequence and appear only where the reader can act on them.
- The same concept uses the same term throughout.
- No paragraph exists only to praise the product.

Reading-level tools are signals, not final judges. An editor may approve a necessary exception and record it.

### 19.4 Visual quality

- Every page is rendered to an image and visually reviewed.
- No text or image is clipped, overlapped, missing, or unintentionally blank.
- No heading, caption, table row, or step is stranded.
- Screenshots are readable at intended print size.
- Raster images meet effective resolution requirements.
- Action arrows point to the intended target and do not cover essential UI.
- Optional gray survives print proofing.
- Color semantics remain clear in grayscale.
- Chapter openings, cookbook spreads, concept spreads, and reference pages are visibly distinct but belong to one system.

### 19.5 PDF and accessibility quality

- Embedded fonts are licensed and correctly embedded.
- PDF title, author, subject, language, edition, and version metadata are present.
- Bookmarks match the contents hierarchy.
- Internal and external links resolve.
- Reading order is correct under text extraction and assistive inspection.
- Images have useful alt text or are marked decorative.
- Headings and lists are tagged.
- Body and secondary text meet contrast requirements in the screen edition.
- The print PDF includes correct trim, bleed, output intent, and image resolution.

### 19.6 Human usability thresholds

For `user-tested` status:

- at least three representative first-time users attempt the first-use tutorial;
- at least two also attempt three selected cookbook tasks;
- at least 85% of task attempts finish without coaching;
- no participant performs a dangerous action because of the manual;
- no repeated blocking failure remains unexplained;
- revisions triggered by testing are replayed on the product.

These thresholds are defaults and may be raised for safety-critical or paid products.

---

## 20. Multi-platform policy

Manualsmith shall avoid pages crowded with conditional instructions.

- A platform difference of one or two local actions may use a concise margin note.
- A platform difference that changes setup, vocabulary, screenshots, or task sequence shall produce a separate platform edition.
- Each edition uses screenshots from one platform and theme.
- Shared source fragments may be reused, but rendered instructions must never mix path syntax or controls from different platforms.
- Every platform edition has its own procedure-replay status.

A combined manual may not claim verification for a platform that was inferred but not exercised.

---

## 21. Failure and uncertainty behavior

### 21.1 Repository cannot be built

Manualsmith shall:

1. preserve build logs;
2. distinguish environment failure from repository failure;
3. try documented, bounded alternatives;
4. never silently switch revisions;
5. stop the release build if the first-use path cannot be observed.

With explicit `draft` mode, it may produce a clearly labeled structural draft from supported evidence. The cover or edition page must say `Draft - core procedures not verified`.

### 21.2 Authentication is required

Use only a maintainer-provided demo account, local stub, or synthetic fixture. Do not create external accounts, accept terms, purchase services, or retrieve credentials from unrelated locations.

If authentication cannot be exercised, omit authenticated procedures or stop according to their importance.

### 21.3 Product identity is ambiguous

If the repository contains several applications or no clear user-facing entry point, return one short list of candidates with evidence and ask the maintainer to select the target. Do not merge unrelated products into one guide.

### 21.4 Evidence conflicts

Record both claims, their sources, and the selected interpretation. If the conflict affects a core task, stop for resolution. If it affects an advanced detail, omit it from the manual and list it in `questions.md`.

### 21.5 Visual capture is impossible

Do not fabricate screenshots. Use verified line diagrams, terminal transcripts, or labeled placeholders in an editorial proof. A release PDF may contain a placeholder only when the missing visual is non-instructional and explicitly approved.

---

## 22. Security and privacy

### 22.1 Repository execution

- Source inspection is read-only.
- Build and run occur in an ephemeral container, virtual machine, or equivalently isolated environment.
- Network access is denied by default and granted per host when necessary.
- Host credentials and broad environment variables are not inherited.
- Destructive commands are denied outside the disposable workspace.
- Package install scripts and build hooks are treated as untrusted code.
- Resource limits prevent runaway CPU, memory, disk, or process creation.

### 22.2 Secrets and personal data

- Scan captured commands, logs, screenshots, configuration, and sample data for credentials and personal information.
- Use synthetic names, addresses, tokens, and records.
- Redact before annotation so secrets do not survive in hidden image layers.
- Never print a real token even if the repository accidentally contains one.
- Record the redaction check in the manifest.

### 22.3 Dangerous instructions

Procedures that delete, overwrite, publish, bill, revoke, rotate, expose, or migrate must:

- state the effect before the action;
- identify the exact target;
- give a backup or recovery path where one exists;
- avoid wildcards and unresolved variables in examples;
- be tested only against disposable data;
- use a Warning only at the step where the reader can still choose.

---

## 23. Update workflow

Manualsmith shall support incremental rebuilds without trusting stale assets.

1. Compare the new repository revision with the previous documented revision.
2. Map changed user-facing symbols, routes, commands, strings, schemas, and screenshots to affected claims and pages.
3. Mark affected procedures and visuals stale.
4. Replay affected procedures plus the complete first-use tutorial.
5. Recapture only visuals whose underlying state changed, while preserving consistent fixtures.
6. Re-render the entire manual and run all structural and PDF checks.
7. Increment the manual edition and update the version page.

Cached evidence may be reused only when its repository inputs, platform, fixture, and verifier versions match.

---

## 24. Suggested command-line interface

```text
manualsmith inspect REPOSITORY [--ref REF] [--config FILE]
manualsmith plan REPOSITORY [--ref REF] [--config FILE]
manualsmith build REPOSITORY [--ref REF] [--config FILE]
manualsmith verify BUILD_DIRECTORY
manualsmith render BUILD_DIRECTORY [--format screen-pdf|print-pdf|spread-proof]
manualsmith update PREVIOUS_BUILD REPOSITORY [--ref REF]
```

### 24.1 Exit behavior

Suggested classes:

| Code | Meaning |
| --- | --- |
| 0 | requested artifacts exist and declared gates passed |
| 10 | invalid or ambiguous input |
| 20 | inspection or classification blocked |
| 30 | build or runtime verification blocked |
| 40 | content or evidence validation failed |
| 50 | render, visual, PDF, or accessibility validation failed |
| 60 | publication or packaging failed |

An exit code of 0 must be computed after manifest validation. Non-empty model output, a success-sounding sentence, or the presence of a PDF alone is not success.

---

## 25. Functional requirements

### Source and execution

- **SRC-001:** The system shall record the exact source revision.
- **SRC-002:** The system shall detect and report dirty worktree state.
- **SRC-003:** The system shall avoid changing the source repository.
- **SRC-004:** The system shall execute product code only in an approved isolated environment.
- **SRC-005:** The system shall preserve command, output, exit-code, platform, and fixture evidence.

### Discovery and modeling

- **DIS-001:** The system shall identify all plausible user-facing entry points.
- **DIS-002:** The system shall select one primary product target per manual.
- **DIS-003:** The system shall classify the product surface or surfaces.
- **DIS-004:** The system shall create a product map and canonical terminology registry.
- **DIS-005:** The system shall distinguish user-facing behavior from internal implementation.

### Evidence

- **EVD-001:** Every actionable manual claim shall reference evidence.
- **EVD-002:** Core procedures shall use observed evidence.
- **EVD-003:** Conflicting evidence shall be retained and surfaced.
- **EVD-004:** Unresolved claims shall not be rendered as facts.
- **EVD-005:** Screenshot provenance shall include revision, platform, state, and capture method.

### Content

- **CNT-001:** The manual shall organize procedures by user outcome.
- **CNT-002:** The manual shall provide distinct tutorial, cookbook, explanation, care, and reference modes when applicable.
- **CNT-003:** Each chapter shall begin with a mini contents list.
- **CNT-004:** Each ordinary cookbook task shall fit one facing-page spread.
- **CNT-005:** Each procedure shall state a visible result.
- **CNT-006:** The manual shall provide routes for different experience levels.
- **CNT-007:** The manual shall include a visual glossary, glossary, and index.
- **CNT-008:** Dense developer material shall be excluded or moved to a companion reference.

### Editorial

- **EDT-001:** Ordinary prose shall target Grade 7-9 readability.
- **EDT-002:** Procedures shall use active, imperative steps.
- **EDT-003:** The manual shall use canonical terms consistently.
- **EDT-004:** Optional material shall be visually subordinate and safely skippable.
- **EDT-005:** Warnings shall be specific, actionable, and rare.

### Visuals

- **VIS-001:** Instructional UI imagery shall derive from the pinned product version.
- **VIS-002:** Red annotations shall identify actions precisely.
- **VIS-003:** Generated imagery shall not invent product UI.
- **VIS-004:** Every asset shall pass resolution, redaction, consistency, and rights checks.
- **VIS-005:** Color shall not be the only carrier of instructional meaning.

### Rendering

- **RND-001:** The system shall render separate screen and print PDFs.
- **RND-002:** The system shall enforce recto chapter openings and spread ownership.
- **RND-003:** The system shall fail on overflow, missing assets, unresolved references, or unapproved font substitution.
- **RND-004:** The screen PDF shall contain bookmarks, links, metadata, tags, and alt text.
- **RND-005:** The print PDF shall meet declared trim, bleed, font, color, and resolution requirements.

### Quality and completion

- **QAL-001:** Every rendered page shall undergo visual inspection.
- **QAL-002:** Core procedures shall be replayed from the final composed instructions.
- **QAL-003:** The manifest shall contain hashes of required artifacts and validator results.
- **QAL-004:** Completion shall be derived from artifact and validator state.
- **QAL-005:** Human-usability status shall require actual representative human participants.

---

## 26. Implementation architecture

The implementation may use one agent or several specialized passes. The logical responsibilities are:

1. **Source inspector:** inventories the repository and collects candidate evidence.
2. **Product examiner:** builds, runs, and records behavior in the sandbox.
3. **Information architect:** defines readers, jobs, terminology, book structure, and spread plan.
4. **Technical writer:** drafts evidence-backed instructional prose.
5. **Visual editor:** captures, draws, annotates, and validates assets.
6. **Book compositor:** renders the fixed-layout editions.
7. **Verifier:** replays procedures and checks claims, structure, accessibility, and artifacts.

These are separable passes, not permission for agents to accept each other's narration. Every pass exchanges structured artifacts. The verifier reads files and observed results, not a writer's assertion that the work is correct.

The writer pass is specified in [WRITER.md](WRITER.md): rulebook search tools on this document, evidence tools, five Galaxy tags, and host heuristic linters. Drafting via sov-agent uses HTTP (urllib), never `import sov_agent`. The host compositor owns trim, CSS, and PDFs.

### 26.1 Recommended state model

```text
new
  -> pinned
  -> inspected
  -> exercised
  -> modeled
  -> storyboarded
  -> drafted
  -> illustrated
  -> rendered
  -> verified-draft
  -> user-tested
  -> release
```

Any change to source revision, core instructions, or instructional screenshots invalidates downstream verification and moves the build back to the earliest affected state.

### 26.2 Determinism

The system shall record:

- source revision;
- configuration hash;
- prompt and template versions;
- renderer version;
- font files and hashes;
- runtime platform;
- fixture version;
- asset hashes;
- validator versions.

Reproducibility means the same inputs yield semantically identical content and equivalent layout. It does not require byte-identical PDFs when metadata timestamps or rendering libraries prevent it.

---

## 27. MVP scope

The first useful implementation should do less, well.

### 27.1 MVP includes

- local repositories;
- one pinned revision;
- clean-worktree enforcement;
- static inspection for common stacks;
- sandboxed build and command execution;
- classification of web, CLI, and desktop applications;
- one primary platform per build;
- evidence ledger;
- first-use tutorial;
- up to 15 cookbook spreads;
- short mental-model and care sections;
- glossary and index;
- real web or terminal captures;
- fixed-layout Markdown-to-HTML-to-PDF composition;
- screen and print PDFs;
- artifact manifest;
- procedure replay and page-render QA.

### 27.2 MVP excludes

- simultaneous multi-product books;
- automatic translation;
- API symbol reference generation;
- unattended external account creation;
- arbitrary desktop GUI automation across every operating system;
- automated lifestyle photography;
- automatic claims of human usability testing;
- professional printer imposition;
- collaborative web editing.

### 27.3 MVP acceptance demonstration

Run the system against three contrasting repositories:

1. a small CLI;
2. a local web application;
3. a desktop or hybrid application.

For each, a clean tester shall be able to follow the first-use chapter to a verified result. The build must fail when a command, screenshot, required artifact, or validator is deliberately made stale.

---

## 28. Later extensions

- reusable product-family design systems;
- controlled multi-platform editions;
- automatic change-impact analysis across releases;
- HTML companion with task-level deep links;
- localized layouts and translated indexes;
- screen-reader-specific QA;
- print vendor profiles;
- a supervised usability-test recorder;
- feedback telemetry linked to task and spread identifiers;
- a separate Nova-style technical reference pipeline;
- pull-request checks that mark affected manual pages stale.

---

## 29. Acceptance test scenarios

### Scenario A: False success narrative

**Given** an agent writes "Manual complete; all checks pass" but creates no PDF,  
**when** packaging runs,  
**then** the job fails because required artifacts and checksums are absent.

### Scenario B: Stale command

**Given** the README says `app serve` but the pinned binary accepts only `app start`,  
**when** evidence is resolved,  
**then** the manual uses `app start`, records the conflict, and never repeats the stale command.

### Scenario C: Invented screenshot

**Given** the product UI cannot be launched,  
**when** visual production begins,  
**then** the system does not generate a plausible fake screen and the release gate remains blocked.

### Scenario D: Oversized task

**Given** a cookbook task requires 14 steps and three interface states,  
**when** storyboarding runs,  
**then** it is divided into meaningful phases or moved to a different form; it is not typeset at unreadable density.

### Scenario E: Unverified destructive action

**Given** source inspection suggests a reset command deletes user data but the effect cannot be exercised safely,  
**when** drafting runs,  
**then** the command is omitted from release output and appears as a blocking question or limitation.

### Scenario F: Platform drift

**Given** Windows and macOS use different installation paths and settings names,  
**when** a combined edition is planned,  
**then** the system creates separate editions rather than interleaving incompatible steps.

### Scenario G: No human test

**Given** every automated check passes but no first-time human has used the book,  
**when** status is calculated,  
**then** the result may be `verified-draft` but not `user-tested` or `release` if release policy requires user testing.

### Scenario H: Layout regression

**Given** a revised screenshot pushes a result statement beyond its cookbook spread,  
**when** rendering and page validation run,  
**then** the build fails until the spread is recomposed.

---

## 30. Final release checklist

### Product truth

- [ ] Exact product revision is printed in the book.
- [ ] The primary reader and platform are explicit.
- [ ] The first-use task was replayed from a clean state.
- [ ] Commands, labels, defaults, paths, and results match the product.
- [ ] Backup, restore, update, reset, and uninstall claims were observed where included.
- [ ] No unresolved claim appears as fact.

### Teaching

- [ ] The reader understands the product's purpose within two minutes.
- [ ] The tutorial reaches a meaningful result.
- [ ] Each cookbook spread teaches one outcome.
- [ ] Terms are introduced once and used consistently.
- [ ] Optional detail can be skipped safely.
- [ ] Common failure recovery appears beside the relevant task.

### Galaxy character

- [ ] The book feels paced like a magazine, not exported like a wiki.
- [ ] White space is generous and intentional.
- [ ] Red serves as action and structural emphasis.
- [ ] Gray serves as optional detail without becoming unreadable.
- [ ] Chapter openings place the product in a credible human context.
- [ ] Illustrations teach.
- [ ] The design evokes the period system without copying Apple identity or artifacts.

### Production

- [ ] Every page has been inspected from the latest render.
- [ ] No overflow, orphan, clipping, missing asset, or unintended blank page remains.
- [ ] Fonts are licensed and embedded.
- [ ] Images meet effective print resolution.
- [ ] Links, bookmarks, tags, alt text, glossary, and index validate.
- [ ] Screen and print editions pass their separate preflights.
- [ ] A physical proof confirms red, gray, line weight, and binding-side clearance.

### Completion

- [ ] Required artifacts exist and hashes match.
- [ ] Validators refer to the same artifact hashes.
- [ ] Build status matches the tests actually performed.
- [ ] Questions and limitations are explicit.
- [ ] `completed` was derived by the packager, not asserted by an agent.

---

## 31. Product principle

The manual's job is not to prove how much the system discovered. Its job is to help a new person do something worthwhile, understand what happened, and feel in control of the product.

When the codebase offers fifty facts and the reader needs five, choose the five. Verify them. Draw them. Put each where the reader needs it. Leave enough air around them to be understood.

