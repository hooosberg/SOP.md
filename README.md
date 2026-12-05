# SOP.md (`v0.3.0`)

[![DOI](https://zenodo.org/badge/github/1484412735.svg)](https://doi.org/10.5281/zenodo.24857582) [![Spec Validation CI](https://github.com/hooosberg/SOP.md/actions/workflows/validate.yml/badge.svg)](https://github.com/hooosberg/SOP.md/actions/workflows/validate.yml) [![Spec: CC BY 4.0](https://img.shields.io/badge/Spec-CC%20BY%204.0-555555.svg)](./LICENSE-SPEC) [![Code: Apache 2.0](https://img.shields.io/badge/Code-Apache%202.0-555555.svg)](./LICENSE-CODE)

**An Open, Plain-Text Specification for Stateful Information Flows, Procedural Memory Graphs, and Stigmergic Routing Across AI Agents**

[**English**](./README.md) · [**简体中文**](./README.zh-CN.md) · [**Specification (RFC 2119)**](./SPEC.md) · [**Frontmatter Schema**](./schema/sop-frontmatter.schema.json) · [**Workspace Schema**](./schema/sop-workspace.schema.json) · [**Governance Charter**](./SAFETY_AND_COMPLIANCE.md) · [**Agent Index (`llms.txt`)**](./llms.txt) · [**Changelog**](./CHANGELOG.md)

---

## Abstract

Contemporary AI agent ecosystems standardize **tool connectivity** (`MCP`) and **stateless atomic actions** (`SKILL.md`), while agent memory systems predominantly address **episodic memory** (conversation transcripts) or **semantic memory** (vector retrieval over static facts). Across long-running, multi-project operations—such as software release engineering, financial reconciliation, compliance auditing, and cross-system publishing—failures occur primarily in **procedural memory**: coordinating stateful dataflow contracts, enforcing irreversible human sign-off boundaries, preventing cross-file rule drift, and adapting routing when external endpoints degrade over time.

`SOP.md` (`v0.3.0`) defines a domain-agnostic, Git-native, zero-dependency plain-text specification structured as two decoupled layers:
1. **Static Hard Skeleton — Directed Acyclic Graph ($G = (V, E_{\text{dag}})$)**: Typed `master` and reusable `sub` workflow contracts (`inputs -> gate -> outputs`), workspace-level single-source-of-truth constants (`env`), logical directory `@mounts`, lazy hub inheritance (`extends:`), and an episodic auto-resume state bus (`run.yaml`).
2. **Dynamic Stigmergic Trail Overlay (`trails.log`)**: An append-only 5-symbol execution footprint log (`+`, `-`, `x`, `~`, `!`) evaluated lazily at read-time via exponential half-life decay, avoiding manual weight maintenance on static specification files while preserving negative procedural memory.

In two controlled blind A/B experiments (Section 5), structuring an existing 27-document operational corpus into an equivalent `SOP.md` DAG reduced blind-test context throughput by **81.5%** (`309.1 KB` $\to$ `57.3 KB`) at `20/20` recall parity; replacing mutable per-node YAML weights with `trails.log` reduced 3-era cumulative agent output tokens by **48.3%** and eliminated static specification churn (`5` mutated files $\to$ `0`).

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

---

## 2. AI Agent, IDE & Runtime Compatibility Matrix

`SOP.md` is intentionally **agent-agnostic and runtime-neutral**. Because all contracts are plain Markdown + YAML frontmatter and all tooling uses pure Python 3 standard library (`scripts/sop_cli.py`, zero third-party packages), any agent capable of reading local files can execute the specification natively.

| Ecosystem Category | Compatible Tools & Platforms | Integration Mechanism | Minimum Requirement |
| :--- | :--- | :--- | :--- |
| **CLI Coding Agents** | **Claude Code**, **OpenAI Codex CLI**, **Gemini CLI**, **OpenHands**, **Aider** | Copy [`skills/sop-runner/SKILL.md`](./skills/sop-runner/SKILL.md) to `.agents/skills/sop-runner/` or `.claude/skills/sop-runner/`, or reference `sop-workspace.yaml` in `AGENTS.md` / `CLAUDE.md` | File read/write + optional Python 3.9+ |
| **Agentic IDEs & Extensions** | **Google Antigravity**, **Cursor**, **Windsurf**, **GitHub Copilot (VS Code)**, **Cline**, **Roo Code**, **WorkBuddy** | Mount `skills/sop-runner/SKILL.md` as a workspace/global skill or rule; attach `sop-workspace.yaml` at workspace root | Plain-text file access (zero IDE plugin required) |
| **Local & Self-Hosted LLMs** | **Ollama**, **llama.cpp**, **vLLM**, custom agent loops | Invoke `python3 scripts/sop_cli.py activate` & `smell` as pre-prompt context builders to keep small context windows bounded | Python 3.9+ stdlib only |
| **Protocol Interoperability** | **`MCP`**, **`Agent Skills (SKILL.md)`**, **`AGENTS.md`**, **Git / GitHub Actions** | Sub-SOP execution bodies may invoke MCP tools or skills; CI runs `sop_cli.py validate`, `validate-graph`, and `sanitize` | Standard Git + YAML/JSON Schema 2020-12 |

---

## 3. Formal Model & Core Primitives

### 3.1 Layer 1: Static Hard Skeleton — Directed Acyclic Graph ($G = (V, E_{\text{dag}})$)

A workspace defines a finite Directed Acyclic Graph $G = (V, E_{\text{dag}})$ where $V = V_{\text{master}} \cup V_{\text{sub}}$ and every directed edge $(u, v) \in E_{\text{dag}}$ represents a typed dependency (`inputs -> gate -> outputs`) optionally mediated by a slot binding (`bind:`). Cycle freedom, referential integrity, dataflow satisfaction, and `env` single-source-of-truth invariants are verified statically via DFS in `sop_cli.py validate-graph`.

- **`sop-workspace.yaml`**: Declares shared constants (`env`), physical-to-logical directory mappings (`mounts` via `@alias/...` without moving directories), many-to-many shared units (`registry` via `sop://...`), optional parent-hub inheritance (`extends:`), and `trails_file`.
- **Master & Sub Contracts (`.sop.md`)**: YAML frontmatter specifies `sop_version: "0.3"`, `kind` (`master` | `sub`), `triggers`, `gate` (`auto` | `checkpoint` | `human_signoff`), `inputs`, `outputs`, and optional `bind:` mappings.
- **Episodic Auto-Resume (`runs/<run_id>/run.yaml`)**: Compact state record tracking active `sop_id`, current `stage`, verified `artifacts`, and explicit `blockers` so any new session resumes without scanning historical chat logs.
- **Bounded `Field Notes` Backpropagation**: Verified operational lessons are tagged `[verified: YYYY-MM]` (soft cap $\le 12$ entries per unit) in shared Sub-SOPs so all dependent Master flows inherit updates immediately.

### 3.2 Layer 2: Dynamic Stigmergic Trail Overlay (`trails.log`)

To accommodate bounded, stateless ("lazy") agents without mutating static specification files, empirical execution outcomes are appended as single lines (`YYYY-MM-DD | <sym> | <target> | <note>`) to `trails.log`. Routing salience is computed lazily at read-time via exponential half-life decay (zero background daemon):

$$W(u, t) = \sum_{i \in E(u)} s_i \cdot 2^{-\frac{t - t_i}{H_i}}$$

| Symbol | Semantics | Weight ($s_i$) | Half-Life ($H_i$) | Routing Effect at Read-Time (`sop_cli.py smell`) |
| :---: | :--- | :---: | :---: | :--- |
| **`+`** | Positive execution trail | $+1.0$ | `30 d` | Reinforces active pathways ($W \ge +0.15$); decays to neutral ("regrown grass") if unused |
| **`-`** | Mild operational friction | $-0.6$ | `45 d` | Temporarily deprioritizes noisy targets; naturally recovers when $|W| < 0.15$ |
| **`x`** | Hard inhibition (negative procedural memory) | Hard veto | Softens at `150 d` | Blocks automated routing permanently; surfaces a human re-verification notice after 150 days |
| **`~`** | Refractory cooldown (`until:YYYY-MM-DD`) | Skipped until $T$ | Calendar expiry | Respects rate limits or cooling periods; automatically re-opens after date $T$ |
| **`!`** | Transient incident (e.g., single 502/network blip) | $0.0$ | Audit log only | Recorded for traceability without penalizing routing weight |

### 3.3 Three-Level Progressive Adoption

- **Level 0 (Single Workflow)**: One `SOP.md` + one `run.yaml`. No workspace file and no trail log required.
- **Level 1 (Multi-Project DAG)**: Introduce `sop-workspace.yaml` (and optional `extends:`) only when multiple projects share guardrails or constants.
- **Level 2 (Adaptive Stigmergic Routing)**: Append 1-line entries to `trails.log` as real-world successes, rate limits, or hard bans occur.

---

## 4. Empirical Evaluation

![Fig. 2: Controlled Blind A/B Empirical Evaluation of SOP.md v0.3](./docs/assets/sop-memory-graph-comparison.svg)

### Experiment 1: Flat Operational Folders vs. `SOP.md` DAG ($N = 27$ Real Docs, `251.7 KB`)

Two isolated same-model subagents executed 5 multi-step operational tasks (`20` scoring points) over an identical set of business rules and invariants. The `SOP.md` arm operated **purely by reading plain-text files without invoking any CLI script**, isolating the structural efficiency of the specification itself.

| Metric | Flat Folders (Baseline) | `SOP.md` Memory Graph | Relative Change |
| :--- | :---: | :---: | :---: |
| Total Blind-Test Context Read (`transcript_full`) | `309.1 KB` | **`57.3 KB`** | **`-81.5%`** (5.4×) |
| End-to-End Task Latency (5 Tasks) | `118 s` | **`58 s`** | **`-50.8%`** (2.0×) |
| File Lookups / Tool Calls | `27` (23 reads) | **`15`** (13 reads) | **`-44.4%`** |
| Cross-Session Resume Payload | `28.9 KB` | **`3.2 KB`** | **`-88.8%`** |
| Active Cross-Document Rule Conflicts | `5` | **`0`** | **`-100%`** |
| 20-Point Rule Recall Accuracy | `20 / 20` | **`20 / 20`** | Parity |

### Experiment 2: Explicit YAML Weights vs. `trails.log` Stigmergy (3-Era Amnesiac Relay, 185 Days)

Six isolated same-model subagents executed a 3-era amnesiac relay (`Day 1` $\to$ `Day 12` $\to$ `Day 185`) across 6 synthetic channels exhibiting hard bans, cooldown expiry, transient 502 errors, and 6-month inactivity.

| Cumulative Metric Across 3 Eras | Arm A (Explicit YAML Weights) | Arm B (`trails.log` Stigmergy) | Relative Change |
| :--- | :---: | :---: | :---: |
| Total Output Tokens (Reasoning + Edits) | `27,048` | **`13,995`** | **`-48.3%`** |
| File Write / Edit Operations | `18` | **`5`** | **`-72.2%`** |
| Static Station `.sop.md` Files Mutated | `5` | **`0`** | **`-100%`** |
| Total Write Payload Size | `14.3 KB` | **`3.3 KB`** | **`-76.9%`** |
| Total Tool Calls / Cumulative Latency | `55` / `153 s` | **`43`** / **`121 s`** | **`-21.8%` / `-20.9%`** |
| 185-Day Inactivity & Old-Ban Handling | Frozen at `0.72`; manual date math | Deterministic read-time decay | Zero drift |

> **Threats to Validity & Scope Limitations**: Experiment 1 evaluates a single real multi-project corpus ($N=27$ documents) under one model family; Experiment 2 uses a controlled 6-channel temporal simulation rather than a 6-month wall-clock longitudinal study. Results should be interpreted as controlled evidence of structural token and write-churn reduction rather than universal bounds across all models and domains.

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

### Zero-Dependency Reference CLI (`scripts/sop_cli.py`, Python 3 Stdlib Only)

```bash
# 1. Validate frontmatter schemas, unit links & RFC 2119 structural invariants
python3 scripts/sop_cli.py validate examples/

# 2. Static graph verification: DAG acyclicity, bind dataflow, mounts & env-SSOT drift
python3 scripts/sop_cli.py validate-graph examples/multi-project-network/sop-workspace.yaml

# 3. Intent-driven sparse activation + unfinished run.yaml resume + live trail smell
python3 scripts/sop_cli.py activate examples/multi-project-network/sop-workspace.yaml --query "software release"

# 4. Evaluate read-time half-life routing weights or append a 1-line footprint
python3 scripts/sop_cli.py smell examples/multi-project-network/sop-workspace.yaml
python3 scripts/sop_cli.py trail examples/multi-project-network/sop-workspace.yaml + release-mirror-a "Canary verified"

# 5. Inspect shared-node propagation radius or export Mermaid DAG topology
python3 scripts/sop_cli.py impact examples/multi-project-network/sop-workspace.yaml shared/privacy-sanitize
python3 scripts/sop_cli.py graph examples/multi-project-network/sop-workspace.yaml

# 6. Pre-commit sanitization audit (blocks leaked paths, secrets, profiles & personal emails)
python3 scripts/sop_cli.py sanitize .
```

### Reference Blueprints (`examples/`)
- [`examples/multi-project-network/`](./examples/multi-project-network/) — Cross-domain Procedural Memory Graph with shared nodes, `bind:`, `@mounts`, `run.yaml`, and `trails.log`.
- [`examples/financial-reconciliation/`](./examples/financial-reconciliation/) — Deterministic three-way ledger reconciliation and controller sign-off.
- [`examples/release-governance/`](./examples/release-governance/) — Build verification, canary health checks, rollback invariants, and release approval.
- [`examples/information-syndication/`](./examples/information-syndication/) — Multi-endpoint staging, asynchronous receipt backfill, and resource mutexes.

---

## 6. Theoretical Lineage & References

1. **Tulving, E. (1972).** *Episodic and semantic memory.* In E. Tulving & W. Donaldson (Eds.), *Organization of Memory* (pp. 381–403). Academic Press.
2. **Squire, L. R. (2004).** *Memory systems of the brain: A brief history and current perspective.* Neurobiology of Learning and Memory, 82(3), 171–177.
3. **Grassé, P.-P. (1959).** *La reconstruction du nid et les coordinations interindividuelles chez Bellicositermes natalensis et Cubitermes sp. La théorie de la stigmergie.* Insectes Sociaux, 6(1), 41–80.
4. **Tero, A., Takagi, S., Saigusa, T., Ito, K., Bebber, D. P., Fricker, M. D., Yumiki, K., Kobayashi, R., & Nakagaki, T. (2010).** *Rules for Biologically Inspired Adaptive Network Design.* Science, 327(5964), 439–442.
5. **Robinson, E. J. H., Jackson, D. E., Holcombe, M., & Ratnieks, F. L. W. (2005).** *Insect communication: 'No entry' signal in ant foraging.* Nature, 438(7067), 442.
6. **Bradner, S. (1997).** *Key words for use in RFCs to Indicate Requirement Levels.* IETF RFC 2119.

### Citation

```bibtex
@software{hu2026sopmd,
  author       = {Hu, Yuanbo},
  title        = {SOP.md: An Open Plain-Text Specification for Stateful Information Flows, Procedural Memory Graphs, and Stigmergic Trail Routing Across AI Agents},
  version      = {0.3.0},
  year         = {2026},
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.24857582},
  url          = {https://github.com/hooosberg/SOP.md}
}
```

---

## License

- **Specification, Schemas, Templates & Examples**: [CC BY 4.0](./LICENSE-SPEC) (Originated by Yuanbo Hu / [@Hooosberg](https://hooosberg.com)).
- **Reference CLI & Agent Skills (`scripts/`, `skills/`)**: [Apache License 2.0](./LICENSE-CODE).
