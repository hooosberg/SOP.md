# `SOP.md` Specification (v0.1)

- **Version**: `0.1.0`
- **Status**: Draft / Living Standard
- **Originated by**: Yuanbo Hu ([@Hooosberg](https://hooosberg.com))
- **License**: CC BY 4.0

---

## 1. Philosophy & Scope: Actions vs. Information Flow

Existing AI agent standards focus primarily on **atomic actions and tool capabilities**:
- **`MCP`** standardizes how agents connect to external tools and data interfaces.
- **`SKILL.md`** standardizes stateless capabilities—*how to execute an isolated technical action* (e.g., parse a PDF, run a linter, render a chart).

However, real-world work across finance, accounting, banking, engineering release management, legal review, and general operations is governed not just by isolated capabilities, but by **structured information flow** and **local tacit knowledge**:
- How information transforms from raw upstream inputs into verified downstream deliverables;
- How a **Master SOP** loosely couples with modular **Sub-SOPs** regardless of whether each unit runs on local files, CLI scripts, internal databases, or GUIs;
- Where automated processing must pause for **human sign-off** (`human_signoff`);
- How edge cases discovered through long-term practice are recorded locally like a **living operational wiki**.

`SOP.md` defines a minimal, domain-agnostic Markdown + YAML specification for structuring, coupling, and evolving stateful procedures across any industry or execution environment.

The key words **MUST**, **MUST NOT**, **REQUIRED**, **SHALL**, **SHALL NOT**, **SHOULD**, **SHOULD NOT**, **RECOMMENDED**, **MAY**, and **OPTIONAL** in this document and in compliant `.sop.md` files are to be interpreted as described in [RFC 2119](https://datatracker.ietf.org/doc/html/rfc2119).

---

## 2. Universal Coupling Model

`SOP.md` achieves cross-domain robustness through **loose coupling via explicit data contracts**. A Master SOP does not dictate *what tool* a Sub-SOP uses internally; the two bind strictly through four orthogonal interfaces:

1. **`inputs` (Upstream Information Contract)**: Named data items or artifacts that MUST exist in the run state before a unit starts.
2. **`outputs` (Downstream Deliverable Contract)**: Named, verifiable artifacts or state fields written back upon completion.
3. **`gate` (Accountability Boundary)**:
   - `auto`: Proceeds automatically once verification checks pass;
   - `checkpoint`: Proceeds while persisting an immutable audit snapshot;
   - `human_signoff`: Halts in a `staged` state until an authorized human verifies and approves the transition.
4. **`state_file` (`run.yaml` Shared Information Bus)**: A plain-text YAML state record tracking active stage, resolved artifacts, sign-off status, and blockers across sessions or different AI hosts.

Because every node exposes the same `{inputs -> gate -> outputs}` contract, hierarchies are **recursively composable**: a node inside a `master` SOP MAY point to a leaf `sub` SOP or to another departmental `master` SOP.

---

## 3. Directory Layout & File Naming

```text
<procedure-root>/
├── SOP.md                        # Master SOP: top-level information-flow topology
├── units/                        # Modular Sub-SOPs: loosely coupled procedural units
│   ├── <unit-a>.sop.md
│   └── <unit-b>.sop.md
└── runs/                         # Persistent state instances (one folder per batch/case)
    └── <run-id>/
        └── run.yaml              # Shared state bus & audit trail
```

All `SOP.md` and `*.sop.md` files MUST use UTF-8 encoding and begin with a YAML frontmatter block validated against [`schema/sop-frontmatter.schema.json`](./schema/sop-frontmatter.schema.json).

---

## 4. Master SOP Specification (`kind: master`)

A Master SOP defines the end-to-end information flow, dependency graph, and governance gates.

### Frontmatter Schema

| Field | Required | Description |
| :--- | :--- | :--- |
| `sop_version` | **Yes** | Specification version (`"0.1"`). |
| `id` | **Yes** | Unique lowercase kebab-case identifier (`^[a-z0-9]+(-[a-z0-9]+)*$`). |
| `kind` | **Yes** | Must be `"master"`. |
| `title` | **Yes** | Human-readable procedure title. |
| `gate` | **Yes** | Highest governance gate required (`auto`, `checkpoint`, or `human_signoff`). |
| `state_file` | **Yes** | Relative path template for run state (e.g., `runs/{run_id}/run.yaml`). |
| `units` | **Yes** | Non-empty array of relative paths to child `.sop.md` files (`sub` or nested `master`). |
| `inputs` | No | Array of initial pipeline input keys. |
| `outputs` | No | Array of final pipeline deliverable keys. |
| `summary` | No | Concise description (`<= 500` chars) for progressive context loading. |
| `last_verified` | No | ISO-8601 date (`YYYY-MM-DD`). |

### Recommended Body Sections
1. **Objective & Information Boundary**: Entry trigger, initial inputs, and final deliverables.
2. **Information-Flow Topology**: Sequential, parallel, or conditional stage graph matching `run.yaml -> stage`.
3. **Temporal Causality Rules**: Classification of data availability across stages:
   - *Pre-known*: Fixed prior to execution;
   - *Derived in-flight*: Computed or assigned by intermediate units;
   - *Post-signoff feedback*: External receipts/IDs available only after human sign-off (upstream stages MUST NOT deadlock waiting for post-signoff values).
4. **Unit Coupling Table**: Mapping of stages to Sub-SOPs, required `inputs`, produced `outputs`, and `gate` policies.

---

## 5. Sub-SOP Specification (`kind: sub`)

A Sub-SOP encapsulates a single cohesive operational responsibility and its accumulated local domain knowledge.

### Frontmatter Schema

| Field | Required | Description |
| :--- | :--- | :--- |
| `sop_version` | **Yes** | Specification version (`"0.1"`). |
| `id` | **Yes** | Unique lowercase kebab-case identifier. |
| `kind` | **Yes** | Must be `"sub"`. |
| `title` | **Yes** | Human-readable unit title. |
| `inputs` | **Yes** | Array of required upstream input keys read from `run.yaml`. |
| `outputs` | **Yes** | Array of deliverable keys written to `run.yaml` upon completion. |
| `gate` | **Yes** | `auto`, `checkpoint`, or `human_signoff`. |
| `resources` | No | Optional shared-resource concurrency hints (`isolation`, `mutex`). |
| `status` | No | `active` (default), `experimental`, or `deprecated`. |
| `last_verified` | No | ISO-8601 date (`YYYY-MM-DD`). |

### Required Body Pillars
1. **Data Contract (`Inputs` -> `Outputs`)**: Format, schema, or precision expectations for incoming and outgoing artifacts.
2. **Invariants & Constraints**: Non-negotiable domain rules, precision tolerances, or regulatory limits expressed with RFC 2119 keywords (`MUST`, `MUST NOT`, `SHOULD`).
3. **Procedure**: Step-by-step transformation or operational logic (agnostic to whether executed via local scripts, spreadsheets, APIs, CLI, or GUI).
4. **Field Notes (Living Tacit Knowledge)**: Edge cases, domain exceptions, data anomalies, or system quirks captured from real-world practice and maintained like a living wiki.
5. **Verification & Sign-off**: Deterministic checks (reconciliation balances, schema assertions, read-back checks) required before marking outputs ready or requesting `human_signoff`.

---

## 6. Shared State Bus (`run.yaml`)

```yaml
sop_id: monthly-financial-close
run_id: 2026-12_period-close
stage: 03_signoff_pending
status: staged_for_signoff      # running | staged_for_signoff | blocked | completed
created_at: "2026-12-05T09:00:00Z"
updated_at: "2026-12-05T09:45:00Z"

artifacts:
  raw_bank_ledger: "./inputs/bank_2026_11.csv"
  invoice_register: "./inputs/invoices_2026_11.csv"
  normalized_entries: "./runs/2026-12_period-close/normalized.json"
  reconciliation_report: "./runs/2026-12_period-close/reconciliation.md"
  unmatched_count: 0

units:
  normalize-ledgers:
    status: completed
    gate: auto
  three-way-match:
    status: staged_for_signoff
    gate: human_signoff
    notes: "100% matched to exact cent; awaiting controller sign-off."

blockers: []
```

---

## 7. Resource Concurrency & Sanitization

1. **Optional Resource Mutex (`resources`)**: Stateless local transformations require no locks and run concurrently. When multiple units share a stateful resource (e.g., a local ledger database, hardware test bench, or interactive GUI session), units MAY declare `isolation: dedicated_slot` and `mutex: <lock_name>` to serialize exclusive access cleanly.
2. **Living Wiki Evolution**: Operators continuously refine `Field Notes` and revision logs in place as domain rules evolve, keeping private institutional knowledge portable in plain text.
3. **Privacy Hygiene**: Shared or version-controlled `.sop.md` templates MUST NOT embed personal home paths (`/Users/<realname>/`), credentials, keys, or confidential customer/financial records.
