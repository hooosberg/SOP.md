# SOP.md (`v0.3.2`)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24857581.svg)](https://doi.org/10.5281/zenodo.24857581) [![SWH](https://archive.softwareheritage.org/badge/origin/https://github.com/hooosberg/SOP.md/)](https://archive.softwareheritage.org/browse/origin/directory/?origin_url=https://github.com/hooosberg/SOP.md) [![PyPI](https://img.shields.io/pypi/v/sop-md.svg)](https://pypi.org/project/sop-md/) [![GitHub Marketplace](https://img.shields.io/badge/Marketplace-SOP.md%20Validator-blue.svg)](https://github.com/marketplace/actions/sop-md-validator-sanitizer) [![Spec Validation CI](https://github.com/hooosberg/SOP.md/actions/workflows/validate.yml/badge.svg)](https://github.com/hooosberg/SOP.md/actions/workflows/validate.yml) [![Spec: CC BY 4.0](https://img.shields.io/badge/Spec-CC%20BY%204.0-555555.svg)](./LICENSE-SPEC) [![Code: Apache 2.0](https://img.shields.io/badge/Code-Apache%202.0-555555.svg)](./LICENSE-CODE)

**An Open, Plain-Text Specification for Stateful Information Flows, Procedural Memory Graphs, and Stigmergic Routing Across AI Agents**

[**Technical Whitepaper**](https://hooosberg.com/sop/) · [**English**](./README.md) · [**简体中文**](./README.zh-CN.md) · [**Specification (RFC 2119)**](./SPEC.md) · [**Frontmatter Schema**](./schema/sop-frontmatter.schema.json) · [**Workspace Schema**](./schema/sop-workspace.schema.json) · [**Governance Charter**](./SAFETY_AND_COMPLIANCE.md) · [**Agent Index (`llms.txt`)**](./llms.txt) · [**Changelog**](./CHANGELOG.md)

| Archival, Distribution & Indexing | Verified Anchors |
| :--- | :--- |
| **Permanent Archival** | [**CERN Zenodo Concept DOI**](https://doi.org/10.5281/zenodo.24857581) (`10.5281/zenodo.24857581`, always resolves to latest release · OpenAIRE indexed) · [**Software Heritage (UNESCO / INRIA)**](https://archive.softwareheritage.org/browse/origin/directory/?origin_url=https://github.com/hooosberg/SOP.md) (ISO/IEC 18670 SWHID) |
| **Official Distribution** | [**PyPI `sop-md`**](https://pypi.org/project/sop-md/) (OIDC Trusted Publishing · zero dependencies) · [**GitHub Marketplace Action**](https://github.com/marketplace/actions/sop-md-validator-sanitizer) (*AI Assisted* & *Code quality*) · [**Agent Skills Registry (`skills.sh`)**](https://skills.sh/hooosberg/sop.md/sop-runner) |
| **Curated Indexing & Features** | Indexed in [**TeleAI-UAGI / Bloo-Mind AI `Awesome-Agent-Memory`**](https://github.com/TeleAI-UAGI/Awesome-Agent-Memory) *(Emerging projects — Institute of AI, China Telecom)* · Featured in [**Qiita Advent Calendar 2026**](https://qiita.com/advent-calendar/2026/ai-collabo-engineering) *(AI Collaborative Engineering Series 3, Day 7)* |

---

## Abstract

Contemporary AI agent ecosystems standardize **tool connectivity** (`MCP`) and **stateless atomic actions** (`SKILL.md`), while agent memory systems predominantly address **episodic memory** (conversation transcripts) or **semantic memory** (vector retrieval over static facts). Across long-running, multi-project operations—such as software release engineering, financial reconciliation, compliance auditing, and cross-system publishing—failures occur primarily in **procedural memory**: coordinating stateful dataflow contracts, enforcing irreversible human sign-off boundaries, preventing cross-file rule drift, and adapting routing when external endpoints degrade over time.

`SOP.md` (`v0.3.2`) defines a domain-agnostic, Git-native, zero-dependency plain-text specification structured as two decoupled layers:
1. **Static Hard Skeleton — Layered Composition DAG ($G = (V, E_{\text{comp}})$) + Pipeline Contracts**: Typed `master` workflows composing reusable `sub` nodes (with optional Master nesting and sequential `inputs -> gate -> outputs` dataflow verification), workspace-level single-source-of-truth constants (`env`), logical directory `@mounts`, lazy hub inheritance (`extends:`), and an episodic auto-resume state bus (`run.yaml`).
2. **Dynamic Stigmergic Trail Overlay (`trails.log`)**: An append-only 5-symbol execution footprint log (`+`, `-`, `x`, `~`, `!`) evaluated lazily at read-time via exponential half-life decay, avoiding manual weight maintenance on static specification files while preserving negative procedural memory.

In two controlled blind A/B experiments (Section 4), structuring an existing 27-document operational corpus (`257.8 kB`) into an equivalent `SOP.md` Layer 1 specification reduced blind-test context throughput by **81.5%** (`309.1 kB` $\to$ `57.3 kB`) at `20/20` recall parity; replacing mutable per-node YAML weights with a stigmergic `trails.log` prototype reduced 3-era cumulative agent output tokens by **48.3%** and eliminated static specification churn (`5` mutated files $\to$ `0`), with a `+8.3%` sandbox read-volume artifact disclosed in Section 4.

![Fig. 1: Dual-Layer Procedural Memory and Stigmergic Routing Architecture](./docs/assets/sop-architecture-bw.svg)

---

## 1. Position in the Agent Protocol Stack & Memory Taxonomy

| Layer / Memory Type | Primary Responsibility | Representative Standards / Systems | Boundary Addressed by `SOP.md` |
| :--- | :--- | :--- | :--- |
| **Tool Interface** | External API / process / GUI connectivity | `MCP`, function calling | Defines *how* a tool is invoked, not workflow sequence or sign-off state |
| **Atomic Capability** | Stateless, reusable single-task instructions | `Agent Skills` (`SKILL.md`), plugins | Encapsulates public skills; lacks project-specific dataflow contracts |
| **Repo Static Context** | Repository-scoped coding style & rules | `AGENTS.md`, `CLAUDE.md`, `.cursorrules` | Scoped to a single repository; does not model cross-project DAGs or run state |
| **Episodic Memory** | Historical session logs & diaries | Chat logs, Mem0, flat operational logs | Linear accumulation inflates context $\to$ bounded `runs/<id>/run.yaml` bus |
| **Semantic Memory** | Static facts, definitions & corpora | Vector RAG, GraphRAG, wikis | Stores declarative facts without causal step order or irreversible gates |
| **Procedural Memory** | **Cross-project stateful workflows, contracts, human gates & empirical routing** | **`SOP.md` (`v0.3`)** | **Plain-text DAG + append-only stigmergic decay (zero DB, Git-native)** |

### 1.1 How `SOP.md` Compares to Mainstream Agent Workflows & Skills

Across 2025–2026, mainstream coding agents converged around `AGENTS.md` (static repo rules), `SKILL.md` (an open Agent Skills standard under the Linux Foundation's AAIF), and lifecycle hooks—deprecating legacy single-file Markdown prompt macros (for example, Google Antigravity's `migrate-workflows` deprecating `.agents/workflows/*.md` in favor of `SKILL.md`). Understanding where `SOP.md` **overlaps** vs. where it **diverges** clarifies its exact role:

| Ecosystem / Mechanism | Execution Scope | Persistence & Routing Model | How `SOP.md` Relates (Complement, Not Replacement) |
| :--- | :--- | :--- | :--- |
| **`SKILL.md` (AAIF Standard)** & Legacy Slash Workflows | Single-session atomic capability or prompt macro | Stateless; progressive disclosure of static instructions + optional scripts | `SOP.md` does **not** replace `SKILL.md`—it runs *via* a single bridge skill (`sop-runner/SKILL.md`) and orchestrates skills across stateful multi-step pipelines |
| **In-Session Code Orchestrators** (e.g., Antigravity `run_workflow`) | Single-session concurrent fan-out (`parallel` / `pipeline` scripts) | Ephemeral runtime state destroyed when the session ends | Excels at intra-session multi-agent parallelism; `SOP.md` governs **cross-day, cross-client** resumes (`run.yaml`) and human sign-off pauses |
| **IDE Playbooks & Workflows** (Windsurf Workflows, Devin Playbooks, Cursor Rules, Claude Code Skills + Hooks) | Single-repository coding procedures & deterministic pre/post-tool guards | Mostly stateless Markdown instructions + flat `Gotchas` / `Auto Memory` text | `SOP.md` adds static dataflow DAG verification (`validate-graph`), cross-project `@mounts` + `extends:`, and time-decaying routing weights |
| **Event-Driven CI Workflows** (GitHub Agentic Workflows `gh-aw`) | Repository-bound GitHub Actions automation with Safe Outputs | Triggered by Git/Cron events inside GitHub runners | Ideal for cloud CI/CD; `SOP.md` is local-first, domain-agnostic (finance, releases, audits, mixed CLI/GUI), and runs anywhere with plain files |
| **Step-Gated SOP Prompts** (e.g., AWS Strands `agent-sop`) | Single-procedure RFC 2119 (`MUST`/`SHOULD`) parameterized guidance | Step-by-step prompt feeding via MCP/Skill without cross-project graph or decay | Shares RFC 2119 rigor; `SOP.md` extends into many-to-many shared Sub-SOP graphs, `bind:` slot verification, `run.yaml` resume, and `trails.log` decay |
| **`SOP.md` (`v0.3.2`)** | **Cross-project, cross-session, domain-agnostic information flows** | **3-plane separation**: immutable DAG contracts + hot/cold `run.yaml` + read-time half-life `trails.log` (with `x` negative memory & `150`-entry self-compaction) | **Sits *above* `MCP`, `SKILL.md`, and `AGENTS.md` as the stateful procedural memory & routing layer** |

**Key Architectural Distinctions (What Existing Workflow Formats Do Not Combine):**
1. **Statically Verifiable Dataflow Contracts (`inputs -> gate -> outputs` + `bind:`)**: Unlike prose-only workflow prompts, `sop_cli.py validate-graph` checks DAG acyclicity, upstream/downstream artifact wiring, and `env` drift with **zero LLM tokens**.
2. **Cross-Session, Cross-Client Resumable State + Human Accountability**: `runs/<id>/run.yaml` plus three-tier gates (`auto`, `checkpoint`, `human_signoff`) allow a workflow started in Claude Code on Monday to pause for human approval and resume cleanly in Antigravity or Codex on Thursday.
3. **Many-to-Many Cross-Project Memory Graph (`extends:` + `@mounts` + `Field Notes` Backprop)**: Physical directories stay untouched while shared Sub-SOP units propagate verified operational lessons (`[verified: YYYY-MM]`) to every dependent Master flow across projects.
4. **Hard Skeleton + Time-Decaying Stigmergic Routing (`trails.log`)**: Separates immutable procedure specs from volatile external reliability via read-time half-life evaporation, explicit **negative procedural memory** (`x`, 150d half-life), lossless cooldown/precondition gates (`~ until:` / `req:`), and zero-penalty transient blips (`!`).
5. **Built-In Anti-Bloat Governance**: Hot/cold `runs/archive/` isolation ($O(1)$ scans), `Field Notes` ($\le 12$/unit) consolidation, `trails.log` (`150`-entry self-compaction preserving active `x` vetoes), and pre-commit `sanitize` firewalls prevent long-term context rot.

---

## 2. AI Agent, IDE & Runtime Compatibility Matrix

`SOP.md` is intentionally **agent-agnostic and runtime-neutral**. Because all contracts are plain Markdown + YAML frontmatter and all tooling uses pure Python 3 standard library (`scripts/sop_cli.py`, zero third-party packages), any agent capable of reading local files can execute the specification natively.

| Ecosystem Category | Compatible Tools & Platforms | Integration Mechanism | Minimum Requirement |
| :--- | :--- | :--- | :--- |
| **CLI Coding Agents** | **Claude Code**, **OpenAI Codex CLI**, **Gemini CLI**, **OpenCode**, **Qwen Code**, **Goose**, **Crush**, **OpenHands**, **Aider** | Install via `npx skills add hooosberg/SOP.md --skill sop-runner`, or copy [`skills/sop-runner/SKILL.md`](./skills/sop-runner/SKILL.md) to `.agents/skills/sop-runner/`, `.claude/skills/sop-runner/`, `.opencode/skills/sop-runner/`, `.gemini/skills/sop-runner/`, or `.qwen/skills/sop-runner/` | File read/write + optional Python 3.8+ |
| **Agentic IDEs & Desktop Clients** | **Google Antigravity**, **Cursor**, **Zed**, **Windsurf**, **GitHub Copilot (VS Code)**, **Kilo Code**, **Cline**, **Cherry Studio**, **WorkBuddy / CodeBuddy**, **Trae**, **Qoder** | Install via `npx skills add` or mount `skills/sop-runner/SKILL.md` under `.agents/skills/`, `.codebuddy/skills/`, `.trae/skills/`, or `.qoder/skills/`; attach `sop-workspace.yaml` at workspace root | Plain-text file access (zero IDE plugin required) |
| **Local, Personal & Self-Hosted Agents** | **Ollama**, **llama.cpp**, **vLLM**, **OpenClaw**, **nanobot**, **ZeroClaw**, custom agent loops | Mount `sop-runner` skill or invoke `python3 scripts/sop_cli.py activate` & `smell` as pre-prompt context builders to keep context windows bounded | Python 3.8+ stdlib only |
| **Protocol Interoperability** | **`MCP`**, **`Agent Skills (SKILL.md)`**, **`AGENTS.md`**, **Git / GitHub Actions** | Sub-SOP execution bodies may invoke MCP tools or skills; CI runs `sop_cli.py validate`, `validate-graph`, and `sanitize` | Standard Git + YAML/JSON Schema 2020-12 |

> **Verification Scope**: `SOP.md` uses no vendor-specific runtime hooks; portability across the tools above relies on plain Markdown/YAML, the open `SKILL.md` convention, and the zero-dependency Python 3.8+ stdlib CLI. End-to-end agent execution and CI validation have been empirically verified in **Google Antigravity** and **GitHub Actions (headless Python 3)**; compatibility with other listed clients is protocol-level by design.

### Quick Install (One-Line CLI or Zero-Dependency Manual Copy)

Install directly into any supported agent (**OpenCode**, **Claude Code**, **Codex**, **Gemini CLI**, **Cursor**, **Zed**, **Kilo Code**, **CodeBuddy**, etc.) via the open [`skills`](https://skills.sh) CLI, or copy the plain-text file manually with zero package managers:

```bash
# Option A — Universal Agent Skills CLI (auto-detects or targets -a opencode / codex / claude-code / gemini-cli / cursor / zed / codebuddy)
npx skills add hooosberg/SOP.md --skill sop-runner

# Option B — Run the zero-dependency CLI directly from PyPI via uvx (or `pip install sop-md`)
uvx sop-md validate-graph sop-workspace.yaml
```

1. **Manual zero-dependency option (do not clone the whole repo into your skills folder)**: copy [`skills/sop-runner/SKILL.md`](./skills/sop-runner/SKILL.md) to `<your-agent-skills-dir>/sop-runner/SKILL.md` (e.g., `.agents/skills/sop-runner/SKILL.md`, `.opencode/skills/sop-runner/SKILL.md`, `~/.codex/skills/sop-runner/SKILL.md`, `~/.gemini/skills/sop-runner/SKILL.md`, or `~/.claude/skills/sop-runner/SKILL.md`). For **OpenCode** (`v1` & `v2`), place the skill in `.opencode/skills/sop-runner/SKILL.md` (project) or `~/.config/opencode/skills/sop-runner/SKILL.md` (global) and add the trigger rule below to `AGENTS.md` or `~/.config/opencode/AGENTS.md`.
2. **Optional CLI**: copy [`scripts/sop_cli.py`](./scripts/sop_cli.py) alongside the skill (e.g., `sop-runner/scripts/sop_cli.py`) or anywhere on your path for deterministic `validate`, `validate-graph`, `activate`, `smell`, and `sanitize` checks (Python 3.8+ stdlib only).
3. **Register the conditional trigger hook**: paste the 5-line trigger rule from [Section 6.1](#61-conditional-implicit-invocation-zero-overhead-on-trivial-tasks) into your agent's global or repository instruction file (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursorrules`, etc.), and optionally note the path to your central `sop-workspace.yaml` hub if you maintain one across projects.

---

## 3. Formal Model & Core Primitives

### 3.1 Layer 1: Static Hard Skeleton — Layered Composition DAG ($G = (V, E_{\text{comp}})$) & Pipeline Contracts

A workspace defines a finite **layered composition DAG** $G = (V, E_{\text{comp}})$ where $V = V_{\text{master}} \cup V_{\text{sub}}$. Explicit graph edges represent many-to-many composition (`Master` $\to$ shared `Sub-SOP`, with optional `Master` $\to$ `Master` nesting; shared nodes have in-degree $\ge 2$, making the structure strictly more general than a tree). Within each Master SOP, its ordered `units:` list is verified statically as a sequential dataflow pipeline (`inputs -> gate -> outputs`, with optional `bind:` slot mapping). Arbitrary-depth Master acyclicity, workspace `extends:` acyclicity, dataflow soundness, and `env` single-source-of-truth invariants are checked via `sop_cli.py validate-graph`.

**How `SOP.md` Differs from Classical Execution DAGs (e.g., Airflow, Make, Prefect):**
1. **Decoupled Compositional Pipelines vs. Arbitrary Task-to-Task Graphs**: `Sub-SOP` nodes never hardcode direct `Sub -> Sub` edges; reuse is mediated cleanly by Master pipelines and `bind:` slots.
2. **Cross-Run Dual-Timescale Feedback Beyond Pure Acyclicity**: While every single execution remains acyclic, `SOP.md` introduces controlled feedback across runs—slow structural consolidation (`Field Notes` backpropagation into shared nodes) and medium-timescale routing adaptation (`trails.log` decay).
3. **Plain-Text Cognitive Protocol vs. Background Scheduler Daemon**: `SOP.md` executes no daemon and requires no database; it serves as a declarative contract directly readable by bounded LLM agents with explicit `human_signoff` boundaries.

- **`sop-workspace.yaml`**: Declares shared constants (`env`), physical-to-logical directory mappings (`mounts` via `@alias/...` without moving directories), many-to-many shared units (`registry` via `sop://...`), optional parent-hub inheritance (`extends:`), and `trails_file`.
- **Master & Sub Contracts (`.sop.md`)**: YAML frontmatter specifies `sop_version: "0.3"`, `kind` (`master` | `sub`), `triggers`, `gate` (`auto` | `checkpoint` | `human_signoff`), `inputs`, `outputs`, and optional `bind:` mappings.
- **Episodic Auto-Resume (`runs/<run_id>/run.yaml`)**: Compact state record tracking active `sop_id`, current `stage`, verified `artifacts`, and explicit `blockers` so any new session resumes without scanning historical chat logs.
- **Bounded `Field Notes` Backpropagation**: Verified operational lessons are tagged `[verified: YYYY-MM]` (soft cap $\le 12$ entries per unit) in shared Sub-SOPs so all dependent Master flows inherit updates immediately.

### 3.2 Layer 2: Dynamic Stigmergic Trail Overlay (`trails.log`)

To accommodate bounded, stateless ("lazy") agents without mutating static specification files, empirical execution outcomes are appended as single lines (`YYYY-MM-DD | <sym> | <target> | <note>`) to `trails.log`. Routing salience is computed lazily at read-time via exponential half-life decay (zero background daemon):

$$W(u, t) = \sum_{i \in E(u)} s_i \cdot 2^{-\frac{t - t_i}{H_i}}$$

| Symbol | Semantics | Weight ($s_i$) | Half-Life ($H_i$) | Routing Effect at Read-Time (`sop_cli.py smell`) |
| :---: | :--- | :---: | :---: | :--- |
| **`+`** | Positive execution trail | $+1.0$ | `30 d` | Reinforces active pathways; if unused $\ge 90\text{d}$ and $|W| < 0.15$, decays to `regrown grass` |
| **`-`** | Mild operational friction | $-0.6$ | `45 d` | Pruned while $W \le -0.15$; naturally recovers to `regrown grass` once $|W| < 0.15$ and $\ge 90\text{d}$ idle |
| **`x`** | Hard inhibition (negative procedural memory) | $-2.5$ | `150 d` | Highest precedence: blocks automated routing unless superseded by a newer verified `+` trail; surfaces a human re-check notice after 150 days |
| **`~`** | Refractory cooldown (`until:YYYY-MM-DD`, optional `req:<cond>`) | $0.0$ (date/req gate) | Calendar expiry | Skips target while $t \le T$ without erasing positive history; after $T$, surfaces `[PRECONDITION GATE]` if `req:` tokens remain unverified |
| **`!`** | Transient incident (e.g., single 502/network blip) | $0.0$ | Audit log only | Recorded for traceability without penalizing routing weight (targets with only `!` remain neutral) |

State evaluation in `evaluate_trails()` follows strict deterministic precedence: **`x` (Hard Inhibit) $>$ `~` (Active Cooldown) $>$ `req:` (Unverified Precondition Gate) $>$ Friction ($W \le -0.15$) $>$ Regrown Grass ($|W| < 0.15$ and $\ge 90\text{d}$ since latest `+`/`-`) $>$ Active / Neutral**.

> **Domain-Agnostic Semantics**: `<target>` identifiers in `trails.log` are opaque abstractions—whether CI runners, API endpoints, database replicas, LLM providers, or external web/publishing channels. Illustrative scenarios such as rate limits, maintenance windows, or read-only locks are domain instances rather than protocol dependencies.

### 3.3 Three-Level Progressive Adoption

- **Level 0 (Single Workflow)**: One `SOP.md` + one `run.yaml`. No workspace file and no trail log required.
- **Level 1 (Multi-Project DAG)**: Introduce `sop-workspace.yaml` (and optional `extends:`) only when multiple projects share guardrails or constants.
- **Level 2 (Adaptive Stigmergic Routing)**: Append 1-line entries to `trails.log` as real-world successes, rate limits, maintenance windows, or hard inhibitions occur.

---

## 4. Empirical Evaluation

![Fig. 2: Controlled Blind A/B Empirical Evaluation of SOP.md v0.3](./docs/assets/sop-memory-graph-comparison.svg)

### Experiment 1: Flat Operational Folders vs. `SOP.md` Layer 1 ($N = 27$ Real Docs, `257.8 kB`)

Two isolated same-model subagents executed 5 multi-step operational tasks (`20` scoring points) over an identical set of business rules and invariants (all byte metrics reported consistently in decimal `kB`). The `SOP.md` arm operated on the Layer 1 specification **purely by reading plain-text files without invoking any CLI script**, isolating structural efficiency from tooling.

| Metric | Flat Folders (Baseline) | `SOP.md` Layer 1 | Relative Change |
| :--- | :---: | :---: | :---: |
| Total Blind-Test Context Read (`transcript_full`) | `309.1 kB` | **`57.3 kB`** | **`-81.5%`** (5.4×) |
| End-to-End Task Latency (5 Tasks) | `118 s` | **`58 s`** | **`-50.8%`** (2.0×) |
| File Lookups / Tool Calls | `27` (23 reads) | **`15`** (13 reads) | **`-44.4%`** |
| Cross-Session Resume Payload | `28.9 kB` | **`3.2 kB`** | **`-88.8%`** |
| Active Cross-Document Rule Conflicts | `5` | **`0`** | **`-100%`** |
| 20-Point Rule Recall Accuracy | `20 / 20` | **`20 / 20`** | Parity |

### Experiment 2: Explicit YAML Weights vs. `trails.log` Stigmergy (3-Era Amnesiac Relay, 185 Days)

Six isolated same-model subagents executed a 3-era amnesiac relay (`Day 1` $\to$ `Day 12` $\to$ `Day 185`) across 6 synthetic channels exhibiting hard bans, cooldown expiry, transient 502 errors, and 6-month inactivity. This experiment evaluated the initial stigmergic prototype (`smell.py`) and directly surfaced the mild-friction decay boundary (`-0.035` remaining inhibited under `score < 0`), motivating `v0.3.0`'s explicit separation of `-` (friction) and `x` (hard inhibit).

| Cumulative Metric Across 3 Eras | Arm A (Explicit YAML Weights) | Arm B (`trails.log` Stigmergy) | Relative Change |
| :--- | :---: | :---: | :---: |
| Total Output Tokens (Reasoning + Edits) | `27,048` | **`13,995`** | **`-48.3%`** |
| File Write / Edit Operations | `18` | **`5`** | **`-72.2%`** |
| Static Station `.sop.md` Files Mutated | `5` | **`0`** | **`-100%`** |
| Total Write Payload Size | `14.3 kB` | **`3.3 kB`** | **`-76.9%`** |
| Total Tool Calls / Cumulative Latency | `55` / `153 s` | **`43`** / **`121 s`** | **`-21.8%` / `-20.9%`** |
| Total Tool-Output Read Volume *(tradeoff)* | `50.6 kB` | `54.8 kB` | `+8.3%` *(sandbox `smell.py` reread)* |
| 185-Day Inactivity & Old-Ban Handling | Frozen at `0.72`; manual date math | Deterministic read-time decay | Zero drift |

> **Threats to Validity & Scope Limitations**: Experiment 1 evaluates a single real multi-project corpus ($N=27$ documents) under one model family; Experiment 2 uses a controlled 6-channel temporal simulation rather than a 6-month wall-clock longitudinal study, and exposed a 4.6 kB `smell.py` script inside the sandbox workspace (accounting for the `+8.3%` read-volume increase across 3 amnesiac reads, which disappears once integrated into an external `sop_cli.py`). Results should be interpreted as controlled structural evidence rather than universal bounds across all models and domains.

---

## 5. Minimal Specification Example & CLI Reference

```yaml
# sop-workspace.yaml
workspace_version: "0.3"
name: "cross-domain-memory-network-demo"
# Optional lazy inheritance from an upstream hub:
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

### Zero-Dependency Reference CLI (`sop-md` on PyPI / `scripts/sop_cli.py`, Python 3 Stdlib Only)

> Every command below works identically via `uvx sop-md <command>` (or `pip install sop-md` $\to$ `sop-md <command>`) or directly via `python3 scripts/sop_cli.py <command>`.

```bash
# 1. Validate frontmatter schemas, unit links & RFC 2119 structural invariants
python3 scripts/sop_cli.py validate examples/

# 2. Static graph verification: DAG acyclicity, bind dataflow, mounts & env-SSOT drift
python3 scripts/sop_cli.py validate-graph examples/multi-project-network/sop-workspace.yaml

# 3. Intent-driven sparse activation + unfinished run.yaml resume + live trail smell
python3 scripts/sop_cli.py activate examples/multi-project-network/sop-workspace.yaml --query "software release"

# 4. Evaluate read-time half-life routing weights or atomically append a 1-line footprint
python3 scripts/sop_cli.py smell examples/multi-project-network/sop-workspace.yaml
python3 scripts/sop_cli.py trail examples/multi-project-network/sop-workspace.yaml + release-mirror-a "Canary verified"
python3 scripts/sop_cli.py trail examples/multi-project-network/sop-workspace.yaml "~" registry-x "Cooldown" --until 2026-06-01 --req "age>=30d"

# 5. Inspect shared-node propagation radius or export Mermaid DAG topology
python3 scripts/sop_cli.py impact examples/multi-project-network/sop-workspace.yaml shared/privacy-sanitize
python3 scripts/sop_cli.py graph examples/multi-project-network/sop-workspace.yaml

# 6. Pre-commit sanitization audit (blocks leaked paths, secrets, profiles & personal emails)
python3 scripts/sop_cli.py sanitize .
```

### Drop-In GitHub Action (`action.yml`)

Validate contracts, DAG acyclicity, and secret-leak sanitization automatically on every pull request:

```yaml
- uses: hooosberg/SOP.md@v0.3.2
  with:
    path: "."
    workspace: "sop-workspace.yaml" # optional
    sanitize: "true"
```

### Reference Blueprints (`examples/`)
- [`examples/multi-project-network/`](./examples/multi-project-network/) — Cross-domain Procedural Memory Graph with shared nodes, `bind:`, `@mounts`, `run.yaml`, and `trails.log`.
- [`examples/financial-reconciliation/`](./examples/financial-reconciliation/) — Deterministic three-way ledger reconciliation and controller sign-off.
- [`examples/release-governance/`](./examples/release-governance/) — Build verification, canary health checks, rollback invariants, and release approval.
- [`examples/information-syndication/`](./examples/information-syndication/) — Multi-endpoint staging, asynchronous receipt backfill, and resource mutexes.

---

## 6. Invocation Model, Storage Topology & Knowledge Lifecycle

Unlike atomic skills (`SKILL.md`), where an operator invokes one named capability on demand, `SOP.md` governs recurring, cross-session, and multi-step work. Two practical questions arise immediately in deployment: *when should an agent invoke `SOP.md`?* and *where should documents and trial-and-error operational lessons live?*

### 6.1 Conditional Implicit Invocation (Zero Overhead on Trivial Tasks)

Agents **should not** scan workspace graphs on trivial one-off prompts (e.g., quick syntax questions or single-line edits). Instead, `SOP.md` uses a **single Meta-Skill ([`skills/sop-runner/SKILL.md`](./skills/sop-runner/SKILL.md)) paired with a compact conditional trigger rule** placed in your global or repository instruction file (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, or `.cursorrules`):

```markdown
<!-- Minimal Conditional Trigger Hook for AGENTS.md / CLAUDE.md / GEMINI.md -->
- Invoke `sop-runner` automatically ONLY when a task involves:
  (1) a multi-step or recurring workflow (releases, publishing, audits, reconciliation),
  (2) resuming unfinished cross-session state (`runs/*/run.yaml`), or
  (3) external targets with historical constraints or rate limits (check `trails.log` first).
- Never scan SOP files for trivial one-off questions.
- After resolving non-trivial trial-and-error (>= 2 retries), ask the operator whether
  to append the durable lesson to the relevant unit's `Field Notes` or `trails.log`.
```

Operators interact in plain language—saying *"resume the release workflow"* or *"publish this batch"* triggers sparse activation (`triggers` matching + `run.yaml` resume + `trails.log` smell) without memorizing file paths or CLI flags. Explicit natural-language cues (*"check trail status"*, *"record this pitfall in Field Notes"*, *"validate graph"*) remain available whenever manual inspection is desired.

### 6.2 Two-Tier Storage Topology & Knowledge Lifespan Partition

`SOP.md` avoids forcing all procedures into a single monolithic vault or reorganizing existing folders:

- **Project-local procedures** live inside their own project repository (versioned and archived with the project).
- **Cross-project guardrails & shared `trails.log`** live in an optional parent hub workspace, inherited lazily via `extends:` (keep shared `trails.log` strictly for cross-project channel/tool/env signals; keep single-project release receipts in project-local `runs/`).
- **Legacy directories** remain untouched on disk and are referenced via logical `@mounts` aliases; existing documents are migrated incrementally only when actively used or updated.

To prevent operational notes from degenerating into unbounded logs, trial-and-error discoveries are partitioned strictly by **knowledge lifespan**:

| Knowledge Lifespan | Illustrative Cross-Domain Examples (Release / API / Data / Web) | Storage Location | Evolution Rule |
| :--- | :--- | :--- | :--- |
| **Stable Contract** | Target endpoints, required inputs/outputs, `human_signoff` stop boundary | Dedicated `.sop.md` body | Rarely mutated; stores only target-specific invariants (zero cross-file copy-paste) |
| **Durable Trial-and-Error Lessons** | *"ARM64 runner requires `--no-cache` after base-image bump"*, *"Partner upload rejects raw SVG; export 2× PNG"* | Unit `## Field Notes` (`[verified: YYYY-MM]`) | Soft cap $\le 12$ entries/unit; consolidate mature rules into body & prune obsolete entries. Cross-cutting lessons go to `shared/` nodes |
| **Single-Run Episodic State** | *"3 of 5 batch stages verified; final promotion awaiting `human_signoff`"* | `runs/<run_id>/run.yaml` | Ephemeral per batch; move to `runs/archive/YYYY-QN/` once `completed` (skipped on routine resume) |
| **Time-Varying Target Health** | Deprecated/locked endpoint (`x`), cooldown & precondition gate (`~ until:T req:<cond>`), transient 502/timeout (`!`) | Atomically append 1 line via `sop_cli.py trail` to `trails.log` | Decays at read-time with `[TRAIL-LINT]` schema checks; soft cap `150` entries with header-declared self-compaction into `archive/trails-YYYY.log` |

### 6.3 Long-Term Bounded Growth & Self-Compaction (Zero Over-Engineering)

Long-running operational logs inevitably grow if left unchecked. Instead of adding a heavy database or background GC daemon, `SOP.md` borrows the **hot-index cap + type-based pruning** principle (similar to Claude Code's 200-line `MEMORY.md` cap and micro-compaction) and leverages the weight/frequency signals already encoded in `SOP.md`:

- **Hot/Cold `runs/` Boundary**: `runs/` keeps only active batches; completed batches move to `runs/archive/YYYY-QN/`, which `sop_cli.py activate` automatically skips so auto-resume stays $O(1)$.
- **Self-Compacting `trails.log` (`150`-entry soft cap)**: A 3-line `# Compaction Policy` header lives at the top of `trails.log`, and `sop_cli.py` emits a read-only `[Compaction Hint]` once entries exceed `150` (or when `>= 10` completed runs sit in hot `runs/`). Any agent reading the header can fold stale lines into cold `archive/trails-YYYY.log`—dropping expired `~` and `> 30d` `!` blips, folding repetitive `+`/`-` streaks by frequency, and **always preserving active `x` hard vetoes**.
- **Thin Hub Index**: `sop-workspace.yaml` stays strictly a routing table (never a diary), while unit `Field Notes` stay capped at $\le 12$ entries.

---

## 7. Theoretical Lineage & References

1. **Tulving, E. (1972).** *Episodic and semantic memory.* In E. Tulving & W. Donaldson (Eds.), *Organization of Memory* (pp. 381–403). Academic Press. *(Episodic vs. semantic memory distinction.)*
2. **Cohen, N. J., & Squire, L. R. (1980).** *Preserved learning and retention of pattern-analyzing skill in amnesia: Dissociation of knowing how and knowing that.* Science, 210(4466), 207–210. *(Declarative vs. procedural memory dissociation.)*
3. **Squire, L. R. (2004).** *Memory systems of the brain: A brief history and current perspective.* Neurobiology of Learning and Memory, 82(3), 171–177.
4. **Grassé, P.-P. (1959).** *La reconstruction du nid et les coordinations interindividuelles chez Bellicositermes natalensis et Cubitermes sp. La théorie de la stigmergie.* Insectes Sociaux, 6(1), 41–80.
5. **Tero, A., Takagi, S., Saigusa, T., Ito, K., Bebber, D. P., Fricker, M. D., Yumiki, K., Kobayashi, R., & Nakagaki, T. (2010).** *Rules for Biologically Inspired Adaptive Network Design.* Science, 327(5964), 439–442.
6. **Robinson, E. J. H., Jackson, D. E., Holcombe, M., & Ratnieks, F. L. W. (2005).** *Insect communication: 'No entry' signal in ant foraging.* Nature, 438(7067), 442.
7. **Bradner, S. (1997).** *Key words for use in RFCs to Indicate Requirement Levels.* IETF RFC 2119.

### Citation

```bibtex
@software{hu2026sopmd,
  author       = {Hu, Yuanbo},
  title        = {SOP.md: An Open Plain-Text Specification for Stateful Information Flows, Procedural Memory Graphs, and Stigmergic Trail Routing Across AI Agents},
  version      = {0.3.2},
  year         = {2026},
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.24857581},
  url          = {https://github.com/hooosberg/SOP.md}
}
```

---

## Ecosystem & Links

| Surface | Link |
| :--- | :--- |
| **Technical Whitepaper & Spec Page** | https://hooosberg.com/sop/ |
| **Studio Product Page & Directory** | https://hooosberg.com/en/apps/sop-md/ · https://hooosberg.com/en/apps/ |
| **Reference Execution Pairing — Browser MCP (`AgentLimb`)** | https://agentlimb.com/ · https://github.com/hooosberg/AgentLimb |
| **PyPI Zero-Dependency CLI (`sop-md`)** | https://pypi.org/project/sop-md/ |
| **GitHub Marketplace Action** | https://github.com/marketplace/actions/sop-md-validator-sanitizer |
| **Agent Skills Registry (`skills.sh`)** | https://skills.sh/hooosberg/sop.md/sop-runner |
| **Curated Index (`Awesome-Agent-Memory`)** | https://github.com/TeleAI-UAGI/Awesome-Agent-Memory |
| **Archival DOI (CERN Zenodo Concept DOI)** | https://doi.org/10.5281/zenodo.24857581 |
| **Permanent Source Archive (Software Heritage / UNESCO-INRIA)** | https://archive.softwareheritage.org/browse/origin/directory/?origin_url=https://github.com/hooosberg/SOP.md |

## License

- **Specification, Schemas, Templates & Examples**: [CC BY 4.0](./LICENSE-SPEC) (Originated by Yuanbo Hu / [@Hooosberg](https://hooosberg.com)).
- **Reference CLI, Agent Skills & GitHub Action (`scripts/`, `skills/`, `action.yml`, PyPI `sop-md`)**: [Apache License 2.0](./LICENSE-CODE).
