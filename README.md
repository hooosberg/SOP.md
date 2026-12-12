# SOP.md

[![PyPI](https://img.shields.io/pypi/v/sop-md.svg)](https://pypi.org/project/sop-md/) [![Spec Validation CI](https://github.com/hooosberg/SOP.md/actions/workflows/validate.yml/badge.svg)](https://github.com/hooosberg/SOP.md/actions/workflows/validate.yml) [![GitHub Marketplace](https://img.shields.io/badge/Marketplace-SOP.md%20Validator-blue.svg)](https://github.com/marketplace/actions/sop-md-validator-sanitizer) [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24857581.svg)](https://doi.org/10.5281/zenodo.24857581) [![SWH](https://archive.softwareheritage.org/badge/origin/https://github.com/hooosberg/SOP.md/)](https://archive.softwareheritage.org/browse/origin/directory/?origin_url=https://github.com/hooosberg/SOP.md) [![License: MIT](https://img.shields.io/badge/License-MIT-555555.svg)](https://github.com/hooosberg/SOP.md/blob/main/LICENSE)

**A Plain-Text Workflow Contract and Bounded Routing Specification for Multi-Step AI Agent Operations**

[**English**](https://github.com/hooosberg/SOP.md/blob/main/README.md) · [**简体中文**](https://github.com/hooosberg/SOP.md/blob/main/docs/README.zh-CN.md) · [**Whitepaper**](https://hooosberg.com/sop/?utm_source=sop_md&utm_medium=readme) · [**Specification (RFC 2119)**](https://github.com/hooosberg/SOP.md/blob/main/SPEC.md) · [**Schemas (`schema/`)**](https://github.com/hooosberg/SOP.md/tree/main/schema) · [**Iteration & Test Log**](https://github.com/hooosberg/SOP.md/blob/main/docs/ITERATION_LOG.md) · [**Changelog**](https://github.com/hooosberg/SOP.md/blob/main/docs/CHANGELOG.md) · [**Agent Index (`llms.txt`)**](https://github.com/hooosberg/SOP.md/blob/main/llms.txt) · [**Related: AgentLimb**](https://agentlimb.com/?utm_source=sop_md&utm_medium=readme) · [**Tedcub**](https://tedcub.hooosberg.com/?utm_source=sop_md&utm_medium=readme) · [**NeedleVox**](https://needlevox.hooosberg.com/?utm_source=sop_md&utm_medium=readme)

---

## 1. Core Idea & Position in the Stack

AI agent tooling already has conventions for **tool interfaces** (`MCP`), **stateless atomic capabilities** (`SKILL.md`), and **single-repository coding rules** (`AGENTS.md` / `CLAUDE.md`).

When solo developers or small teams run **multi-step, cross-session, and cross-project operations** (such as release governance, financial reconciliation, compliance checks, or multi-channel publishing), failures usually occur between those layers:
- Step contracts and shared guardrails drift out of sync across scattered folders;
- Irreversible actions lack explicit human approval stops (`human_signoff`);
- Multi-day tasks lose track of progress and blockers across sessions or clients;
- External endpoints hit rate limits, cooldowns, or permanent bans, tempting stateless agents either to retry dead targets blindly or to pollute static procedure files with transient status edits.

`SOP.md` separates these concerns into **three Git-native plain-text artifacts** paired with a zero-dependency Python 3.9+ standard-library CLI (`sop-md`):

```mermaid
flowchart LR
    WS["sop-workspace.yaml<br/>env · @mounts · registry · extends"] --> M["Master SOP (*.sop.md)<br/>ordered units + gate"]
    M --> S["Shared / Local Sub-SOPs<br/>guardrails · Field Notes · optional I/O"]
    S <--> RUN["runs/&lt;run_id&gt;/run.yaml<br/>optional cross-session checkpoint"]
    TR["trails.log (append-only)<br/>+ / - / x / ~ / ! half-life routing"] -. "read-time target check" .-> S
```

| Layer | Scope | Persistence Model | Role Alongside `SOP.md` |
| :--- | :--- | :--- | :--- |
| **`MCP`** / Function Calling | Tool, API, and GUI connectivity | Stateless calls | Defines *how* to call tools inside a step |
| **`SKILL.md`** | Single reusable atomic capability | Stateless instructions + scripts | [`skills/sop-runner/SKILL.md`](https://github.com/hooosberg/SOP.md/blob/main/skills/sop-runner/SKILL.md) bridges `SOP.md` into skill-capable agents |
| **`AGENTS.md` / `CLAUDE.md`** | Single-repository conventions | Always-on repo context | `SOP.md` adds cross-project `@mounts`/`extends:`, gated sequencing, and decaying target routing |
| **In-Session / CI Runners** | Single-session subagent fan-out or cloud Git triggers | Ephemeral or runner-scoped | `SOP.md` coordinates local human-gated flows across days and validates statically in CI |
| **`SOP.md`** | **Cross-session, multi-project gated workflows** | **Immutable `.sop.md` + optional `run.yaml` + append-only `trails.log`** | **Plain-file workflow contract and bounded routing layer** |

---

## 2. Conceptual Skeleton

### 2.1 Static Workflow Contracts & Thin Workspace Anchors
- **Workspace Hub & Thin Anchors (`sop-workspace.yaml`)**: Centralizes non-secret constants (`env`), maps `@alias/...` pointers to existing directories without reorganizing folders (`mounts`), and registers shared Sub-SOPs (`registry` via `sop://...`). Child project folders can place a 4-line **Thin Anchor** (`extends: "../hub/sop-workspace.yaml"`) to inherit parent `masters`, `registry`, `mounts`, and `trails.log` with zero duplication.
- **Master & Sub Procedures (`*.sop.md`)**:
  - Every procedure declares an explicit `gate` (`auto` | `checkpoint` | `human_signoff`).
  - `kind: sub` captures reusable domain steps (with optional `inputs`/`outputs` dataflow slots) or cross-cutting guardrails, plus a bounded `## Field Notes` section (`<= 12` `[verified: YYYY-MM]` operational lessons) shared across all Masters mounting that unit.
  - `kind: master` sequences an ordered `units:` list (with optional `bind:` slot remapping when artifact names differ across domains).

### 2.2 Optional Cross-Session Checkpoints (`run.yaml`)
- Single-session workflows require no state file ceremony. When a workflow spans multiple sessions or pauses at `human_signoff`, `runs/<run_id>/run.yaml` tracks `stage`, `status`, verified `artifacts`, and `blockers`. Completed batches move to `runs/archive/` so routine resume checks stay bounded.

### 2.3 Append-Only Time-Decaying Routing Log (`trails.log`)
- Operational endpoint outcomes are appended as single lines (`YYYY-MM-DD | <sym> | <target> | <note>`) without editing static `.sop.md` files. At read time, each entry contributes `s_i × 2^(-(t - t_i) / H_i)` with deterministic precedence (**`x` > `~` > `req:` > friction > faded > active**):

| Symbol | Meaning | Default Weight / Half-Life | Read-Time Routing Effect |
| :---: | :--- | :---: | :--- |
| **`+`** | Verified success | `+1.0` / `30 d` | Reinforces active targets; supersedes prior `x` vetoes or `~` cooldowns when chronologically newer |
| **`-`** | Mild friction | `-0.6` / `45 d` | Temporarily suppresses target while cumulative score `<= -0.15` |
| **`x`** | Hard veto | `-2.5` / `150 d` | Blocks automated routing until superseded by a newer verified `+`; prompts human re-check after 150 days |
| **`~`** | Cooldown / precondition | `until:YYYY-MM-DD` / `req:<cond>` | Pauses routing until date passes and surfaces `[PRECONDITION GATE]` until `req:` is verified |
| **`!`** | Transient incident | `0.0` (zero penalty) | Surfaces anti-bot / manual-submission / timeout notices without penalizing base score |

---

## 3. Quick Start & AI-Assisted Setup

### Let Your AI Agent Install & Configure Everything (Recommended)

Copy and paste this single prompt into **Claude Code, Cursor, Codex, Antigravity, Windsurf, or Zed**; any AI agent reading this repository will follow the 3-step setup below automatically:

```text
Install and configure SOP.md (https://github.com/hooosberg/SOP.md) for my workspace:
1. Install the `sop-runner` skill (`npx skills add hooosberg/SOP.md --skill sop-runner`, or copy `skills/sop-runner/SKILL.md` into my client's skills directory).
2. Register `sop-md` as a stdio MCP server (`uvx sop-md mcp`, or `pip install sop-md` + `sop-md mcp` if `uvx` is unavailable) in my client's MCP configuration.
3. Initialize either a standalone `SOP.md` (single workflow) or `sop-workspace.yaml` + `trails.log` (multi-project hub) from `templates/`, then verify with `uvx sop-md validate .` (or MCP `sop_validate_graph`).
```

**Exact MCP Config (for AI Agents & Manual Setup)**:
- **Claude Code CLI**: `claude mcp add sop-md -- uvx sop-md mcp`
- **Cursor / Antigravity / Windsurf / Claude Desktop / Codex (`mcpServers` JSON)**:
```json
{
  "mcpServers": {
    "sop-md": {
      "command": "uvx",
      "args": ["sop-md", "mcp"]
    }
  }
}
```
*(No `uvx`? Run `pip install sop-md` and change `"command"` to `"sop-md"` with `"args": ["mcp"]`.)*

### Reference CLI & Verification

```bash
# Workspace commands accept a file, a directory, or default to `.` (auto-discovering sop-workspace.yaml or standalone SOP.md upward):
uvx sop-md validate [--json]                # Validate *.sop.md frontmatter & unit links
uvx sop-md validate-graph [--json]          # Check DAG cycles, @mounts, extends:, run.yaml & dataflow contracts
uvx sop-md activate --query "release" [--json]  # Match Master SOP, surface @mounts, Field Notes & routing gates
uvx sop-md smell [--json]                   # Inspect read-time decayed routing states (--target / --limit)
uvx sop-md trail + mirror-eu "Verified ok"  # Safely append a 1-line outcome (+ / - / x / ~ / !)
uvx sop-md backprop . sop://unit --title "Tip" --note "Lesson"  # Atomically record a Field Note
uvx sop-md sanitize [--json]                # Lightweight pre-commit scan for home paths, token prefixes & emails
uvx sop-md mcp                              # Run zero-dependency stdio MCP server (sop_activate/smell/trail/backprop/validate_graph)

# Run the zero-dependency conformance, MCP & monkey-fuzz test suite locally:
python3 -m unittest discover -s tests -v
```

**Deterministic Host Hooks & GitHub Action CI Gate**:
- **Claude Code Hooks**: Ready-to-use deterministic `PreToolUse` hook template in [`integrations/claude-code/`](https://github.com/hooosberg/SOP.md/tree/main/integrations/claude-code) (consumes `sop-md smell --json` to block hard-inhibited `x` targets).
- **GitHub Actions**:
```yaml
- uses: hooosberg/SOP.md@v0.3.11
  with:
    path: "."
    workspace: "sop-workspace.yaml" # optional
    sanitize: "true"
```

**Reference Blueprints**: [`examples/multi-project-network/`](https://github.com/hooosberg/SOP.md/tree/main/examples/multi-project-network) · [`examples/financial-reconciliation/`](https://github.com/hooosberg/SOP.md/tree/main/examples/financial-reconciliation) · [`examples/release-governance/`](https://github.com/hooosberg/SOP.md/tree/main/examples/release-governance) · [`examples/information-syndication/`](https://github.com/hooosberg/SOP.md/tree/main/examples/information-syndication)

---

## 4. Integration Posture & Known Boundaries

- **Advisory Prompts vs. Deterministic Gates**: `SKILL.md` + `AGENTS.md` triggers keep trivial one-off prompts zero-overhead, **but prompt instructions are non-deterministic**. Enforce critical contract checks (`validate`, `validate-graph`, `sanitize`) deterministically in **GitHub Actions**, **Git pre-commit hooks**, or client lifecycle hooks (e.g., Claude Code hooks).
- **Project Maturity & YAML Subset**: `SOP.md` is an early living specification draft by a single author with one Python 3.9+ stdlib reference package ([`sop_md/`](https://github.com/hooosberg/SOP.md/tree/main/sop_md): `core/` kernel + `cli.py` & `mcp.py` entrypoints). To keep zero external dependencies, `sop_md` uses an indentation-based YAML subset parser tailored to `SOP.md` structures; pair [`schema/`](https://github.com/hooosberg/SOP.md/tree/main/schema) with standard JSON Schema Draft 2020-12 validators (`check-jsonschema`) when full YAML/Schema conformance is needed.
- **Trust & Hygiene Boundaries**: `trails.log` assumes a Git-reviewed local workspace; require `human_signoff` before recording `x` vetoes so untrusted external content cannot poison routing state. `sop-md sanitize` is a lightweight pre-commit hygiene check for accidental personal paths/emails/prefixes, not a replacement for `gitleaks` or `trufflehog`.

---

## Real-World Implementations (Built to Test This Theory)

People often ask what a plain-text workflow contract and time-decaying long-term memory look like beyond paper specifications. To pressure-test the `SOP.md` philosophy in everyday work, the author built **two native apps** directly on this long-term memory paradigm. Click an icon to see the theory running in production:

<table>
  <tr>
    <td width="50%" align="center" valign="top">
      <a href="https://tedcub.hooosberg.com/?utm_source=sop_md&utm_medium=readme">
        <img src="https://raw.githubusercontent.com/hooosberg/tedcub/main/docs/assets/tedcub-icon.png" alt="Tedcub" width="72" height="72" />
      </a><br />
      <strong><a href="https://tedcub.hooosberg.com/?utm_source=sop_md&utm_medium=readme">Tedcub</a></strong> · <a href="https://github.com/hooosberg/tedcub">GitHub</a><br />
      <sub>Open-Source Local-First Desktop Chat OS</sub><br /><br />
      <sub>Flagship desktop implementation of <code>SOP.md</code>. Turns sparse workflow activation, <code>trails.log</code> pitfall routing, segmented long-term memory, and explicit human approval gates into a multi-agent chat workbench with 10-second BYO-AI pairing.</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <a href="https://needlevox.hooosberg.com/?utm_source=sop_md&utm_medium=readme">
        <img src="https://raw.githubusercontent.com/hooosberg/NeedleVox-App/main/assets/app-icon.png" alt="NeedleVox" width="72" height="72" />
      </a><br />
      <strong><a href="https://needlevox.hooosberg.com/?utm_source=sop_md&utm_medium=readme">NeedleVox (轻声说)</a></strong> · <a href="https://github.com/hooosberg/NeedleVox-App">GitHub</a><br />
      <sub>4.7 MB Native macOS Offline Voice Input</sub><br /><br />
      <sub>Applies <code>SOP.md</code>'s plain-text state &amp; slime-mold time-decaying memory to voice coding. Replaces 2 GB local LLMs with a Lazy 3-Corpus memory (<code>raw</code> / <code>negative</code> / <code>positive</code>) that decays noise on disk and evolves via your external AI agent (~20 MB RAM).</sub>
    </td>
  </tr>
</table>

For browser actions inside SOP steps, pair with [AgentLimb](https://agentlimb.com/?utm_source=sop_md&utm_medium=readme) ([GitHub](https://github.com/hooosberg/AgentLimb), MIT open-source Chrome MCP); for recording crisp Mac walkthroughs and demos, see [LeanTake](https://leantake.hooosberg.com/?utm_source=sop_md&utm_medium=readme) (4.6 MB native screen recorder). Full specification notes and field write-ups live at [hooosberg.com/sop/](https://hooosberg.com/sop/?utm_source=sop_md&utm_medium=readme).

---

## 5. Iterative Engineering & Field-Testing Log

Rather than rewriting this core overview on every code iteration, or claiming generalized benchmark percentages before open-sourcing reproducible multi-model evaluation harnesses, each tagged release documents its **sanitized empirical findings, defect fixes, and fuzz/monkey-testing results** in [**`docs/ITERATION_LOG.md`**](https://github.com/hooosberg/SOP.md/blob/main/docs/ITERATION_LOG.md) and [**GitHub Releases**](https://github.com/hooosberg/SOP.md/releases):

| Release Tag | Primary Empirical / Testing Finding | Kernel Adjustment & Verification |
| :--- | :--- | :--- |
| [**`v0.3.11`**](https://github.com/hooosberg/SOP.md/blob/main/docs/ITERATION_LOG.md#v0311) | Live desktop-host production traces & self-debugging runs exposed two `[x]` guardrail defects: (1) naive substring matching across raw `tool_input` JSON false-blocked local code inspection, history/memory MCP queries, inline unit-test fixture strings, and unrelated site form fills; (2) single-item `[x]` blocks lacked explicit skip-not-abort semantics, causing external CLI hosts to terminate whole multi-step runs | Added zero-dependency action-intent `evaluate_tool_guard()` in `sop_md/core/trails.py` (quote-aware shell segmentation, URL host matching, internal/read-only tool exemptions, path-target protection, `action: "skip_target_only"`, `abort_run: false`); upgraded `integrations/claude-code/check_routing_gate.py`, `SPEC.md` §8.3, `SKILL.md` & MCP instructions; added intent-boundary + live hook subprocess test suite (**43 unit tests passing**, `sanitize` CLEAN) |
| [**`v0.3.10`**](https://github.com/hooosberg/SOP.md/blob/main/docs/ITERATION_LOG.md#v0310) | Multi-turn agent stress tests exposed ~70% false Master SOP activation on generic software queries (shared stopword/CJK bigram collisions) and a read-only gap in `run.yaml` MCP/CLI lifecycle updates | Upgraded `score_master_intent()` with phrase cohesion, ASCII word boundaries, bilingual generic stopword filtering & minimum activation threshold (`MIN_ACTIVATE_SCORE=3`); added atomic `init-run`/`update-run` CLI commands and `sop_init_run`/`sop_update_run` MCP tools (7 tools total); added `.gitignore` isolation for host-level `/hot-context.yaml` (**40 unit tests passing**, `sanitize` CLEAN) |
| [**`v0.3.9`**](https://github.com/hooosberg/SOP.md/blob/main/docs/ITERATION_LOG.md#v039) | Deep audit uncovered diamond `extends:` overwrite bug, numbered `## 4. Field Notes` regex miss, Python 3.11+ loose ISO date writes, `sanitize` `.env`/`.toml`/non-UTF-8 gaps, empty `artifacts:` schema error, PyPI relative 404 links & incomplete sdist | Fixed all 6 kernel/sanitizer bugs, aligned all 4 reference examples & `templates/trails.log`, migrated to PEP 639 + `MANIFEST.in` self-testing sdist, converted PyPI README to absolute links, and added automated cross-file version & distribution consistency guards |
| [**`v0.3.8`**](https://github.com/hooosberg/SOP.md/blob/main/docs/ITERATION_LOG.md#v038) | Single 2,908-line legacy monolith coupled protocol core with MCP transport state; root directory mixed duplicate `scripts/` and auxiliary docs | Split into `sop_md/core/` (6 pure kernel modules) + flat `sop_md/cli.py` & `sop_md/mcp.py`, removed `scripts/`, grouped auxiliary docs in `docs/`, added AST core-boundary & zero-broken-link guards (**29 passing tests**) |
| [**`v0.3.7`**](https://github.com/hooosberg/SOP.md/blob/main/docs/ITERATION_LOG.md#v037) | Post-restart cold-start MCP audit exposed one-way `roots` handling, `SOP_WORKSPACE` file preemption & cross-chat workspace bleed, and `query="*"` catalog probes returning `isError: true` | Added MCP `2024-11-05` bidirectional `roots/list` + atomic replacement, strict `explicit -> cwd -> mcp_roots -> env:SOP_WORKSPACE` precedence with `workspace_source`, zero-error `sop_activate` catalog bootstrap (`ok: true`), Windows URI fix & 25 passing tests |
| [**`v0.3.6`**](https://github.com/hooosberg/SOP.md/blob/main/docs/ITERATION_LOG.md#v036) | GUI MCP hosts spawn in `/` cwd; multi-project `trails.log` inflated `activate` payloads; `sop://` map-key colon split & 16-thread concurrency/protocol fuzzing | Added MCP `roots` + Level-0 `SOP.md` auto-discovery, scoped `routing_guardrails` (-58% MCP payload), hybrid token + CJK 2-gram matcher with `[MISS]` catalog, `sop_backprop`, dual `NDJSON`/`Content-Length` framing & 22-test chaos suite |
| [**`v0.3.5`**](https://github.com/hooosberg/SOP.md/blob/main/docs/ITERATION_LOG.md#v035) | Official MCP Registry requires a root `server.json` manifest and PyPI README ownership marker (`mcp-name:`) | Added live-validated `server.json` (`io.github.hooosberg/sop-md`, `uvx sop-md mcp`) and PyPI ownership marker for Official MCP Registry publishing |
| [**`v0.3.4`**](https://github.com/hooosberg/SOP.md/blob/main/docs/ITERATION_LOG.md#v034) | Cold-start standards audit flagged `action.yml` CWE-78 interpolation, `NOASSERTION` license metadata, cross-file `trails.log` ordering bug, `run.yaml` parser mismatch, and missing machine interfaces | Unified root **MIT `LICENSE`**; `env:`-safe `action.yml`; sorted chronological trail replay & locked appends; `schema/sop-run.schema.json`; **`--json` CLI, zero-dep `sop-md mcp` stdio server & Claude Code Hook**; Draft 2020-12 CI conformance |
| [**`v0.3.3`**](https://github.com/hooosberg/SOP.md/blob/main/docs/ITERATION_LOG.md#v033) | Thin-anchor `extends:` missed parent `masters`; `x -> +` recovery left `-2.5` residual score deadlock; ceremonial I/O fields & full-tree scan friction | Full Thin-Anchor inheritance & upward `.` discovery; chronological `(date, seq)` state resets; optional guardrail I/O; **11-suite stdlib conformance & 1,300+ round monkey/fuzz tests** |
| [**`v0.3.2`**](https://github.com/hooosberg/SOP.md/blob/main/docs/ITERATION_LOG.md#v032) | Line-by-line documentation audit against the reference CLI; ecosystem packaging & permanent archival | Removed unverified local sandbox numbers; added explicit threat/parser boundaries; published PyPI (`sop-md`), GitHub Action, Zenodo Concept DOI & Software Heritage snapshot |
| [**`v0.3.1`**](https://github.com/hooosberg/SOP.md/blob/main/docs/ITERATION_LOG.md#v031) | Manual `trails.log` appends caused column/blank-line drift; date-only cooldowns lacked readiness conditions | Single-syscall `O_APPEND` atomic `trail` writes, `req:<cond>` precondition gates, and `[TRAIL-LINT]` checks |
| [**`v0.3.0`**](https://github.com/hooosberg/SOP.md/blob/main/docs/ITERATION_LOG.md#v030) | Cross-folder `registry` duplication and static YAML weight churn | Introduced `extends:` workspace inheritance and append-only 5-symbol `trails.log` half-life routing |

---

## 6. Citation & License

```bibtex
@software{hooosberg2026sopmd,
  author       = {Hooosberg},
  title        = {SOP.md: A Plain-Text Workflow Contract and Bounded Routing Specification for Multi-Step AI Agent Operations},
  year         = {2026},
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.24857581},
  url          = {https://github.com/hooosberg/SOP.md}
}
```

Licensed under the **[MIT License](https://github.com/hooosberg/SOP.md/blob/main/LICENSE)** (covering the specification, JSON Schemas, templates, examples, reference CLI, tests, agent skill, MCP bridge, hooks, and GitHub Action).

<!-- mcp-name: io.github.hooosberg/sop-md -->
