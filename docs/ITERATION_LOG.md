# `SOP.md` Iterative Engineering & Field-Testing Log

This log records sanitized engineering findings, empirical usage observations, defect root causes, and verification / fuzz-testing results across tagged releases of `SOP.md` and the `sop_md` reference package.

> **Sanitization Policy**: All entries are strictly domain-neutral and scrubbed of personal identifiers, local paths, private project names, and third-party account states (`sop-md sanitize` verified `CLEAN` in CI).

---

<a id="v0311"></a>
## `v0.3.11` (2026-12-12) — Action-Intent `[x]` Guardrail Evaluator (`evaluate_tool_guard`) & Skip-Not-Abort Semantics

### 1. Empirical Findings from Real Multi-Agent Desktop Host Runs
Real-world multi-step production runs in embedded desktop hosts (such as Tedcub) and self-debugging workflows exposed two subtle defects in how `[x]` hard-inhibited targets were enforced by reference hooks and host adapters:
1. **Naive Substring False Positives Across Raw `tool_input` JSON**: Checking `re.search(target, json.dumps(tool_input))` without inspecting tool semantics caused non-path channel/platform `[x]` slugs (e.g., `blocked-chan`) to false-block read-only local code searches (`rg`/`Grep`), file reads (`Read`), internal memory/SOP MCP queries (`sop_smell` / chat history search), local inline unit-test snippets (`node -e` / `python3 -c` containing quoted fixture URLs), and DOM form interactions on unrelated legitimate sites.
2. **Whole-Run Termination on Single-Item `[x]` Blocks**: Reference hook messages and guardrail specs lacked an explicit **per-item skip-not-abort contract** (`abort_run: false`). When an agent hit a single inhibited target inside a 20-step batch, hosts and external CLI runtimes often aborted the entire mission instead of skipping only that restricted item (or applying the workaround documented in `trails.log`) and finishing the remaining tasks.

### 2. Kernel Upgrades & Verification
- **Canonical Action-Intent Guardrail Function (`sop_md/core/trails.py`)**: Added zero-dependency `evaluate_tool_guard(tool_name, tool_input, inhibited_items)` (exported from `sop_md` and `sop_md.core`):
  - Unwraps nested MCP calls (`call_mcp_tool`, `mcp__<server>__<tool>`, `<server>:<tool>`) and normalizes generic permission kinds (`other`/`action`) carrying a shell command payload;
  - Exempts read-only local file tools, internal SOP/memory MCP servers, and partial streaming frames for non-path slugs, while preserving strict path-level blocking for path-like `[x]` targets (`/`, `~`, `.`);
  - Applies URL host matching for browser navigation/script tools and quote-aware segmented inspection for shell tools (blocking true outbound commands like `curl`/`wget`/`open`, shell-level `--target`/`--endpoint` flags, and inline scripts invoking HTTP clients like `fetch()`/`requests.`, while allowing local `rg`/`git` and local test fixtures);
  - Returns explicit `action: "skip_target_only"` and `abort_run: False` with actionable skip-or-workaround guidance.
- **Reference Hook & Normative Spec Alignment**: Upgraded `integrations/claude-code/check_routing_gate.py` to delegate directly to `evaluate_tool_guard()`, and codified the Action-Intent Boundary & Per-Item Skip-Not-Abort invariants across `SPEC.md` (§8.3), `skills/sop-runner/SKILL.md`, and `sop_md/mcp.py` instructions.
- **Verification (`tests/test_sop_cli.py`)**: Added end-to-end unit and live subprocess hook tests covering false-positive immunity, true-positive enforcement, generic tool-kind normalization, and skip-not-abort payloads (**43 unit tests passing**, `sop-md sanitize` CLEAN).

---

<a id="v0310"></a>
## `v0.3.10` (2026-12-09) — Intent Scoring Noise Reduction & Atomic `run.yaml` Write-Back (`sop_init_run` / `sop_update_run`)

### 1. Empirical Findings from Multi-Round Agent & Host-Embedding Stress Tests
Evaluating `sop_md` across both external stdio MCP hosts and native embedded agent harnesses under randomized multi-turn sandbox workloads surfaced two protocol-adjacent kernel gaps (while confirming that the `v0.3` declarative contract model in `SPEC.md` itself required zero schema changes):
1. **High False-Positive Activation on Routine Queries**: In `v0.3.9`, `score_master_intent()` awarded points to generic software/workspace words (e.g., `project`, `file`, `check`, `项目`, `文件`, `分析`) and overlapping CJK bigrams without a minimum score floor, causing casual file lookups or single-file Q&A prompts to falsely match unrelated Master SOPs.
2. **Missing Atomic `run.yaml` Write-Back in CLI & MCP**: Agents and embedded hosts could inspect `unfinished_runs` via `sop_activate`, but had no structured CLI/MCP write primitives to initialize or update `runs/<run_id>/run.yaml` checkpoints atomically—forcing fragile ad-hoc file edits or losing progress across session handoffs.

### 2. Kernel Upgrades & Verification
- **Noise-Resistant Bilingual Intent Scoring (`constants.py`, `engine.py`)**: Added symmetric English/CJK generic stopword sets, ASCII word boundaries, phrase cohesion bonuses, and `MIN_ACTIVATE_SCORE = 3`, eliminating false Master activations on unrelated queries while retaining accurate multi-word workflow matching.
- **Atomic `run.yaml` CLI & MCP Lifecycle (`engine.py`, `cli.py`, `mcp.py`)**: Implemented `cmd_init_run` / `cmd_update_run` (`init-run --json`, `update-run --json`) and exposed `sop_init_run` / `sop_update_run` (bringing the stdio MCP server to 7 structured tools), with date-prefix run lookup, `sop://`/path unit stem resolution, status alias normalization (`in_progress` -> `running`, `cancelled` -> `abandoned`), and safe YAML serialization passing `validate-graph`.
- **Clean Boundary with Host Spatial Caches (`.gitignore`)**: Ignored host-managed `/hot-context.yaml` and `*.hot-context.lock` files so ephemeral spatial focus remains strictly outside Git-tracked `SOP.md` procedural contracts.
- **Verification (`tests/test_sop_cli.py`, `tests/test_architecture.py`)**: Added regression coverage for intent noise rejection and `init-run` -> `update-run` -> `validate-graph` roundtrips (**40 unit tests passing**, `sop-md sanitize` CLEAN).

---

<a id="v039"></a>
## `v0.3.9` (2026-12-08) — Deep Protocol Audit, Packaging Self-Consistency & Cross-Channel Release Guards

### 1. Deep Audit Findings
A full post-`v0.3.8` repository, sdist/wheel, runtime, and distribution audit identified six kernel/tooling defects and multi-channel alignment gaps:
1. **Diamond `extends:` Overwrite**: `load_workspace()` copied `seen` per recursive branch, causing diamond graphs (`A -> [B, C] -> D`) to reload `D` and clobber `B`'s overrides; `activate` also guessed `mp.parent.parent / "runs"` instead of reading declared `runs_dirs`.
2. **Numbered `Field Notes` Regex Miss**: `^##\s+Field Notes` in `parser.py`, `engine.py`, and `validator.py` missed numbered headings like `## 4. Field Notes (...)` in official examples.
3. **Python 3.11+ Loose ISO Dates**: `date.fromisoformat()` accepted `YYYYMMDD` inputs into `trails.log` that failed downstream strict `YYYY-MM-DD` linting and decay evaluation.
4. **Sanitizer & Schema Edge Cases**: `sanitize` missed `.env`/`.toml`/dotfile secrets and silently skipped non-UTF-8 files; `init-run` emitted empty `artifacts:` (`null`) violating `sop-run.schema.json`; two standalone examples failed `validate-graph`.
5. **PyPI sdist & Rendering Gaps**: Without `MANIFEST.in`, unpacked `sdist` tarballs failed 8/32 tests; `pyproject.toml` triggered `setuptools` PEP 639 deprecation warnings (deadline 2027-02-18); 27 relative `./` links and raw LaTeX rendered broken on PyPI.
6. **Residual Legacy Names & Multi-Channel Drift**: `skills/sop-runner/SKILL.md` and CLI help still referenced deleted `sop_cli.py`, and distribution manifests risked drifting out of sync without automated version-lock checks.

### 2. Fixes & Automated Consistency Guards
- Fixed all six kernel/sanitizer/example defects, added `templates/trails.log`, updated `action.yml` for cross-platform `python3`/`python` detection, and enabled Level-0 `SOP.md` support in `backprop` and the Claude Code `PreToolUse` hook.
- Migrated `pyproject.toml` to PEP 639 (`setuptools>=77.0.0`, `requires-python = ">=3.9"`), added `MANIFEST.in` so unpacked `sdist` archives pass the full test suite, and converted `README.md` links to PyPI-safe absolute GitHub URLs.
- Added automated cross-file version-lock & legacy-name guards in `tests/test_architecture.py`, expanded CI across Python `3.9`–`3.13` plus all four official examples, and added tag-version + isolated sdist/wheel smoke gates to `publish-pypi.yml`.

---

<a id="v038"></a>
## `v0.3.8` (2026-12-08) — Microkernel Core/Interface Split (`sop_md/core/` + `cli.py` + `mcp.py`) & Minimalist Repository Layout

### 1. Structural Drivers
By `v0.3.7`, `scripts/sop_cli.py` had grown to 2,908 lines coupling core protocol logic (YAML parsing, inheritance graph, trails decay, static verification) directly with stdio MCP transport state, while the repository root mixed legacy `scripts/`, auxiliary docs, and host integrations.

### 2. Architectural Changes & Verification
- **Strict Kernel vs. Host Interface Separation**: Split the monolith into `sop_md/core/` (`constants.py`, `parser.py`, `workspace.py`, `trails.py`, `validator.py`, `engine.py`) plus two flat protocol entrypoints (`sop_md/cli.py`, `sop_md/mcp.py`), decoupling `resolve_workspace_with_source()` from MCP globals via a pure `fallback_roots` parameter and `compact_json_mode()` context manager.
- **Single Entrypoint & Minimal Root**: Removed the duplicate `scripts/` directory, switched `pyproject.toml`, `action.yml`, GitHub Actions CI, and `integrations/claude-code/check_routing_gate.py` to `python3 -m sop_md` / `sop-md`, moved 5 auxiliary Markdown documents into `docs/` while keeping ecosystem-required root anchors (`README.md`, `SPEC.md`, `LICENSE`, `CITATION.cff`, `pyproject.toml`, `action.yml`, `server.json`, `llms.txt`, `skills/`), and added root `.gitignore` hygiene rules (`/trails.log`, `/runs/`, `/sop-workspace.yaml`, `*.sop.lock`).
- **Automated Boundary & Link Guards (`tests/test_architecture.py`)**: Enforced AST-level zero-adapter imports inside `sop_md/core/` and zero broken relative Markdown links across all root/docs files (**29 unit tests passing**; clean wheel install verified from `cwd="/"`).

---

<a id="v037"></a>
## `v0.3.7` (2026-12-08) — Cold-Start MCP Initialization Audit: Bidirectional `roots/list`, Cross-Chat Isolation & Zero-Error Bootstrap Catalog

### 1. Empirical Findings from Post-Restart Cold-Start MCP Audit
Inspecting a freshly restarted stdio MCP server in a new desktop chat exposed three structural initialization defects that directly affect cold-start reliability:
1. **One-Way MCP `roots` Assumption**: `v0.3.6` only checked non-standard `params.roots` on `initialize` / `notifications/roots/list_changed`. Per MCP `2024-11-05`, compliant clients advertise `capabilities.roots` during `initialize` and expect the **server** to send a `roots/list` request after `notifications/initialized` (and on `notifications/roots/list_changed`). Moreover, client JSON-RPC responses (lacking `method`) previously triggered `-32600` errors.
2. **`SOP_WORKSPACE` Preemption & Cross-Chat Bleed**: File-path `SOP_WORKSPACE` values short-circuited `resolve_workspace_arg()` before searching `cwd` or MCP `roots`, overriding local project workspaces. Separately, `_remember_mcp_workspace()` wrote explicit per-call `workspace` arguments into process-global `_MCP_SESSION_ROOTS`, risking silent cross-project bleed when a single MCP daemon serves multiple conversations.
3. **Bootstrap Probe Treated as Error (`ok: false`)**: Documented catalog probes (`sop_activate(query="*")`) shared the miss error branch (`exit_code = 1`, `isError: true`), making clean startup health checks surface as tool errors in MCP clients.

### 2. Kernel Upgrades & Verification
- **Compliant Bidirectional `roots/list` + Atomic Replacement**: Added server-initiated `roots/list` polling upon `notifications/initialized` and `notifications/roots/list_changed` (matching active NDJSON / Content-Length framing), silent JSON-RPC response handling, and atomic replacement of `_MCP_SESSION_ROOTS` on workspace switch.
- **Deterministic Resolution Precedence & Zero Cross-Call Mutation**: Removed `_remember_mcp_workspace()` mutation and enforced strict local-to-global fallback (`explicit -> cwd -> mcp_roots -> env:SOP_WORKSPACE`), exposing `workspace_source` in `activate` / `smell` / `validate-graph` JSON responses.
- **First-Class Startup Catalog (`mode: "catalog"`)**: Made `query` optional in `sop_activate` (default `"*"`), returning `ok: true` with `server_version`, `workspace_source`, `counts`, `available_masters`, all active `unfinished_runs` (skipping `runs/archive/`), `routing_guardrails`, and `warnings`.
- **Cross-Platform & Conformance Suite (`tests/test_sop_cli.py`)**: Added 3 end-to-end tests covering live subprocess bidirectional `roots/list` + `list_changed` replacement, 4-tier workspace precedence + cross-call isolation, and catalog bootstrap output (plus Windows `file://` drive-letter URI handling; **25 unit tests passing** in ~0.7s).

---

<a id="v036"></a>
## `v0.3.6` (2026-12-07) — Real-Session Telemetry Audit, Scoped Activation, Dual-Frame MCP Hardening & 16-Thread Barrier Monkey Tests

### 1. Empirical Findings from Live MCP Agent Sessions & Adversarial Monkey Testing
1. **GUI MCP Host `/` Working Directory Trap**: Desktop IDE/GUI hosts spawn stdio MCP subprocesses with `cwd = "/"`, causing omitted `workspace` arguments (`default: "."`) to fail upward discovery.
2. **Unscoped `trails.log` Context Expansion in `activate`**: Multi-project hubs with 30+ cross-channel routing entries appended all verbose `latest` notes to unrelated single-domain SOP activations, inflating MCP payloads past host inline-display thresholds.
3. **Phrase-Containment Blind Spot & Blind `[MISS]` Errors**: Strict `trigger in query` substring checks missed multi-word rephrasings sharing core tokens (e.g., `"store review"` vs. `"check store comments"`) and CJK natural-language queries, while `[MISS]` responses omitted the workspace's `available_masters` catalog.
4. **Parser, Concurrency & Transport Chaos Traps**: Adversarial monkey testing surfaced `split(":", 1)` truncation on unquoted `sop://` map keys, malformed MCP argument types (`limit: "all"`) terminating the daemon, `contextlib.redirect_stdout` thread races under `threading.Barrier(16)`, and prefix-substring false deduplication (`Pattern-1` vs. `Pattern-10`) in `backprop`.

### 2. Kernel Upgrades & Verification
- **Workspace Recovery & Level-0 Standalone Support**: Added MCP `initialize` `roots` (`file://`) extraction, session workspace memory, `SOP_WORKSPACE` env fallback, `expanduser()`, and zero-config synthesis for standalone Level-0 `SOP.md` repositories.
- **Scoped Routing + Compact MCP Serialization**: Added optional `targets:` frontmatter, `O(N)` token-boundary target matching (preventing short slugs like `hn` from false-matching inside `"technology"`), compact `routing_guardrails`, and single-pass compact JSON in MCP responses (cutting multi-project hub activation payloads by **58%** and **216 -> 1 line** at **~3.4 ms** average latency).
- **Hybrid Intent Scorer + `available_masters` + `sop_backprop`**: Added word-token + CJK 2-gram scoring, self-healing `[MISS]` catalogs, `initialize.instructions`, updated `SKILL.md` to MCP-first routing, and exposed locked atomic `sop_backprop` as the 5th MCP tool.
- **Transport & Concurrency Torture Suite (`tests/test_sop_cli.py`)**: Added dual `NDJSON` + `Content-Length` binary stdio framing, JSON-RPC 2.0 batch support, cycle-safe filesystem traversal with a 10 MB cap, and 6 new conformance/chaos tests (22 unit tests total, all passing).

---

<a id="v035"></a>
## `v0.3.5` (2026-12-07) — Official MCP Registry Packaging (`server.json` & PyPI Ownership Marker)

- Added root `server.json` (`io.github.hooosberg/sop-md`, `registryType: "pypi"`, `runtimeHint: "uvx"`, positional argument `mcp`), live-validated against `https://registry.modelcontextprotocol.io` via `mcp-publisher validate`.
- Added the `<!-- mcp-name: io.github.hooosberg/sop-md -->` PyPI ownership verification marker to `README.md` and added `"mcp"` to PyPI package keywords.

---

<a id="v034"></a>
## `v0.3.4` (2026-12-07) — Adversarial Standard Audit Remediation: Security, MIT Unification, `--json`, Stdio MCP & Hooks

### 1. Findings from Cold-Start External Standards Audit
Conducted an adversarial, GitHub-only review modeled after MCP / `SKILL.md` / OSPO engineering gates, surfacing seven concrete defects:
1. **Composite Action Script Injection (`action.yml`)**: Direct `${{ inputs.* }}` interpolation inside `bash` `run:` blocks created a CWE-78 injection vector.
2. **License Metadata Friction (`NOASSERTION`)**: Missing root `LICENSE` file and truncated dual-license summaries prevented automated SPDX detection and left `tests/` unenumerated.
3. **Cross-File Chronology Ordering Bug (`evaluate_trails`)**: Online single-pass score resets allowed an older `x` entry read later (e.g., across merged parent/child `trails.log` files) to deduct `-2.5` after a newer `+` recovery.
4. **`trail` Initialization Race & `run.yaml` Parser Mismatch**: Non-atomic header creation risked TOCTOU truncation under concurrent writes; `init-run` emitted nested `units:` maps that `parse_yaml_block()` could not read back; `staged_for_signoff` runs were omitted from active auto-resume.
5. **Machine Interoperability Gap**: CLI subcommands emitted prose-only output with no `--json` mode, no MCP server interface, and no concrete Claude Code hook template for deterministic `x` veto enforcement.
6. **CI Verification Gaps**: CI checked only JSON syntax (`json.tool`) rather than validating examples against Draft 2020-12 JSON Schemas, lacked `schema/sop-run.schema.json`, and tested only Linux + Python 3.11 despite claiming `>=3.8`.
7. **Editorial & Terminology Drift**: `SPEC.md` skipped `### 6.1` numbering and retained biological metaphors inconsistent with the pragmatic engineering tone of `README.md`.

### 2. Adjustments & Verification
- **Security & Licensing**: Migrated `action.yml` to `env:`-isolated variables; unified the repository under a standard root MIT `LICENSE`; hardened `cmd_trail` with `O_CREAT | O_EXCL` header init + `fcntl.flock`; expanded `sanitize` token patterns.
- **Kernel & Machine Interfaces**: Added pre-replay `(date, seq)` sorting in `evaluate_trails()`, nested `units:` map parsing + `schema/sop-run.schema.json` + active `run.yaml` validation, `--json` across all core commands, a zero-dependency `sop-md mcp` stdio JSON-RPC 2.0 server, and `integrations/claude-code/check_routing_gate.py`.
- **Verification**: Expanded conformance suite to **16 zero-dependency `unittest` tests + 3 Draft 2020-12 `jsonschema` conformance suites** (all passing locally and wired into a Python 3.10/3.11/3.12 + Linux/macOS/Windows CI matrix); `sop-md sanitize` verified `CLEAN`.

---

<a id="v033"></a>
## `v0.3.3` (2026-12-07) — Usage-Driven Kernel Slimming, Chronology Bug Fixes & Monkey Fuzz Suite

### 1. Empirical Findings from Real-World Usage & CLI Invocation Audit
Reviewing multi-day operational usage across multi-workspace directories surfaced five mismatches between early theoretical assumptions and day-to-day agent behavior:
1. **Incomplete Thin-Anchor Inheritance (`extends:`)**: Minimal child workspaces that only declared `extends:` ("Thin Anchors") inherited `env`, `mounts`, `registry`, and `trails.log`, but `load_workspace()` omitted parent `masters`, causing `activate` to miss inherited workflows and `trail` to create fragmented child `trails.log` files instead of appending to the inherited hub log. Meanwhile, `schema/sop-workspace.schema.json` marked `masters` as unconditionally required, rejecting Thin Anchor files, and `load_workspace()` silently ignored broken `extends:` target paths or scalar `extends:` strings.
2. **CLI Directory Friction & Full-Tree Scan Overhead**: Workspace subcommands failed when passed a directory path (`.`) instead of an explicit `.yaml` filename. Worse, `cmd_activate` executed an unbounded `ws_dir.rglob("*")` traversal solely to compute a `% bytes filtered` display statistic—creating severe I/O stalls if a Thin Anchor sat above large source/build trees—while printing unbounded `[ACTIVE]` trail lists that inflated prompt context.
3. **Ceremonial Frontmatter Boilerplate**: Cross-cutting guardrail/policy Sub-SOPs (which enforce invariants rather than transforming named data artifacts) were forced to declare mandatory `inputs` and `outputs` arrays, and single-session Master SOPs were forced to declare `state_file`. Authors worked around this by inventing placeholder slot names that no runtime consumed.
4. **`backprop` Section-Placement Bug & `[ENV-SSOT]` URL False Positives**: `cmd_backprop` appended bullets blindly to EOF rather than inside `## Field Notes` (causing `extract_field_notes()` to miss notes whenever another heading followed `## Field Notes`). `[ENV-SSOT]` flagged short domain/handle constants whenever they appeared inside normal `https://` URLs.
5. **Routing State-Machine & Parser Edge Defects (Caught via Monkey / Property Testing)**:
   - **Post-Veto Score Deadlock (`x -> +`)**: When a hard-inhibited target (`x`, weight `-2.5`, half-life `150d`) was later explicitly recovered with a verified `+` entry (`+1.0`), `x` cleared its boolean veto check, **but its `-2.5` residual score remained in the cumulative sum (`-2.5 + 1.0 = -1.5 <= -0.15`)**, trapping the recovered target inside `[INHIBITED]` ("recent negative friction") for up to 108 days unless multiple artificial `+` entries were logged.
   - **Same-Day Transition Ambiguity**: Date-only comparisons (`YYYY-MM-DD`) could not distinguish chronological order among multiple transitions (`x -> +`, `+ -> x`, `~ -> +`) logged on the same calendar day, nor did an early `+` recovery clear an unexpired `~ until:` / `req:` cooldown gate.
   - **Calendar & Encoding Fragility**: Impossible calendar dates in `until:` tokens (e.g., `until:2026-02-30`) or CLI `--today`/`--until` flags raised unhandled `ValueError` tracebacks; UTF-8 BOM headers, tab indentation, `#` characters inside quoted strings or `|` literal blocks, and non-UTF-8 files lacked defensive handling.

### 2. Code & Schema Adjustments
- **`scripts/sop_cli.py`**:
  - Propagated inherited `masters` across `extends:` (supporting both string and list syntax), surfaced missing `extends:` targets as validation errors, and routed `trail` writes from Thin Anchor workspaces to the inherited hub `trails.log` by default (`--local` opts into a child-local log).
  - Enabled automatic upward `sop-workspace.yaml` discovery from directories or `.` across workspace commands (and both 3-arg and 4-arg `trail` invocations).
  - Removed `ws_dir.rglob("*")` from `cmd_activate`; surfaced referenced `@mount` paths directly and capped routine `[ACTIVE]` display in `activate` to top 10 (`--all-trails` for full output) while keeping all `[INHIBITED]`, `[COOLDOWN]`, `[PRECONDITION GATE]`, and latest `!` incident warnings visible. Added `--target` and `--limit` filters to `smell`, and fixed `--unit` filtering across arbitrary `sop://<namespace>/...` URIs.
  - Made `inputs`/`outputs` optional on guardrail `kind: sub` files and `state_file` optional on single-session `kind: master` files; exempted `https://` URLs and short strings (`< 16` chars) from `[ENV-SSOT]` warnings; fixed `cmd_backprop` to insert bullets directly inside `## Field Notes`.
  - Tracked `(date, sequence_index)` chronology in `evaluate_trails()`, cleared pre-recovery negative veto debt and superseded cooldown/precondition gates upon a newer verified `+`, surfaced latest `!` incidents explicitly, and hardened YAML/file/date parsing against malformed inputs.
- **`schema/sop-workspace.schema.json`, `schema/sop-frontmatter.schema.json` & `SPEC.md`**: Aligned JSON Schemas and RFC 2119 field requirements with Thin Anchor workspaces (`anyOf: [masters, extends]`) and optional guardrail/single-session fields.

### 3. Verification & Monkey Testing (`tests/test_sop_cli.py`)
Added a zero-dependency `unittest` suite (`python3 -m unittest discover -s tests -v`, wired into GitHub Actions CI & PyPI publish workflow):
- **500-round seeded YAML & Frontmatter fuzzing** (random mixes of tabs, CRLF, UTF-8 BOM, nested quotes, `#`, colons, brackets, CJK, and control characters): `0` unhandled exceptions.
- **500-line malformed `trails.log` + raw invalid UTF-8 byte injection (`0xff 0xfe 0x80`) + filesystem traps** (`*.sop.md` directories, 0-byte files, missing trailing newlines on `O_APPEND` writes): `0` crashes, `0` schema lint drift after atomic writes.
- **300-history randomized state-machine property test**: Verified strict single-bucket partitioning, final-`x` inhibition invariant, and immediate same-day `x -> +` recovery invariant across random multi-month event streams.

---

<a id="v032"></a>
## `v0.3.2` (2026-12-07) — Ecosystem Packaging, Archival Anchors & Documentation Rigor Audit

- **Context & Audit**: Conducted a full technical claim audit comparing documentation against `scripts/sop_cli.py` line by line. Removed non-reproducible preliminary local sandbox percentage claims and academic jargon inflation so public documentation states only verifiable mechanics, threat boundaries (`trails.log` prompt-injection surface, regex scope of `sanitize`, strict YAML subset limits), and ongoing benchmark work.
- **Distribution & Archival**: Published zero-dependency `sop-md` package to PyPI via OIDC Trusted Publishing, published `action.yml` to GitHub Marketplace, archived source snapshot on Software Heritage, and switched badges/metadata to the CERN Zenodo Concept DOI (`10.5281/zenodo.24857581`).

---

<a id="v031"></a>
## `v0.3.1` (2026-12-05) — Atomic `trails.log` Appends, `req:` Precondition Gates & Format Linting

- **Empirical Finding**: Manual string edits to `trails.log` across concurrent agent sessions introduced blank lines, ISO timestamp variants, redundant `target:` prefixes, and extra `|` delimiters; date-only cooldowns (`until:YYYY-MM-DD`) could not express non-time readiness gates (such as repository age or review prerequisites).
- **Adjustments**: Upgraded `sop_cli.py trail` to single-syscall `O_APPEND` writes with automatic newline/pipe sanitization, `--until`, and repeatable `--req <cond>` flags; added `[PRECONDITION GATE]` routing output and non-blocking `[TRAIL-LINT]` checks in `smell` and `validate-graph`.

---

<a id="v030"></a>
## `v0.3.0` (2026-12-05) — Workspace Inheritance (`extends:`) & 5-Symbol Time-Decaying `trails.log`

- **Empirical Finding**: Duplicating shared `registry` paths across sibling sub-projects created maintenance drift, while storing mutable endpoint health weights inside static `.sop.md` YAML files polluted Git history.
- **Adjustments**: Added `extends:` workspace hub inheritance with cycle detection, decoupled dynamic endpoint outcomes into append-only `trails.log` (`+`, `-`, `x`, `~`, `!`) evaluated with read-time exponential half-life decay, and added `trail` / `smell` commands.
