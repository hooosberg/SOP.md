# SOP.md (`v0.3.2`)

[![PyPI](https://img.shields.io/pypi/v/sop-md.svg)](https://pypi.org/project/sop-md/) [![Spec Validation CI](https://github.com/hooosberg/SOP.md/actions/workflows/validate.yml/badge.svg)](https://github.com/hooosberg/SOP.md/actions/workflows/validate.yml) [![GitHub Marketplace](https://img.shields.io/badge/Marketplace-SOP.md%20Validator-blue.svg)](https://github.com/marketplace/actions/sop-md-validator-sanitizer) [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24857581.svg)](https://doi.org/10.5281/zenodo.24857581) [![SWH](https://archive.softwareheritage.org/badge/origin/https://github.com/hooosberg/SOP.md/)](https://archive.softwareheritage.org/browse/origin/directory/?origin_url=https://github.com/hooosberg/SOP.md) [![Spec: CC BY 4.0](https://img.shields.io/badge/Spec-CC%20BY%204.0-555555.svg)](./LICENSE-SPEC) [![Code: Apache 2.0](https://img.shields.io/badge/Code-Apache%202.0-555555.svg)](./LICENSE-CODE)

**A Plain-Text Workflow Contract and Bounded Routing Specification for Multi-Step AI Agent Operations**

[**English**](./README.md) · [**简体中文**](./README.zh-CN.md) · [**Specification (RFC 2119)**](./SPEC.md) · [**Frontmatter Schema**](./schema/sop-frontmatter.schema.json) · [**Workspace Schema**](./schema/sop-workspace.schema.json) · [**Governance Charter**](./SAFETY_AND_COMPLIANCE.md) · [**Agent Index (`llms.txt`)**](./llms.txt) · [**Changelog**](./CHANGELOG.md)

---

## Why `SOP.md`?

Modern AI agent tooling standardizes **tool interfaces** (`MCP`), **stateless atomic capabilities** (`SKILL.md`), and **single-repository coding rules** (`AGENTS.md` / `CLAUDE.md`).

However, when solo operators or small engineering teams run **multi-step, cross-session, and cross-project workflows**—such as release governance, financial reconciliation, compliance checks, or multi-channel publishing—failures routinely happen in the gaps between those layers:
- Upstream outputs and downstream step inputs silently drift out of sync across scattered Markdown notes;
- Irreversible actions lack explicit, auditable human pause points (`human_signoff`);
- Session handoffs across days or different AI clients lose track of intermediate artifacts and blockers;
- External endpoints hit rate limits, maintenance windows, or permanent deprecation, causing stateless agents either to retry broken targets blindly or to pollute static procedure files with ad-hoc status edits.

`SOP.md` (`v0.3.2`) addresses this operational layer using **Git-native plain text (Markdown + a strict YAML subset)** paired with a **zero-dependency Python 3.8+ standard-library CLI (`sop-md`)**:

1. **Statically Verifiable Workflow Contracts & Resume State**: Composable `master` and reusable `sub` procedures declare explicit `inputs -> gate -> outputs` contracts (with optional `bind:` slot mapping), workspace constants and logical directory `@mounts` (`sop-workspace.yaml`), and compact cross-session run state (`runs/<run_id>/run.yaml`). Contracts and dataflow wiring verify locally or in CI with zero LLM tokens.
2. **Append-Only Time-Decaying Routing Log (`trails.log`)**: Empirical endpoint outcomes are appended as single lines (`+`, `-`, `x`, `~`, `!`) and evaluated at read time via exponential half-life decay—preserving hard vetoes (`x`) and cooldown/precondition gates (`~ until:` / `req:`) without mutating static `.sop.md` files.

```mermaid
flowchart LR
    WS["sop-workspace.yaml<br/>env · @mounts · registry · extends"] --> M["Master SOP (*.sop.md)<br/>ordered units + bind:"]
    M --> S["Shared / Local Sub-SOPs<br/>inputs -> gate -> outputs"]
    S <--> RUN["runs/&lt;run_id&gt;/run.yaml<br/>resumable stage · artifacts · blockers"]
    TR["trails.log (append-only)<br/>+ / - / x / ~ / ! half-life routing"] -. "read-time target check" .-> S
```

---

## 1. Position in the Agent Tooling Stack

`SOP.md` is **not** a background workflow daemon (like Airflow or Temporal) and does **not** replace `MCP`, `SKILL.md`, or `AGENTS.md`. It sits above them as a plain-text contract and state convention that any file-capable agent or CI runner can read and validate.

| Layer / Mechanism | Primary Scope | Persistence & Routing Model | Relationship to `SOP.md` |
| :--- | :--- | :--- | :--- |
| **`MCP`** / Function Calling | Tool, API, and GUI connectivity | Stateless request/response | Defines *how* to call a tool; Sub-SOP steps invoke MCP tools as needed |
| **`SKILL.md`** (Agent Skills) | Reusable single-task capability | Stateless progressive instructions + scripts | `SOP.md` runs *via* a bridge skill ([`skills/sop-runner/SKILL.md`](./skills/sop-runner/SKILL.md)) and sequences skills across gated stages |
| **`AGENTS.md` / `CLAUDE.md`** | Single-repository rules & conventions | Always-on repo context + flat notes | `SOP.md` adds cross-project `@mounts`/`extends:`, dataflow checks, and structured `run.yaml` handoffs |
| **In-Session Orchestrators** (e.g., subagent `parallel`/`pipeline` scripts) | Intra-session concurrent fan-out | Ephemeral runtime state lost when session ends | Ideal for single-turn concurrency; `SOP.md` tracks **cross-day** pauses and `human_signoff` checkpoints |
| **CI Event Workflows** (e.g., GitHub Actions / `gh-aw`) | Cloud repository automation on Git/Cron triggers | Runner-scoped execution | `SOP.md` is local-first across mixed CLI/manual/GUI tasks, while `sop-md` runs inside CI to validate contracts |
| **`SOP.md` (`v0.3.2`)** | **Cross-session, multi-project gated procedures** | **3-file separation**: immutable `.sop.md` contracts + active `run.yaml` state + decaying `trails.log` | **Lightweight procedural contract and routing layer on plain files** |

---

## 2. Quick Start & Minimal Example

### Installation

```bash
# Option A — Run the zero-dependency CLI directly from PyPI via uvx (or `pip install sop-md`)
uvx sop-md validate-graph examples/multi-project-network/sop-workspace.yaml

# Option B — Install the agent bridge skill into supported coding agents via skills.sh
npx skills add hooosberg/SOP.md --skill sop-runner

# Option C — Manual zero-package-manager copy
# Copy skills/sop-runner/SKILL.md into your client's skill folder (e.g., .claude/skills/sop-runner/ or .agents/skills/sop-runner/)
# Optionally copy scripts/sop_cli.py anywhere on PATH (requires only Python 3.8+ stdlib)
```

### Minimal Workspace & Contract

```yaml
# sop-workspace.yaml
workspace_version: "0.3"
name: "ops-workspace-demo"
# Optional parent hub inheritance:
# extends: ["../shared-hub/sop-workspace.yaml"]
env:
  hash_algorithm: "sha256"
mounts:
  finance: "../financial-reconciliation"
  release: "../release-governance"
registry:
  shared/integrity-audit: "shared/integrity-audit.sop.md"
  shared/change-digest: "shared/change-digest.sop.md"
masters:
  - "masters/software-release.sop.md"
  - "masters/financial-close.sop.md"
trails_file: "trails.log"
```

```markdown
---
sop_version: "0.3"
id: network-financial-close
kind: master
title: Monthly Financial Close Flow
triggers: [finance, close, ledger, reconciliation]
gate: checkpoint
state_file: ../runs/{run_id}/run.yaml
inputs: [ledger_files, ledger_summary]
outputs: [integrity_receipt, run_digest_md]
units:
  - use: sop://shared/integrity-audit
    bind:
      source_manifest: ledger_files
  - use: sop://shared/change-digest
    bind:
      upstream_summary: ledger_summary
---
```

### Reference CLI Commands (`sop-md` / `scripts/sop_cli.py`)

Every command works identically via `uvx sop-md <cmd>`, `sop-md <cmd>`, or `python3 scripts/sop_cli.py <cmd>`:

```bash
# 1. Check required frontmatter fields, unit links, and RFC 2119 keywords
sop-md validate examples/

# 2. Static graph check: cycle detection, bind: input/output wiring, @mounts & env drift warnings
sop-md validate-graph examples/multi-project-network/sop-workspace.yaml

# 3. Match a Master SOP by intent, surface active run.yaml state, and print live trail status
sop-md activate examples/multi-project-network/sop-workspace.yaml --query "software release"

# 4. Inspect time-decayed endpoint status or atomically append a 1-line trail entry
sop-md smell examples/multi-project-network/sop-workspace.yaml
sop-md trail examples/multi-project-network/sop-workspace.yaml + release-mirror-a "Canary verified"
sop-md trail examples/multi-project-network/sop-workspace.yaml "~" registry-x "Rate limit" --until 2026-06-01 --req "age>=30d"

# 5. List Master SOPs affected by a shared unit or export a Mermaid topology diagram
sop-md impact examples/multi-project-network/sop-workspace.yaml shared/privacy-sanitize
sop-md graph examples/multi-project-network/sop-workspace.yaml

# 6. Lightweight pre-commit leak scan (common local home paths, token prefixes & private emails)
sop-md sanitize .
```

### Drop-In GitHub Action (`action.yml`)

Enforce contract integrity, dataflow wiring, and basic leak checks deterministically on pull requests:

```yaml
- uses: hooosberg/SOP.md@v0.3.2
  with:
    path: "."
    workspace: "sop-workspace.yaml" # optional
    sanitize: "true"
```

### Reference Examples (`examples/`)
- [`examples/multi-project-network/`](./examples/multi-project-network/) — Multi-domain workspace sharing `Sub-SOP` nodes via `bind:`, `@mounts`, `run.yaml`, and `trails.log`.
- [`examples/financial-reconciliation/`](./examples/financial-reconciliation/) — Three-way ledger reconciliation with `human_signoff` controller gate.
- [`examples/release-governance/`](./examples/release-governance/) — Build verification, canary checks, rollback invariants, and release approval.
- [`examples/information-syndication/`](./examples/information-syndication/) — Multi-endpoint staging, receipt tracking, and resource mutexes.

---

## 3. Core Mechanics

### 3.1 Workflow Contracts & Resumable State (Layer 1)

- **Workspace Index (`sop-workspace.yaml`)**: Centralizes non-secret constants (`env`), maps logical `@alias/...` references to existing directories on disk without moving files (`mounts`), registers reusable Sub-SOPs (`registry` via `sop://...`), and optionally inherits upstream workspace hubs (`extends:` with cycle detection).
- **Master & Sub Contracts (`.sop.md`)**:
  - `kind: sub` declares required `inputs`, `outputs`, `gate` (`auto` | `checkpoint` | `human_signoff`), RFC 2119 execution rules in Markdown prose, and a bounded `## Field Notes` section (`[verified: YYYY-MM]`, soft cap `<= 12` entries) so operational edge cases fixed in one project propagate to other Masters mounting that unit.
  - `kind: master` sequences an ordered `units:` pipeline. When upstream artifact names differ across domains, `bind:` remaps input slots cleanly without editing the shared Sub-SOP.
  - `sop-md validate-graph` verifies statically that every unit's required `inputs` are satisfied by Master `inputs` or preceding unit `outputs`, all promised Master `outputs` are produced, no circular references exist, and long `env` constants (`>= 8` chars) are not redundantly hardcoded in unit bodies.
- **Cross-Session State Bus (`runs/<run_id>/run.yaml`)**: Records active `sop_id`, `stage`, `status`, verified `artifacts`, and `blockers`. Completed or abandoned runs move to `runs/archive/YYYY-QN/` (skipped when building active resume context so old runs do not inflate LLM prompts).

### 3.2 Time-Decaying Endpoint Routing (`trails.log`, Layer 2)

Instead of asking agents to edit floating-point reliability weights inside static `.sop.md` files, operational outcomes are appended as single lines (`YYYY-MM-DD | <sym> | <target> | <note>`) to `trails.log` via `sop-md trail`.

*(Note: CLI subcommands `trail` and `smell` borrow an intuitive trail-evaporation metaphor; under the hood, `evaluate_trails()` is a deterministic time-decayed reputation score over an append-only log.)*

At read time, each event contributes `s_i * 2^(-(t - t_i) / H_i)` using the following heuristic defaults in the reference CLI:

| Symbol | Meaning | Default Weight (`s_i`) | Half-Life (`H_i`) | Read-Time Routing Behavior (`sop-md smell`) |
| :---: | :--- | :---: | :---: | :--- |
| **`+`** | Clean execution | `+1.0` | `30 d` | Reinforces active targets; if idle `>= 90d` and `\|score\| < 0.15`, fades to `regrown grass` |
| **`-`** | Mild operational friction | `-0.6` | `45 d` | Suppressed while `score <= -0.15`; recovers naturally once decayed below threshold |
| **`x`** | Hard inhibition (veto) | `-2.5` | `150 d` | Highest precedence: blocks automated routing unless superseded by a newer verified `+` entry; prompts human re-check after 150 days |
| **`~`** | Cooldown / precondition (`until:YYYY-MM-DD`, `req:<cond>`) | `0.0` (gate) | Date / condition | Pauses target while `today <= until` without erasing `+` history; surfaces `[PRECONDITION GATE]` after expiry if `req:` remains unverified |
| **`!`** | Transient blip (e.g., single 502/timeout) | `0.0` | Audit only | Logged for visibility with zero weight penalty |

Evaluation follows strict deterministic precedence: **`x` (Hard Inhibit) > `~` (Active Cooldown) > `req:` (Unverified Precondition) > Friction (`score <= -0.15`) > Faded / Regrown (`|score| < 0.15` and `>= 90d` idle) > Active / Neutral**.

### 3.3 Progressive Adoption & Bounded Growth

You do not need the full graph upfront:
- **Level 0 (Single Procedure)**: One `SOP.md` + one `run.yaml`. No workspace config or `trails.log`.
- **Level 1 (Multi-Project Workspace)**: Add `sop-workspace.yaml` (and optional `extends:`) when sharing guardrails across folders.
- **Level 2 (Adaptive Target Routing)**: Append 1-line `trails.log` footprints when external endpoints rate-limit, degrade, or lock.

To keep files bounded over months of use without background compaction daemons:
- **Information Lifespan Split**: Permanent rules stay in `.sop.md` bodies; durable gotchas go to `## Field Notes` (`<= 12` entries/unit); per-batch progress stays in `run.yaml` (archived under `runs/archive/`); volatile endpoint status goes to `trails.log`.
- **Read-Only Compaction Hints**: `trails.log` carries a header compaction policy (`150`-entry soft cap). Once exceeded (or when `>= 10` finished runs accumulate in hot `runs/`), `sop-md` prints a non-destructive `[Compaction Hint]` reminding the operator or agent to archive stale lines while preserving active `x` vetoes.

---

## 4. Client Integration: Soft Guidance vs. Deterministic Enforcement

Because `SOP.md` relies only on UTF-8 Markdown/YAML and Python 3.8+ stdlib, it requires no proprietary SDK. However, engineering deployments should distinguish clearly between **advisory agent triggers** and **deterministic enforcement**:

1. **Deterministic Enforcement (Recommended for Teams & CI)**:
   - Run `sop-md validate`, `validate-graph`, and `sanitize` inside **GitHub Actions** (`action.yml`), **Git pre-commit hooks**, or **client lifecycle hooks** (such as Claude Code `PreToolUse` / `Stop` hooks) so contract checks and `trails.log` schema linting execute deterministically regardless of model behavior.
   - In custom agent loops, run `sop-md activate --query "..."` as a deterministic pre-prompt step to inject active `run.yaml` state and `smell` routing status.
2. **Advisory Skill Trigger (Zero Overhead on Trivial Prompts)**:
   - For interactive coding agents supporting the `SKILL.md` convention (**Google Antigravity**, **Claude Code**, **OpenAI Codex CLI**, **Gemini CLI**, **Cursor**, **OpenCode**, **Zed**, **Windsurf**, **Cline**, etc.), mount [`skills/sop-runner/SKILL.md`](./skills/sop-runner/SKILL.md) and add a short conditional instruction to `AGENTS.md` / `CLAUDE.md` so the agent only loads SOPs on multi-step or resumable tasks:

```markdown
<!-- Optional advisory trigger for AGENTS.md / CLAUDE.md -->
- Load `sop-runner` when executing multi-step operational workflows (releases, reconciliation,
  audits, publishing), resuming `runs/*/run.yaml`, or touching external targets tracked in `trails.log`.
- Skip SOP lookups on trivial one-off coding questions or single-file edits.
```

> **Verification Status**: End-to-end agent execution and automated CI checks are actively tested in **Google Antigravity** and **GitHub Actions (headless Python 3)**. Support for other `SKILL.md`-compatible coding clients is plain-text and CLI protocol compatibility rather than vendor-specific runtime integration.

---

## 5. Validation Status & Ongoing Evaluation

`SOP.md` (`v0.3.2`) is actively dogfooded across the author's multi-project release, syndication, and operational auditing workflows; early internal sandbox iterations directly informed `bind:` slot decoupling and the separation of `-` (temporary friction) from `x` (hard veto).

**Reproducible Benchmarks (In Progress)**: Standardized, publicly reproducible evaluation harnesses—covering open task corpora, fair baselines against `AGENTS.md + Skills`, multi-model variance tracking, and longitudinal telemetry—are currently being built and statistically compiled. Until the full benchmark scripts and raw datasets are published in this repository, we intentionally refrain from claiming generalized percentage savings.

---

## 6. Scope, Security Model & Known Limitations

- **Target Sweet Spot & Project Maturity**: `SOP.md` is built for solo developers and small teams coordinating stateful, human-gated workflows across local repositories. It is currently a **single-author living draft (`v0.3.x`) with one reference Python implementation**, not a multi-vendor consortium standard. Independent implementations (e.g., TypeScript/Rust) and conformance test suites are welcome.
- **Strict YAML Subset Parser**: To stay 100% dependency-free on Python stdlib, `scripts/sop_cli.py` uses a lightweight indentation-based YAML subset parser tailored to `SOP.md` frontmatter and workspace files. It does **not** support full YAML 1.2 features (anchors, arbitrary deep nesting, complex block scalars, or multi-document streams) and does not execute JSON Schema validation directly. Use [`schema/sop-frontmatter.schema.json`](./schema/sop-frontmatter.schema.json) and [`schema/sop-workspace.schema.json`](./schema/sop-workspace.schema.json) with standard validators (e.g., `check-jsonschema`) when strict schema conformance is required.
- **Local Trust Boundary & `trails.log` Poisoning Risks**: `trails.log` and `Field Notes` assume a trusted local workspace reviewed via Git diffs. If an agent ingests **untrusted external content** (e.g., scraping third-party web pages), prompt injection could attempt to forge an `x` veto against a valid endpoint or a `+` trail toward an untrusted target. Agents MUST NOT write permanent `x` vetoes without `human_signoff`, and automated PR pipelines should review `trails.log` diffs as code.
- **Lightweight Leak Check (`sanitize` != Secret Firewall)**: `sop-md sanitize` runs fast regex checks for common personal home paths (`/Users/...`, `/home/...`, `C:\Users\...`), well-known token prefixes (`sk-`, `ghp_`, `AKIA`, PEM headers), and non-example emails. It is a **pre-commit hygiene check** against accidental SOP leaks, **not** a replacement for dedicated secret scanners such as `gitleaks` or `trufflehog`.
- **Two-Tier Dataflow Scope**: `validate-graph` detects circular dependencies across arbitrary `extends:` and `Master -> Master` references, while sequential `bind:` input/output dataflow verification and `activate` expansion target the standard two-tier `Master -> Sub-SOP` composition model.

---

## 7. Standards Referenced, Citation & License

### Normative & Ecosystem References
- **IETF RFC 2119** — Bradner, S. (1997). *Key words for use in RFCs to Indicate Requirement Levels.*
- **JSON Schema Draft 2020-12** — Wright, A., Andrews, H., Hutton, B., & Dennis, G. (2022).
- **Model Context Protocol (`MCP`)** & **Agent Skills (`SKILL.md` / `AGENTS.md`)** — Complementary tool and atomic skill layers.

### Citation

```bibtex
@software{hooosberg2026sopmd,
  author       = {Hooosberg},
  title        = {SOP.md: A Plain-Text Workflow Contract and Bounded Routing Specification for Multi-Step AI Agent Operations},
  version      = {0.3.2},
  year         = {2026},
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.24857581},
  url          = {https://github.com/hooosberg/SOP.md}
}
```

### Links
- **PyPI Package (`sop-md`)**: https://pypi.org/project/sop-md/
- **GitHub Marketplace Action**: https://github.com/marketplace/actions/sop-md-validator-sanitizer
- **Agent Skills Registry (`skills.sh`)**: https://skills.sh/hooosberg/sop.md/sop-runner
- **Overview & Documentation**: https://hooosberg.com/sop/
- **Archival DOI (Zenodo Concept DOI)**: https://doi.org/10.5281/zenodo.24857581
- **Source Archive (Software Heritage)**: https://archive.softwareheritage.org/browse/origin/directory/?origin_url=https://github.com/hooosberg/SOP.md
- **Curated Index**: Listed in [`TeleAI-UAGI/Awesome-Agent-Memory`](https://github.com/TeleAI-UAGI/Awesome-Agent-Memory)
- **Browser Execution Pairing**: [`AgentLimb`](https://github.com/hooosberg/AgentLimb) (local Chrome MCP bridge)

### License
- **Specification, Schemas, Templates & Examples**: [CC BY 4.0](./LICENSE-SPEC) (Originated by [@hooosberg](https://hooosberg.com)).
- **Reference CLI, Agent Skill & GitHub Action (`scripts/`, `skills/`, `action.yml`, PyPI `sop-md`)**: [Apache License 2.0](./LICENSE-CODE).
