# `SOP.md` Specification (v0.3)

- **Version**: `0.3.11`
- **Status**: Draft / Living Standard
- **Originated by**: Hooosberg ([@hooosberg](https://hooosberg.com))
- **DOI**: `10.5281/zenodo.24857581` (CERN Zenodo Concept DOI — resolves to latest release)
- **Source Archive**: [Software Heritage](https://archive.softwareheritage.org/browse/origin/directory/?origin_url=https://github.com/hooosberg/SOP.md) (UNESCO/INRIA)
- **License**: [MIT License](./LICENSE) (Specification, Schemas, Templates, Examples, Reference CLI, Tests, Agent Skills & Integrations)

---

## 1. Philosophy & Scope: Actions vs. Information Flow vs. Procedural Memory

Existing AI agent standards solve **interfaces** and **atomic actions**, while memory frameworks focus on **chat recall** or **static fact graphs**:
- **`MCP`** standardizes tool & resource connectivity (**Interface**).
- **`SKILL.md`** standardizes stateless atomic capabilities (**Node / Action**).
- **Episodic & Semantic Memory Frameworks** store conversation history or static facts, but cannot encode *how multi-step work moves across folders, tools, and sign-off gates*.

**`SOP.md`** fills the missing **Procedural Memory & Information-Flow Layer** in pure, Git-native Markdown + YAML:
1. **Local Procedural Knowledge**: Foundation models can pre-train public skills, but no vendor can pre-train your organization's internal information flow, accountability gates, or hard-won edge cases.
2. **Storage–Topology Decoupling**: Traditional hierarchical folders were designed for human browsing. In multi-project AI workflows, physical assets stay where they live (`mounts`), while logical execution graphs live in declarative `SOP.md` networks.
3. **Many-to-Many Procedural Memory Graph**: Shared Sub-SOP units act as reusable nodes mounted by multiple Master SOPs across different projects. When a pitfall is backpropagated into a shared unit's `Field Notes`, every connected Master thread inherits the lesson automatically.
4. **Static Contracts + Append-Only Routing Layer (Progressive 3-Level Adoption)**: Real-world AI agents are locally scoped and prone to ceremony fatigue. Instead of forcing upfront enterprise blueprints or mutating static YAML files with transient endpoint status, `SOP.md` separates **immutable workflow contracts & safety gates** (Layer 1) from **1-line append-only outcome logs** (`trails.log`, Layer 2) evaluated with read-time half-life decay—allowing workspaces to adopt features progressively: Level 0 (single `SOP.md`) -> Level 1 (`sop-workspace.yaml` + `extends:`) -> Level 2 (optional `trails.log` dynamic routing).

The key words **MUST**, **MUST NOT**, **REQUIRED**, **SHALL**, **SHALL NOT**, **SHOULD**, **SHOULD NOT**, **RECOMMENDED**, **MAY**, and **OPTIONAL** in this document and in compliant `.sop.md` files are to be interpreted as described in [RFC 2119](https://datatracker.ietf.org/doc/html/rfc2119).

---

## 2. Universal Coupling Model

Every SOP node exposes four orthogonal interfaces so Master flows stay loosely coupled from underlying tools (local scripts, spreadsheets, databases, CLI pipelines, or GUIs):

1. **`inputs` (Upstream Information Contract)**: Named data items or artifacts that MUST exist before a unit starts.
2. **`outputs` (Downstream Deliverable Contract)**: Named, verifiable artifacts written back upon completion.
3. **`gate` (Accountability Boundary)**:
   - `auto`: Proceeds automatically once verification checks pass;
   - `checkpoint`: Proceeds while persisting an immutable audit snapshot;
   - `human_signoff`: Halts cleanly in a staged state until an authorized human approves the transition.
4. **`state_file` (`run.yaml` Cross-Session State Bus)**: Plain-text YAML validated against [`schema/sop-run.schema.json`](./schema/sop-run.schema.json) tracking `stage`, `status`, `artifacts`, `units`, and `blockers` across sessions or different AI clients.

### 2.1 Optional Slot Binding (`bind`)
When a `Master SOP` mounts a cross-project shared `Sub-SOP` whose input slot name differs from the upstream artifact name in the current domain, the Master SOP MAY bind slots explicitly without renaming either side:

```yaml
units:
  - use: sop://shared/change-digest
    bind:
      upstream_summary: reconciliation_summary
```

Plain string entries (`- units/step-a.sop.md` or `- sop://shared/integrity-audit`) remain fully valid and default to direct name matching.

---

## 3. Workspace Workflow Graph (`sop-workspace.yaml`)

For single standalone procedures, a folder with `SOP.md`, `units/`, and `runs/` is sufficient.
For multi-project workspaces where multiple Master SOPs share common guardrails, environment settings, or cross-cutting checks, a workspace MAY declare a root **`sop-workspace.yaml`** validated against [`schema/sop-workspace.schema.json`](./schema/sop-workspace.schema.json):

```text
<workspace-root>/
├── sop-workspace.yaml            # Workspace graph index (env, mounts, registry, extends)
├── shared/                       # Reusable cross-project Sub-SOP units
│   ├── integrity-audit.sop.md
│   ├── privacy-sanitize.sop.md
│   └── human-signoff-gate.sop.md
├── masters/                      # Intent-indexed Master SOP threads
│   ├── software-release.sop.md
│   ├── financial-close.sop.md
│   └── public-syndication.sop.md
└── runs/                         # Cross-session state instances (auto-resumed when unfinished)
    └── <run-id>/
        └── run.yaml
```

### 3.1 Single Source of Truth (`env`) & Anti-Drift Rule
- Cross-cutting runtime constants (e.g., environment profiles, shared CLI paths, endpoint aliases, non-secret defaults) SHOULD be declared once under `env:` in `sop-workspace.yaml`.
- Sub-SOP units SHOULD reference `env.<key>` symbolically and MUST NOT copy-paste raw environment IDs across dozens of files (which causes silent cross-document drift when environments change).
- Secrets, passwords, API keys, and tokens MUST NEVER be stored in `env:` or any SOP file.

### 3.2 Physical Storage Decoupling (`mounts`)
- `mounts:` maps short logical aliases (e.g., `proj_alpha: "../projects/alpha"`) to existing physical folders on disk.
- SOPs reference project assets via `@proj_alpha/<relative-path>`, allowing existing folder trees to remain untouched without forced reorganization.

### 3.3 Clean Namespace Registry (`registry`)
- `registry:` maps clean namespace keys (e.g., `shared/privacy-sanitize: "shared/privacy-sanitize.sop.md"`) to reusable Sub-SOP files.
- Master SOPs reference registered units via `sop://<namespace-key>` (e.g., `sop://shared/privacy-sanitize`). Using colon-free keys in `registry:` ensures zero ambiguity across lightweight YAML parsers.

### 3.4 Workspace Inheritance (`extends`), Thin Anchors & Routing Logs (`trails_file`)
- `extends:` accepts a relative path or list of relative paths to parent `sop-workspace.yaml` hubs (e.g., `extends: ["../shared-hub/sop-workspace.yaml"]`). Child workspaces inherit parent `env`, `mounts`, `registry`, `masters`, and `trails.log` without duplicating paths, while local declarations override inherited keys.
- **Thin Anchor Pattern**: Sub-repositories or sibling project roots MAY place a minimal 4–5 line `sop-workspace.yaml` declaring only `workspace_version`, `name`, and `extends` (omitting `masters` and `trails_file`). Tooling automatically inherits parent `masters` for activation/validation and appends `trail` outcomes back to the inherited hub's `trails.log` unless `--local` or a local `trails_file` is explicitly specified.
- `trails_file:` (default `"trails.log"`) points to an append-only time-decaying routing log evaluated at read time.

---

## 4. Frontmatter Contract Schema

All `SOP.md` and `*.sop.md` files MUST use UTF-8 encoding and begin with a YAML frontmatter block validated against [`schema/sop-frontmatter.schema.json`](./schema/sop-frontmatter.schema.json).

### 4.1 Master SOP (`kind: master`)
Required fields: `sop_version` (`"0.3"`), `id` (kebab-case), `kind: master`, `title`, `gate`, `units`.
Optional fields: `state_file` (defaults conceptually to `"runs/<run_id>/run.yaml"`, only needed when persisting multi-session runs), `triggers` (keyword list for intent-driven activation), `targets` (explicit routing target slug/prefix list for scoped `trails.log` filtering), `inputs`, `outputs`, `summary`, `last_verified`.

### 4.2 Sub-SOP (`kind: sub`)
Required fields: `sop_version`, `id`, `kind: sub`, `title`, `gate`.
Optional fields: `inputs` (list — required for data-step units, optional for cross-cutting policy/guardrail units), `outputs` (list), `targets` (explicit routing target slug/prefix list), `status` (`active` | `experimental` | `deprecated`), `resources` (`isolation`, `mutex`), `summary`, `last_verified`.

---

## 5. Intent-Driven Sparse Activation & Episodic Auto-Resume

Instead of ingesting an entire workspace or unbounded historical logs into an LLM context window:
1. **Intent Matching**: Match the operator's request against Master SOP `triggers`, `id`, and `title`.
2. **Minimal Subgraph Loading**: Load only the matched Master SOP, its active shared/local Sub-SOPs (optionally narrowed to a requested unit), and referenced `@mount` assets.
3. **Episodic Auto-Resume**: Scan hot `runs/*/run.yaml` (skipping cold `runs/archive/`) for unfinished records (`status` in `running`, `blocked`, `awaiting_signoff`, `staged_for_signoff`) associated with the matched Master SOP and inject their `stage` and `blockers` directly into context.

---

## 6. Operational Lessons, Dynamic Routing & Bounded Growth

### 6.1 Living Operational Lessons (`Field Notes`)
Each Sub-SOP SHOULD maintain a `## Field Notes` section capturing durable, pattern-level edge cases discovered in practice:
- **Backpropagation**: When a run uncovers a reusable failure mode, append a concise 1–3 line rule to the responsible Sub-SOP's `Field Notes` tagged with `[verified: YYYY-MM]`. All Master SOPs mounting that shared unit inherit the lesson immediately.
- **Consolidation Cap**: To prevent unbounded bloat, each unit SHOULD keep `Field Notes` at or below a soft cap of **12 entries**. When exceeded, agents SHOULD propose consolidating overlapping entries or archiving obsolete notes.
- **Sanitization Invariant**: `Field Notes` MUST remain pattern-level and MUST NOT contain raw timestamps from one-off logs, personal home paths, credentials, or confidential data.

### 6.2 Optional Time-Decaying Routing Log (`trails.log`)
For multi-target routing, endpoint selection, or fallback providers where static binary graphs cannot capture live reliability, workspaces MAY enable an append-only `trails.log` (keeping static `.sop.md` contracts untouched):

```text
YYYY-MM-DD | <symbol> | <target_id> | <concise reason>
```

Five unambiguous single-character symbols govern read-time routing with **zero background daemons** and **zero manual float math**:
1. **`+` (Verified Success · Half-life 30d)**: Adds $+1.0 \cdot 2^{-\Delta t / 30}$. Frequently verified targets deepen; untouched targets naturally fade to stale status after 90+ days (`|score| < 0.15`).
2. **`-` (Mild Friction · Half-life 45d)**: Adds $-0.6 \cdot 2^{-\Delta t / 45}$. Temporarily suppresses degraded targets while allowing natural recovery once faded (`|score| < 0.15`).
3. **`x` (Hard Inhibit / Negative Memory · Half-life 150d)**: Adds $-2.5 \cdot 2^{-\Delta t / 150}$ and takes highest routing precedence over cooldown (`~`). Preserves explicit **negative operational memory** so fresh agents NEVER auto-route to deprecated, compliance-locked, read-only, or permanently unavailable targets unless explicitly superseded by a chronologically newer verified `+` entry (which clears pre-recovery negative debt). After 150+ days, tooling softens the notice to prompt human re-verification rather than silently re-enabling.
4. **`~` (Cooldown & Precondition Gate)**: Includes `until:YYYY-MM-DD` and/or optional `req:<cond>` precondition tokens (e.g., `req:quota_reset req:oauth_verified`) in the note. Pauses routing until the date passes without erasing accumulated positive history; if `req:` tokens are present, tooling surfaces a `[PRECONDITION GATE]` reminder after expiry until a chronologically newer verified `+` entry supersedes it.
5. **`!` (Transient Incident)**: Records a one-off timeout or 5xx error with **zero weight penalty**, preventing agents from falsely inhibiting healthy targets while surfacing the latest incident notice.

`<target_id>` is an opaque, domain-agnostic resource slug (no spaces, no `|` delimiters, no redundant `target:` prefix; e.g., `ci-runner-eu`, `api-provider-a`, `registry-x`). Operational examples such as rate limits, maintenance windows, or read-only locks are purely illustrative and do not bind the protocol to any specific domain or execution layer.

**Chronological Replay, Scope Separation & Atomic Writes**: When merging workspace + inherited parent `trails.log` files, evaluators MUST order all valid entries chronologically by `(date, sequence_index)` before replaying state transitions so out-of-order lines or cross-file histories evaluate deterministically. Shared parent-hub `trails.log` files SHOULD track cross-project routing signals (shared providers, external endpoints, runtime environments), whereas single-project build/release receipts belong in project-local `runs/<id>/run.yaml` or project-local `trails.log`. Tooling SHOULD append entries safely via `sop-md trail` (using file locking / exclusive header initialization + `O_APPEND`, avoiding blank lines or extra `|` columns) and warn on schema drift during `smell` / `validate-graph`.

State evaluation precedence MUST follow: **Hard Inhibit (`x`) > Active Cooldown (`~`) > Unverified Precondition Gate (`req:`) > Friction ($W \le -0.15$) > Faded / Stale ($|W| < 0.15$ and $\ge 90\text{d}$ since latest `+`/`-` activity) > Active / Neutral**.

Agents MUST NOT place hard inhibition (`x`) on a shared target unilaterally after a single transient network blip; permanent inhibition SHOULD be confirmed under `human_signoff`.

### 6.3 Bounded Long-Term Growth & Self-Compaction (Hot/Cold Consolidation)
To prevent workspace files from degrading into unbounded logs over months or years—without introducing heavy compaction daemons—`SOP.md` enforces lightweight **hot/cold boundaries** and **header-declared self-compaction** where bounded signals guide agent consolidation:

1. **Hot vs. Cold `runs/` Isolation**: Keep only unfinished batches (`running`, `blocked`, `awaiting_signoff`, `staged_for_signoff`) directly under `runs/`. Move completed or abandoned batches to `runs/archive/YYYY-QN/`; tooling and agents MUST skip `runs/archive/` during routine auto-resume scans to keep active context bounded.
2. **Self-Compacting `trails.log` (Soft Cap: `150` entries)**: Keep a `# Compaction Policy` header at the top of `trails.log`. When active entries exceed `150`, tooling surfaces a read-only compaction hint (never mutating silently); on consolidation, the agent or operator appends evicted lines to a cold audit log (`archive/trails-YYYY.log`, skipped on routine reads), drops expired `~` cooldowns and `> 30d` transient `!` blips, folds repetitive old `+`/`-` entries by target frequency, and **MUST preserve all active `x` hard-inhibit vetoes**.
3. **Thin Hub Index (`sop-workspace.yaml`)**: The workspace hub MUST remain a thin routing index (no execution diaries or logs); human evolution narratives belong in separate cold-archive documents excluded from routine task activation.
4. **Bounded `Field Notes` (Soft Cap: `12` entries/unit)**: Consolidate overlapping entries or promote mature invariants into the unit body once the soft cap is exceeded.

---

## 7. Graph Static Verification & Governance

Compliant tooling (such as [`sop_md/`](./sop_md/)) statically validates:
1. **Contract & Link Integrity**: All `sop://` URIs, relative paths, `@mount` directories, `extends:` inheritance targets, and `gate` enum values resolve cleanly against the schemas (`schema/*.json`).
2. **Cycle Detection (DAG Invariant)**: No circular Master/Sub or `extends:` workspace dependencies exist.
3. **Dataflow Soundness**: Every unit's required `inputs` (after applying any `bind:` mappings) are satisfied by Master `inputs` or preceding units' `outputs`, and all declared Master `outputs` are produced.
4. **Run State & Hygiene Checks**: Active `runs/*/run.yaml` checkpoints conform to `schema/sop-run.schema.json`; lightweight hygiene scans (`sanitize`) flag leaked personal paths, common token prefixes, or private emails; and `env` constants are warned when hardcoded outside URLs.
5. **Runtime Enforcement of `human_signoff` & `x` Vetoes**: Because Markdown prompts are advisory, irreversible transitions (`gate: human_signoff`) and hard-inhibited routing targets (`x`) SHOULD be enforced deterministically via host lifecycle hooks (e.g., `integrations/claude-code/`) or an MCP server bridge (`sop-md mcp`).

---

## 8. Machine-Readable Interfaces (`--json`, Hooks & MCP)

To ensure deterministic host integration alongside `MCP` and `SKILL.md` without brittle prose scraping:
1. **Structured CLI JSON Output (`--json`)**: Core inspection, write, and validation commands (`validate`, `validate-graph`, `activate`, `smell`, `trail`, `backprop`, `init-run`, `update-run`, `impact`, `sanitize`) MUST support a `--json` flag emitting valid UTF-8 JSON to `stdout` while preserving standard non-zero exit codes on validation failures or errors.
2. **Stdio MCP Bridge (`sop-md mcp`)**: Reference tooling MAY expose a zero-dependency JSON-RPC 2.0 stdio Model Context Protocol (MCP) server providing structured tools (`sop_activate`, `sop_smell`, `sop_trail`, `sop_backprop`, `sop_init_run`, `sop_update_run`, `sop_validate_graph`) so any MCP-capable host can query workflow contracts, manage `run.yaml` checkpoints, append trails, backpropagate Field Notes, and verify graphs natively.
3. **Deterministic Host Hooks & Action-Intent Guardrail Semantics**: Lifecycle hooks (such as the Claude Code `PreToolUse` hook in `integrations/claude-code/`) and embedded agent harnesses SHOULD invoke `sop-md smell --json` / `evaluate_tool_guard()` to enforce hard-inhibited (`x`) targets under two normative invariants:
   - **Action-Intent Boundary**: Non-path external channel/platform `[x]` slugs MUST match active outbound, navigation, publish-flag, or external-channel intent — NEVER false-blocking read-only local file inspection, memory/SOP queries, local unit-test fixture strings, or DOM operations on unrelated legitimate sites.
   - **Per-Item Skip-Not-Abort Semantics**: Blocking a single `[x]` target MUST NOT abort an entire multi-step run (`abort_run: false`). Hosts and agents SHOULD skip only the restricted item (or apply the workaround recorded in its `trails.log` note) and continue completing all remaining tasks.
