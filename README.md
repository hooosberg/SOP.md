# SOP.md

A domain-agnostic, plain-text open specification for structuring **stateful information flows**, **loosely coupled procedures**, and **local tacit knowledge** across AI agents.

[**English**](./README.md) · [**简体中文**](./README.zh-CN.md) · [**Specification**](./SPEC.md) · [**JSON Schema**](./schema/sop-frontmatter.schema.json) · [**Governance Charter**](./SAFETY_AND_COMPLIANCE.md) · [**Contributing**](./CONTRIBUTING.md) · [**Changelog**](./CHANGELOG.md)

> **`MCP` connects interfaces. `SKILL.md` encapsulates atomic capabilities. `SOP.md` structures how information flows across procedures.**

---

## Why `SOP.md`?

Current AI agent standards focus primarily on **capability encapsulation**—teaching an agent *how to execute a single technical action* (`SKILL.md`) or *how to call an external tool* (`MCP`).

Yet across virtually every domain—**financial auditing, banking compliance, accounting closes, software release engineering, legal review, and business operations**—real work is defined not by isolated actions, but by **information flow and procedural coupling**:

1. **Capabilities are public; procedures are local tacit knowledge.** Foundation models can pre-train public skills (writing SQL, parsing PDFs, running tests), but no AI vendor can pre-train *your organization's internal rules*: how upstream dossiers transform into downstream sign-off sheets, what edge cases occur in your ledgers, or where human authority is legally required.
2. **Loose coupling requires explicit data contracts.** A robust workflow shouldn't break when one step changes from a local script to a spreadsheet, an ERP database, or a web interface. As long as a unit's `inputs`, `outputs`, and `gate` remain intact, the master pipeline stays rock-solid.
3. **Long-running flows need portable state & living memory.** Complex procedures span sessions, tools, and human review cycles (`run.yaml`), while domain exceptions accumulate over time like an **internal living wiki** (`Field Notes`).

`SOP.md` complements `AGENTS.md` and `SKILL.md` by providing the missing **information-flow and procedural coordination layer** in pure, Git-native Markdown + YAML.

---

## Architectural Separation of Concerns

| Standard | Abstraction Unit | Primary Concern | Knowledge Ownership | State Model |
| :--- | :--- | :--- | :--- | :--- |
| **`MCP`** | Interface | Tool & resource connectivity | Protocol / integration | Request–response |
| **`SKILL.md`** | **Node (Action)** | *How to perform an atomic capability* | Public / reusable | Stateless |
| **`SOP.md`** | **Graph (Flow)** | *How information & accountability flow across units* | **Local / organizational practice** | **Stateful (`run.yaml`) + Living Wiki** |

---

## Universal Coupling Architecture

```mermaid
flowchart LR
    BUS[("Shared State Bus<br/>run.yaml")]
    M["Master SOP (kind: master)<br/>Topology · Causality · Governance"]
    U1["Sub-SOP A (kind: sub)<br/>e.g. Local Data / Script"]
    U2["Sub-SOP B (kind: sub)<br/>e.g. Code / DB / Audit"]
    U3["Sub-SOP C (kind: sub)<br/>e.g. Desktop / Web System"]

    M == "inputs contract" ==> U1
    M == "inputs contract" ==> U2
    M == "inputs contract" ==> U3
    U1 -. "outputs + gate" .-> BUS
    U2 -. "outputs + gate" .-> BUS
    U3 -. "outputs + gate" .-> BUS
    BUS == "stage transition" ==> M
```

### Five Orthogonal Primitives
1. **Composable `master` & `sub` Hierarchy**: A `master` SOP routes information across modular `sub` SOPs (or nested `master` SOPs), isolating global flow topology from local execution mechanics.
2. **Explicit `inputs` -> `outputs` Contracts**: Every unit declares exact incoming dependencies and outgoing artifacts, eliminating hidden side effects and LLM context drift.
3. **Portable State Bus (`run.yaml`)**: Persists active stage, artifact paths, and sign-off status in plain YAML so workflows resume cleanly across sessions or different agent clients.
4. **Tiered Accountability Gates (`gate`)**: Built-in support for `auto`, `checkpoint` (audit snapshot), and `human_signoff` (hard pause before irreversible financial, production, legal, or external actions).
5. **Living `Field Notes` (Tacit Knowledge Wiki)**: Each Sub-SOP maintains an evolving record of domain edge cases, anomalies, and operational lessons discovered in practice.

---

## Minimal Example (Domain-Agnostic)

### Master SOP (`SOP.md`)

```markdown
---
sop_version: "0.1"
id: monthly-financial-close
kind: master
title: Monthly Ledger Reconciliation & Sign-Off
gate: human_signoff
state_file: runs/{run_id}/run.yaml
inputs: [bank_statement_csv, invoice_register_csv]
outputs: [reconciled_ledger_json, discrepancy_report_md]
units:
  - units/normalize-records.sop.md
  - units/three-way-match.sop.md
---

# Monthly Ledger Reconciliation & Sign-Off

## Information Flow
1. `01_normalize`: Run `units/normalize-records.sop.md` (`gate: auto`) -> emits `normalized_entries`.
2. `02_reconcile`: Run `units/three-way-match.sop.md` (`gate: human_signoff`) -> emits `reconciliation_summary` and `discrepancy_report_md`.
3. `03_close`: Upon controller sign-off, lock period artifacts in `run.yaml`.
```

### Sub-SOP (`units/three-way-match.sop.md`)

```markdown
---
sop_version: "0.1"
id: three-way-match
kind: sub
title: Statement-to-Invoice Three-Way Matching
inputs: [normalized_entries, invoice_register_csv]
outputs: [reconciliation_summary, discrepancy_report_md]
gate: human_signoff
---

# Statement-to-Invoice Three-Way Matching

## Invariants
- Monetary comparisons MUST use exact decimal arithmetic (MUST NOT float-round).
- Any variance > 0.00 MUST be isolated in `discrepancy_report_md` rather than auto-adjusted.

## Field Notes (Living Knowledge)
- **Cross-Month Settlement Lag**: Card settlements cleared on the 1st business day of month M+1 carry month M invoice dates; check settlement T+2 window before flagging as missing.
```

---

## Quick Start

### 1. Drop-In Agent Integration
Copy [`skills/sop-runner/SKILL.md`](./skills/sop-runner/SKILL.md) into `.agents/skills/sop-runner/SKILL.md` (or `.claude/skills/sop-runner/SKILL.md`). Any `SKILL.md`-compatible agent (Claude Code, OpenAI Codex, Google Antigravity, Cursor, WorkBuddy) immediately gains native support for executing, resuming, and co-evolving `SOP.md` graphs.

### 2. Reference Blueprints Across Domains
Explore [`examples/`](./examples/) to see the exact same coupling specification applied across three distinct domains:
- [`examples/financial-reconciliation/`](./examples/financial-reconciliation/) — **Finance & Accounting**: Pure local CSV normalization, decimal three-way matching, and controller sign-off.
- [`examples/release-governance/`](./examples/release-governance/) — **Software Engineering**: Pre-flight build verification, canary health checks, rollback invariants, and release approval.
- [`examples/information-syndication/`](./examples/information-syndication/) — **Cross-System Operations**: Multi-endpoint staging, asynchronous receipt backfill, and shared resource mutexes.

### 3. Validate & Sanitize (Pure Python 3 Stdlib, Zero Dependencies)

```bash
# Validate SOP frontmatter contracts, unit links, RFC 2119 invariants, and governance gates
python3 scripts/sop_cli.py validate examples/

# Scan before committing/sharing to ensure zero leaked local paths, secrets, or private emails
python3 scripts/sop_cli.py sanitize .

# Initialize a new stateful run.yaml instance from any Master SOP
python3 scripts/sop_cli.py init-run examples/financial-reconciliation/SOP.md --name "2026-11-close"
```

---

## License

- **Specification, Schema, Templates & Examples**: [CC BY 4.0](./LICENSE-SPEC) (Originated by Yuanbo Hu / [@Hooosberg](https://hooosberg.com)).
- **Scripts & Integration Tooling (`scripts/`, `skills/`)**: [Apache License 2.0](./LICENSE-CODE).
