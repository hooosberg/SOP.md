# Changelog

All notable changes to the `SOP.md` specification and reference tooling will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
Detailed sanitized field-testing & fuzz-verification reports for each release are tracked in [`ITERATION_LOG.md`](./ITERATION_LOG.md).

## [0.3.11] - 2026-12-12

### Added
- **Action-Intent `[x]` Tool Guard Evaluator (`sop_md/core/trails.py`)**: Added pure, zero-dependency `evaluate_tool_guard(tool_name, tool_input, inhibited_items)` (exported via `sop_md` and `sop_md.core`) implementing MCP unwrapping, quote-aware segmented shell command inspection, explicit URL-host matching for browser actions, path-target protection, and structured per-item skip-not-abort decisions (`action: "skip_target_only"`, `abort_run: false`).

### Fixed
- **False-Positive Blocks & Whole-Run Aborts in Reference Routing Hook (`integrations/claude-code/check_routing_gate.py`, `SPEC.md`, `skills/sop-runner/SKILL.md`, `sop_md/mcp.py`)**: Upgraded the official Claude Code `PreToolUse` hook to delegate to `evaluate_tool_guard()` so read-only local file searches (`Read`/`Grep`/`rg`), memory/SOP MCP queries, and local `node -e` / `python3 -c` unit-test fixture strings are never false-blocked by external channel `[x]` slugs, while genuine outbound calls, publish flags, browser navigations, and path-like `[x]` targets are cleanly blocked with explicit skip-not-abort instructions.

## [0.3.10] - 2026-12-09

### Added
- **Atomic `run.yaml` Lifecycle Tools (`init-run` / `update-run` CLI & `sop_init_run` / `sop_update_run` MCP)**: Closed the read-only run-state gap by adding `sop-md init-run --json` and `sop-md update-run --json` alongside the 6th and 7th MCP tools (`sop_init_run`, `sop_update_run`), supporting locked atomic updates, `in_progress`/`cancelled` status aliases, safe YAML quoting for `stage`/`latest_note`, date-prefixed `YYYY-MM-DD_<run_id>` lookup, and `sop://`/path unit stem resolution.
- **Host Ephemeral Cache Hygiene (`.gitignore`)**: Added `/hot-context.yaml` and `*.hot-context.lock` to root `.gitignore` so host-layer ephemeral spatial focus caches stay cleanly separated from Git-versioned `SOP.md` procedural contracts.

### Fixed
- **False Master SOP Activation on Generic Queries (`sop_md/core/constants.py`, `sop_md/core/engine.py`)**: Hardened `score_master_intent()` with phrase cohesion scoring, ASCII word-boundary matching, symmetric English/CJK generic software stopword filtering, and `MIN_ACTIVATE_SCORE = 3`, eliminating false positives on routine file-lookup or code-reading queries while preserving true workflow recall.

## [0.3.9] - 2026-12-08

### Fixed
- **Diamond Workspace Inheritance (`sop_md/core/workspace.py`)**: Shared `seen` across `extends:` branches (keeping `stack` copied solely for cycle detection) so diamond graphs (`A -> [B, C] -> D`) no longer reload `D` and overwrite `B`'s overrides; aggregated explicit `runs_dirs` across the inheritance chain so `activate` never probes parent directories outside declared workspaces.
- **Numbered `Field Notes` Headings (`parser.py`, `engine.py`, `validator.py`)**: Unified heading detection on `FIELD_NOTES_HEADING_RE` (`^##\s+(?:\d+\.\s+)?Field Notes\b`) across extraction, backpropagation insertion, and `[ENV-SSOT]` exemption.
- **Strict ISO Date Validation (`constants.py`)**: Enforced `^\d{4}-\d{2}-\d{2}$` in `parse_iso_date_safe()` so Python 3.11+ `date.fromisoformat()` no longer accepts compact `YYYYMMDD` or week dates into `trails.log`, `smell --today`, or `activate --today`.
- **Sanitizer Coverage & Path Accuracy (`validator.py`)**: Extended `sop-md sanitize` to scan `.toml`, `.ini`, `.cfg`, `.env`, `.env.*`, `.gitignore`, `.npmrc`, `.pypirc`, and `.netrc`; replaced filename-based skips with exact self-file path matching (`core/constants.py`); evaluated `SKIP_WALK_DIRS` / `templates` against relative paths; surfaced explicit `skipped_non_utf8` warnings; added `.expanduser()` to `cmd_validate`.
- **Run Initialization & Level-0 Support (`engine.py`, `integrations/claude-code/`)**: Emitted valid `artifacts: {}` / `units: {}` and deduplicated repeated unit keys in `cmd_init_run`; enabled `backprop` and Claude Code `PreToolUse` hook on Level-0 standalone `SOP.md` projects (`+ SOP_WORKSPACE` fallback); fixed Windows `python3`/`python` fallback in `action.yml`.
- **Examples, Templates & Legacy Naming Cleanup**: Aligned `examples/release-governance/SOP.md` and `examples/information-syndication/SOP.md` contracts to pass `validate-graph`; added `templates/trails.log`; replaced all remaining `sop_cli.py` references in `skills/sop-runner/SKILL.md`, `sop_md/cli.py`, `sop_md/core/trails.py`, and examples with `sop-md`.

### Changed
- **Packaging, PyPI Presentation & Distribution Consistency**: Added `MANIFEST.in` so PyPI `sdist` archives pass the entire test suite; migrated `pyproject.toml` to PEP 639 (`license = "MIT"`, `license-files = ["LICENSE"]`, `setuptools>=77.0.0`, `requires-python = ">=3.9"`); converted `README.md` relative links to absolute GitHub URLs and replaced raw LaTeX with PyPI-safe Unicode; added release-tag/version consistency & isolated sdist/wheel smoke checks to `publish-pypi.yml` and `tests/test_architecture.py`.

## [0.3.8] - 2026-12-08

### Changed
- **Microkernel Package Architecture (`sop_md/core/` + `cli.py` + `mcp.py`)**: Refactored the 2,908-line `scripts/sop_cli.py` monolith into a zero-dependency Python package separating the pure protocol kernel (`sop_md/core/`: `constants`, `parser`, `workspace`, `trails`, `validator`, `engine`) from external host entrypoints (`sop_md/cli.py`, `sop_md/mcp.py`), with `sop-md = "sop_md.cli:main"` and `python3 -m sop_md` as the single canonical entrypoint.
- **Minimalist Repository Layout & Guardrails**: Removed the duplicate `scripts/` directory, consolidated auxiliary Markdown docs (`README.zh-CN.md`, `CHANGELOG.md`, `ITERATION_LOG.md`, `SAFETY_AND_COMPLIANCE.md`, `CONTRIBUTING.md`) under `docs/`, added root-level `.gitignore` rules preventing accidental commits of local `/trails.log`, `/runs/`, `/sop-workspace.yaml`, or `*.sop.lock` files, and migrated `action.yml`, CI workflows, and Claude Code hooks to `python3 -m sop_md`.

### Added
- **Automated Architecture Boundary & Link Integrity Suite (`tests/test_architecture.py`)**: Added 4 permanent tests verifying via AST that `sop_md/core/` never imports `cli`/`mcp` or host-protocol tokens, verifying stateless `fallback_roots` injection, verifying `python3 -m sop_md` packaging, and asserting zero broken relative Markdown links across `README.md`, `SPEC.md`, `llms.txt`, and `docs/*.md` (29 unit tests passing).

## [0.3.7] - 2026-12-08

### Added
- **Zero-Error Startup Bootstrap & Catalog Mode (`sop_activate`)**: Made `query` optional in `sop_activate` (defaulting to `"*"`); calling `sop_activate()` or `sop_activate(query="*")` now returns `ok: true` with `mode: "catalog"`, reporting `server_version`, `workspace`, `workspace_source`, `counts`, `available_masters`, all active `unfinished_runs` (skipping `runs/archive/`), `routing_guardrails`, `warnings`, and `compaction_hints` instead of an error frame.
- **Explicit Workspace Resolution Source (`workspace_source`)**: Included `workspace_source` (`explicit`, `cwd`, `mcp_roots`, or `env:SOP_WORKSPACE`) in JSON responses from `activate`, `smell`, and `validate-graph` for transparent startup diagnostics.

### Fixed
- **Bidirectional MCP 2024-11-05 `roots/list` Handshake**: Detected client `capabilities.roots` during `initialize`, initiated server-to-client `roots/list` requests on `notifications/initialized` and `notifications/roots/list_changed`, silently consumed client JSON-RPC responses without emitting `-32600` errors, and atomically replaced session roots on workspace switches.
- **Workspace Precedence & Cross-Session Isolation**: Removed cross-call mutation of global `_MCP_SESSION_ROOTS` from explicit `workspace` tool arguments (preventing silent cross-project bleed on shared long-lived MCP daemons) and fixed `SOP_WORKSPACE` file paths preempting local `cwd` or `mcp_roots` workspaces; resolution now strictly follows `explicit -> cwd -> mcp_roots -> env:SOP_WORKSPACE`.
- **Windows `file://` Drive-Letter Root URIs & CI Runner Isolation**: Handled Windows `file://C:/...` and `file:///C:/...` root URIs cleanly in `_extract_mcp_roots()` and separated `macos-latest` CI runs into a dedicated release/manual workflow to avoid public arm64 runner queue timeouts.

## [0.3.6] - 2026-12-07

### Added
- **`sop_backprop` MCP Tool & `--json` CLI Flag**: Added the 5th MCP tool (`sop_backprop`) and `sop_cli.py backprop --json` using thread- and process-safe locked atomic temp-file replacement (`flock` + `os.replace`), returning `field_notes_count` and consolidation hints when exceeding the 12-entry soft cap.
- **Scoped Bounded Routing in `activate` (`targets:` & `routing_guardrails`)**: Added optional `targets:` frontmatter scoping and `O(N)` token-boundary target detection so multi-project hubs no longer dump dozens of unrelated verbose `trails.log` entries into single-workflow activations, while preserving 100% visibility of `inhibited` (`x`) and `cooling` (`~`) slugs in `routing_guardrails`.
- **Hybrid Word-Token + CJK 2-Gram Intent Scorer & Self-Healing `[MISS]` Catalog**: Upgraded `activate` intent scoring to handle multi-word rephrasing and CJK natural-language queries without external dependencies, and added `available_masters` catalog output on unmatched or `*` queries.
- **Level-0 Standalone `SOP.md` & GUI MCP `/` CWD Recovery**: Supported zero-`sop-workspace.yaml` standalone `SOP.md` repositories across `activate` / `trail` / `smell` / `validate-graph`, `~/...` tilde expansion, `SOP_WORKSPACE` fallback, MCP client `roots` negotiation, `initialize.instructions`, JSON-RPC 2.0 batch requests, and dual `NDJSON` + `Content-Length` stdio framing.

### Fixed
- **YAML Colon-Key Splitting (`sop://` URIs & Quoted Colons)**: Replaced naive `split(":", 1)` in `parse_yaml_block()` with quote- and whitespace-aware `split_yaml_key_value()` so `sop://...` registry keys and quoted keys containing `:` parse cleanly.
- **Concurrency & MCP Chaos Hardening**: Serialized `redirect_stdout` across threads, fixed prefix-substring false deduplication in `backprop` (`Pattern-1` vs `Pattern-10`), added cycle-safe symlink/vendored-dir walking with a 10 MB text cap, and isolated malformed MCP tool argument types so unexpected inputs never terminate the stdio daemon.

## [0.3.5] - 2026-12-07

### Added
- **Official MCP Registry Manifest (`server.json`)**: Added a validated root `server.json` manifest (`io.github.hooosberg/sop-md`, PyPI `sop-md`, `runtimeHint: "uvx"`, `packageArguments: ["mcp"]`) and PyPI README ownership marker (`mcp-name: io.github.hooosberg/sop-md`) for publishing directly to `registry.modelcontextprotocol.io`.

## [0.3.4] - 2026-12-07

### Security & Licensing
- **Unified MIT License (`LICENSE`)**: Replaced legacy dual-license summary files (`LICENSE-CODE` / `LICENSE-SPEC`) with a standard root MIT `LICENSE` covering the entire repository (specification, schemas, templates, examples, CLI, tests, agent skill, MCP bridge, hooks, and GitHub Action) so GitHub and automated SPDX/OSPO scanners detect `MIT` cleanly.
- **GitHub Action Script-Injection Fix (`action.yml`)**: Passed all composite action inputs (`inputs.path`, `inputs.workspace`) through step-level `env:` variables instead of direct shell interpolation (eliminating CWE-78 command injection).
- **Concurrency-Safe `trail` Appends & Expanded `sanitize` Patterns**: Replaced non-atomic header creation/newline checks in `cmd_trail` with `O_CREAT | O_EXCL` header initialization plus Unix `fcntl.flock` serialization; added Google API, Slack, Stripe live key, and JWT patterns to `sanitize`.

### Added
- **Machine-Readable `--json` Output**: Added `--json` structured output across `validate`, `validate-graph`, `activate`, `smell`, `trail`, `impact`, and `sanitize`.
- **Zero-Dependency Stdio MCP Server (`sop-md mcp`)**: Added a pure Python stdlib JSON-RPC 2.0 MCP stdio server exposing `sop_activate`, `sop_smell`, `sop_trail`, and `sop_validate_graph`.
- **Deterministic Claude Code Hook Integration (`integrations/claude-code/`)**: Added ready-to-use `PreToolUse` hook (`check_routing_gate.py`) and `.claude/settings.json` example that deterministically blocks tool calls targeting hard-inhibited (`x`) slugs.
- **Run State Schema & CI Conformance Matrix**: Added `schema/sop-run.schema.json`, active `run.yaml` validation inside `validate-graph`, Draft 2020-12 JSON Schema conformance tests (`tests/test_schema_conformance.py`), and a cross-OS / Python 3.8–3.12 CI matrix.

### Fixed
- **Cross-File / Out-of-Order Chronological Replay (`evaluate_trails`)**: Sorted merged events across parent/child `trails.log` files by `(date, sequence)` prior to state replay so an older `x` read after a newer `+` cannot corrupt recovery score.
- **`run.yaml` Nested `units:` Round-Trip Parsing**: Updated `parse_yaml_block()` to parse nested `units: { <id>: { status, gate, notes } }` maps generated by `init-run`, recognized `staged_for_signoff` as an active run status, tightened `activate` trigger matching, and aligned `SPEC.md` section numbering (`6.1`–`6.3`, plus Section `8`) and engineering terminology.

## [0.3.3] - 2026-12-07

### Added
- **Zero-Dependency Conformance & Monkey Fuzz Suite (`tests/test_sop_cli.py`)**: Added 11 stdlib `unittest` suites covering 500-round YAML/frontmatter fuzzing, 500-line malformed/binary `trails.log` fuzzing, 300-sequence randomized routing state-machine invariants, and filesystem traps, wired into GitHub Actions CI and PyPI pre-publish gates.
- **Sanitized Iterative Engineering Log (`ITERATION_LOG.md`)**: Decoupled per-release empirical testing reports from the core `README.md` / `README.zh-CN.md` conceptual overview.
- **Upward Workspace Auto-Discovery & Filtering**: Workspace commands now accept directory paths or default to `.` (walking upward to locate `sop-workspace.yaml`), `trail` accepts both 3-arg and 4-arg forms (plus `--local`), and `smell` adds `--target` and `--limit` filters.

### Fixed & Changed
- **Thin Anchor Inheritance (`extends:`)**: `load_workspace()` now propagates inherited parent `masters`, accepts scalar or list `extends:` values, flags missing `extends:` targets in `validate-graph`, and defaults Thin Anchor `trail` writes to the inherited hub `trails.log`; updated `schema/sop-workspace.schema.json` to allow `anyOf: [masters, extends]`.
- **Routing Chronology & Post-Veto Recovery (`evaluate_trails`)**: Tracked `(date, sequence)` ordering so same-day transitions (`x -> +`, `+ -> x`, `~ -> +`) evaluate deterministically, cleared residual `-2.5` negative score debt and superseded cooldown/precondition gates when a newer verified `+` supersedes `x`/`~`, surfaced latest `!` incidents explicitly, and guarded calendar parsing against invalid dates.
- **Ceremony Pruning & Performance**: Removed the full-directory `ws_dir.rglob("*")` scan from `activate`, capped default `activate` active-trail display to top 10 (`--all-trails` for full list), made `inputs`/`outputs` optional on guardrail `kind: sub` contracts and `state_file` optional on single-session `kind: master` contracts, fixed `backprop` to insert inside `## Field Notes`, and exempted URLs from `[ENV-SSOT]` warnings.

## [0.3.2] - 2026-12-07

### Changed
- **Always-Latest Scholarly DOI (`Concept DOI`)**: Updated all repository badges, `CITATION.cff`, `SPEC.md`, `llms.txt`, and BibTeX snippets from the version-pinned `v0.2.1` DOI (`10.5281/zenodo.24857582`) to the CERN Zenodo Concept DOI (`10.5281/zenodo.24857581`), which always resolves to the latest release (`v0.3.2` archived at `10.5281/zenodo.24921413`).
- **Permanent Source Archival (Software Heritage / UNESCO-INRIA)**: Registered `hooosberg/SOP.md` in Software Heritage (`v0.3.2` snapshot `swh:1:snp:c36b0d6d6e777f5fba71aa15f3fa6249809844ec`), added the SWH badge across `README.md` and `README.zh-CN.md`, and recorded the SWHID in `CITATION.cff`.
- **Official Ecosystem Distribution (PyPI & GitHub Marketplace)**: Published the zero-dependency `sop-md` CLI package to PyPI (`https://pypi.org/project/sop-md/`, installable via `uvx sop-md` / `pip install sop-md`) via OIDC Trusted Publishing (`.github/workflows/publish-pypi.yml`), and published `SOP.md Validator & Sanitizer` (`action.yml`) to the GitHub Marketplace (`AI Assisted` & `Code quality`).

## [0.3.1] - 2026-12-05

### Added
- **Atomic `trails.log` Writes & Precondition Gates**: Upgraded `sop_cli.py trail` to single-write `O_APPEND` with newline guard, target-slug normalization, pipe sanitization, `--until YYYY-MM-DD`, and repeatable `--req <cond>` precondition gates with `[TRAIL-LINT]` validation.
- **Zero-Dependency Packaging & Comparison Matrix**: Added `pyproject.toml` (`uvx --from git+https://github.com/hooosberg/SOP.md sop-md ...`), GitHub Action `action.yml`, and architectural comparison tables clarifying how `SOP.md` complements `MCP`, `SKILL.md`, `AGENTS.md`, `run_workflow`, `gh-aw`, and `agent-sop`.

## [0.3.0] - 2026-12-05

### Added
- **Stigmergic Trail Layer (`trails.log` + Read-Time Half-Life Evaporation)**:
  - Introduces an append-only 5-symbol pheromone trail format (`+` positive trail, `-` mild friction, `x` hard inhibit / Negative Procedural Memory, `~` refractory cooldown `until:YYYY-MM-DD`, `!` zero-penalty transient incident) inspired by slime-mold (*Physarum*) flow networks and ant-colony stigmergy.
  - Eliminates manual float tuning and multi-file YAML churn while keeping static station `.sop.md` contracts untouched.
- **Lazy Workspace Inheritance (`extends:`)**:
  - `sop-workspace.yaml` now supports inheriting parent hubs (`env`, `mounts`, `registry`, and `trails.log`) via relative paths with cycle protection and local child overrides.
- **CLI Stigmergy Commands (`scripts/sop_cli.py`)**:
  - Added `trail` (1-line append-only footprint logger) and `smell` (live decayed routing report across Active / Cooldown / Inhibited / Regrown Grass states); integrated live trail smelling directly into `activate` and `.log` coverage into `sanitize`.
- **Archival DOI**:
  - Registered CERN Zenodo DOI (`10.5281/zenodo.24857582`).

## [0.2.0] - 2026-12-05

### Added
- **Core Specification (`SPEC.md`)**: Plain-text, domain-agnostic standard for stateful information flows, loosely coupled `master`/`sub` contracts (`inputs` -> `gate` -> `outputs`), and multi-project **Procedural Memory Graphs**.
- **Workspace Memory Graph Index (`sop-workspace.yaml` + `schema/sop-workspace.schema.json`)**:
  - `env:` Single Source of Truth for non-secret runtime constants to eliminate cross-file drift.
  - `mounts:` Logical `@alias/...` mounting to decouple physical folder layout from workflow topology.
  - `registry:` Clean namespace registry enabling many-to-many shared Sub-SOP units (`sop://<key>`).
- **Frontmatter Contract Schema (`schema/sop-frontmatter.schema.json`)**: Draft 2020-12 schema validating `master` (`triggers`, `units`, optional `bind:` slot mapping) and `sub` contracts.
- **Episodic Auto-Resume & Memory Consolidation**: Structured `runs/*/run.yaml` auto-resume during intent activation, plus `[verified: YYYY-MM]` tagging and `<= 12` entry consolidation cap for `Field Notes`.
- **Zero-Dependency CLI (`scripts/sop_cli.py`)**: Pure Python 3 standard library `validate`, `validate-graph` (DAG cycle check, `bind` dataflow verification, `env-ssot` anti-drift lint), `activate`, `impact`, `graph`, `backprop`, `sanitize`, and `init-run`.
- **Drop-In Agent Bridge (`skills/sop-runner/SKILL.md`)**: `agentskills.io`-compatible skill supporting sparse activation, auto-resume, and `Field Notes` backpropagation.
- **Cross-Domain Reference Blueprints (`examples/`)**: `multi-project-network/`, `financial-reconciliation/`, `release-governance/`, and `information-syndication/`.
- **Governance, Discovery & CI**: `SAFETY_AND_COMPLIANCE.md`, `llms.txt`, `CITATION.cff`, `CONTRIBUTING.md`, GitHub Actions CI, and dual licensing (`CC BY 4.0` + `Apache-2.0`).
