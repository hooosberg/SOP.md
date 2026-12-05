# SOP.md

[![DOI](https://zenodo.org/badge/github/1484412735.svg)](https://doi.org/10.5281/zenodo.24857582) [![Spec Validation CI](https://github.com/hooosberg/SOP.md/actions/workflows/validate.yml/badge.svg)](https://github.com/hooosberg/SOP.md/actions/workflows/validate.yml) [![License: CC BY 4.0](https://img.shields.io/badge/Spec-CC%20BY%204.0-lightgrey.svg)](./LICENSE-SPEC) [![License: Apache 2.0](https://img.shields.io/badge/Code-Apache%202.0-blue.svg)](./LICENSE-CODE)

A domain-agnostic, plain-text open specification for structuring **stateful information flows**, **loosely coupled procedures**, and **procedural memory graphs** across AI agents.

[**English**](./README.md) · [**简体中文**](./README.zh-CN.md) · [**Specification**](./SPEC.md) · [**Frontmatter Schema**](./schema/sop-frontmatter.schema.json) · [**Workspace Schema**](./schema/sop-workspace.schema.json) · [**Governance Charter**](./SAFETY_AND_COMPLIANCE.md) · [**Contributing**](./CONTRIBUTING.md) · [**Changelog**](./CHANGELOG.md)

> **`MCP` connects interfaces. `SKILL.md` encapsulates atomic capabilities. `SOP.md` structures how information flows—and turns scattered multi-project folders into a plain-text Procedural Memory Graph.**

![Flat Folders vs SOP.md v0.2 Procedural Memory Graph Benchmark Comparison](./docs/assets/sop-memory-graph-comparison.svg)

---

## Why `SOP.md`?

Current AI agent standards solve **tool connectivity** (`MCP`) and **atomic skills** (`SKILL.md`), while agent memory frameworks mostly focus on **chat history** (episodic) or **static fact stores** (semantic).

Yet across **software release engineering, financial close & auditing, banking compliance, legal review, and multi-project solo-operator workflows**, real work breaks down in the missing third quadrant—**Procedural Memory & Information Flow**:

| Long-Term Memory Type | What It Remembers | Typical Existing Tools | Gap Addressed by `SOP.md` |
| :--- | :--- | :--- | :--- |
| **Episodic Memory** | "What happened in yesterday's session?" | Chat logs, Mem0, flat diaries | Unbounded logs bloat context and bury active blockers -> **`run.yaml` auto-resume** |
| **Semantic Memory** | "Static facts & definitions" | Vector RAG, GraphRAG, wikis | Static facts don't encode step causality, contracts, or sign-off gates |
| **Procedural Memory** | **"How multi-step work connects assets, rules & edge cases across projects"** | **Mostly unstandardized** | **Plain-text `SOP.md` Procedural Memory Graph (zero DB, Git-native)** |

### Three Core Realities
1. **Capabilities are public; procedures are local tacit knowledge.** Foundation models can pre-train public skills, but no vendor can pre-train your internal rules, edge cases, or approval gates.
2. **Physical folders were built for humans; AI navigates graphs.** Instead of forcing endless directory reorganizations, `sop-workspace.yaml` decouples physical storage (`mounts`) from logical many-to-many workflow graphs (`registry`).
3. **One pitfall learned, every project protected.** When a shared Sub-SOP's `Field Notes` is updated via backpropagation, every connected Master SOP inherits the lesson automatically—while unrelated projects stay isolated from noise.

---

## Procedural Memory Graph Architecture

```mermaid
flowchart LR
    WS["sop-workspace.yaml<br/>env SSOT · @mounts · registry"]
    M1["Master A: software-release"]
    M2["Master B: financial-close"]
    M3["Master C: public-syndication"]
    S1(["[SHARED] integrity-audit<br/>mounted by 3 threads"])
    S2(["[SHARED] privacy-sanitize<br/>mounted by 2 threads"])
    S3(["[SHARED] change-digest<br/>via optional bind: slots"])
    S4(["[SHARED] human-signoff-gate<br/>hard accountability stop"])
    RUN[("runs/*/run.yaml<br/>Auto-Resumed Episodic Bus")]

    WS -. "sparse activation" .-> M1
    WS -. "sparse activation" .-> M2
    WS -. "sparse activation" .-> M3
    M1 --> S1 & S2 & S3 & S4
    M2 --> S1 & S3
    M3 --> S1 & S2 & S3 & S4
    S2 -. "Field Notes backprop" .-> M1 & M3
    M1 & M2 & M3 <--> RUN
```

### Seven Minimal Primitives (Hard Skeleton + Stigmergic Trail Layer)
1. **Composable `master` & `sub` Hierarchy**: Loose coupling through explicit `inputs` -> `gate` -> `outputs` contracts across local scripts, spreadsheets, databases, codebases, or GUIs.
2. **Many-to-Many Shared Registry, `env` SSOT & `extends:` Inheritance (`sop-workspace.yaml`)**: Share common guardrails (`sop://shared/...`), centralize runtime constants (`env:`), and lazily inherit parent hubs (`extends:`) without duplicating paths.
3. **Optional Slot Binding (`bind:`)**: Map domain-native artifact names (e.g., `ledger_summary`, `release_summary`) into shared Sub-SOP slots without renaming either side.
4. **Storage–Topology Decoupling (`mounts:`)**: Reference existing directories via `@alias/...` without moving files.
5. **Episodic Auto-Resume (`run.yaml`)**: Compact structured state bus tracking `stage`, `artifacts`, and `blockers`—replacing sprawling multi-thousand-line diaries.
6. **Living `Field Notes` Backpropagation & Consolidation**: Tag durable lessons `[verified: YYYY-MM]` (soft cap `<= 12` entries/unit) so shared nodes evolve cleanly without context bloat.
7. **Stigmergic Trail Layer (`trails.log` · Zero-Math Adaptive Routing)**: Inspired by slime-mold (*Physarum*) networks and ant-colony pheromones, lazy agents never edit static station YAML weights—they simply append 1 line (`+` positive trail, `-` mild friction, `x` hard inhibit / Negative Procedural Memory, `~` refractory cooldown `until:YYYY-MM-DD`, `!` zero-penalty transient blip). At read time, half-life evaporation naturally strengthens active highways and lets untouched paths "regrow grass".

### 3-Level Organic Growth (Start Tiny, Grow Lazily)
- **Level 0 (Day 1)**: A single `SOP.md` + `run.yaml` — zero workspace config, zero trail files.
- **Level 1 (Multi-Project)**: Add `sop-workspace.yaml` (and optional `extends:`) only when projects start sharing guardrails or constants.
- **Level 2 (Self-Pruning Stigmergy)**: Append 1-line footprints to `trails.log` whenever real-world outcomes, bans, or rate-limit cooldowns happen.

---

## Controlled A/B Benchmark Summary

In a controlled blind A/B benchmark on a 27-file real multi-project operational corpus (252 KB), restructuring into an equivalent `SOP.md` Procedural Memory Graph (preserving 100% of business rules and invariants) yielded:

| Metric | Traditional Folder SOPs (Baseline) | `SOP.md` Memory Graph | Improvement |
| :--- | :---: | :---: | :---: |
| **Total Blind-Test Context Throughput** | 309.1 KB | **57.3 KB** | **-81.5% context (5.4× leaner)** |
| **End-to-End Task Latency (5 Tasks)** | 118 s | **58 s** | **-50.8% faster (2.0×)** |
| **Tool Calls / File Lookups** | 27 calls (23 reads) | **15 calls (13 reads)** | **-44.4% search steps** |
| **Cross-Session Resume Payload** | 28.9 KB | **3.2 KB** | **-88.8% context** |
| **Active Cross-Document Rule Conflicts** | 5 drift conflicts | **0 conflicts** | **100% eliminated** |
| **20-Point Rule Recall Accuracy** | 20 / 20 | **20 / 20** | **100% accuracy at 1/5 cost** |

> Notably, the Group B agent achieved these gains **purely by reading the plain-text structure—without invoking any CLI script**, proving that the specification itself carries structural efficiency before any tooling is added.

### Benchmark #2: Static YAML Weights vs. Stigmergic Trails (`trails.log`, 6-Month Amnesiac Relay)

To test long-term maintenance under realistic "lazy AI" behavior, 6 isolated same-model subagents ran a 3-era amnesiac relay (`Day 1` -> `Day 12` -> `Day 185`, 6 synthetic channels with bans, cooldowns, transient 502 blips, and 6-month inactivity):

| Metric (Cumulative Across 3 Eras) | Arm A (Explicit YAML Weights) | Arm B (`trails.log` Stigmergy) | Improvement |
| :--- | :---: | :---: | :---: |
| **Total Output Tokens (Thinking + Edits)** | 27,048 tokens | **13,995 tokens** | **-48.3% output cost** |
| **File Write Operations** | 18 writes | **5 writes** | **-72.2% fewer writes** |
| **Static Station SOPs Mutated** | 5 station files | **0 station files** | **Zero station churn** |
| **Total Write Payload Size** | 14.3 KB | **3.3 KB** | **-76.9% write churn** |
| **Total Tool Calls / Latency** | 55 calls / 153 s | **43 calls / 121 s** | **-21.8% / -20.9%** |
| **6-Month "Regrown Grass" & Old-Ban Softening** | Frozen YAML (`0.72`); manual date math | **Automatic half-life decay** | **Deterministic pruning** |

---

## Minimal Example (`sop-workspace.yaml` + `bind:`)

```yaml
# sop-workspace.yaml
workspace_version: "0.3"
name: "cross-domain-memory-network-demo"
# Optional lazy inheritance from a parent hub:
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

---

## Quick Start

### 1. Drop-In Agent Integration
Copy [`skills/sop-runner/SKILL.md`](./skills/sop-runner/SKILL.md) into `.agents/skills/sop-runner/SKILL.md` (or `.claude/skills/sop-runner/SKILL.md`). Any `SKILL.md`-compatible agent (Claude Code, OpenAI Codex, Google Antigravity, Cursor, WorkBuddy) immediately gains native support for sparse activation, auto-resume, and `Field Notes` backpropagation.

### 2. Reference Blueprints Across Domains
Explore [`examples/`](./examples/):
- [`examples/multi-project-network/`](./examples/multi-project-network/) — **Procedural Memory Graph**: Three distinct domains sharing 4 registered Sub-SOPs via `sop-workspace.yaml`, `bind:` slot mapping, `@mounts`, and auto-resumed `run.yaml`.
- [`examples/financial-reconciliation/`](./examples/financial-reconciliation/) — **Finance & Accounting**: Pure local CSV normalization, decimal three-way matching, and controller sign-off.
- [`examples/release-governance/`](./examples/release-governance/) — **Software Engineering**: Pre-flight build verification, canary health checks, rollback invariants, and release approval.
- [`examples/information-syndication/`](./examples/information-syndication/) — **Cross-System Operations**: Multi-endpoint staging, asynchronous receipt backfill, and shared resource mutexes.

### 3. Validate, Graph-Check & Sparsely Activate (Pure Python 3 Stdlib, Zero Dependencies)

```bash
# Validate all SOP frontmatter contracts, unit links & RFC 2119 invariants
python3 scripts/sop_cli.py validate examples/

# Validate a workspace memory graph: cycles (DAG), bind dataflow contracts, mounts & env-SSOT drift
python3 scripts/sop_cli.py validate-graph examples/multi-project-network/sop-workspace.yaml

# Intent-driven sparse activation + automatic unfinished run.yaml resume + live trail smell
python3 scripts/sop_cli.py activate examples/multi-project-network/sop-workspace.yaml --query "software release"

# Drop a 1-line stigmergic footprint (+/-/x/~/!) or smell live half-life decayed routing paths
python3 scripts/sop_cli.py smell examples/multi-project-network/sop-workspace.yaml
python3 scripts/sop_cli.py trail examples/multi-project-network/sop-workspace.yaml + release-mirror-a "Canary verified cleanly"

# Inspect blast / memory-propagation radius of any shared unit
python3 scripts/sop_cli.py impact examples/multi-project-network/sop-workspace.yaml shared/privacy-sanitize

# Render the workspace Procedural Memory Graph as a Mermaid flowchart
python3 scripts/sop_cli.py graph examples/multi-project-network/sop-workspace.yaml

# Scan before committing/sharing to ensure zero leaked local paths, secrets, or private emails
python3 scripts/sop_cli.py sanitize .
```

---

## License

- **Specification, Schema, Templates & Examples**: [CC BY 4.0](./LICENSE-SPEC) (Originated by Yuanbo Hu / [@Hooosberg](https://hooosberg.com)).
- **Scripts & Integration Tooling (`scripts/`, `skills/`)**: [Apache License 2.0](./LICENSE-CODE).
