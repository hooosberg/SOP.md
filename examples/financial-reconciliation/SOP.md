---
sop_version: "0.3"
id: financial-reconciliation
kind: master
title: "Monthly Ledger Three-Way Reconciliation & Closing Flow"
summary: Domain-agnostic finance & accounting flow coupling local record normalization, decimal matching, and controller sign-off.
gate: human_signoff
state_file: runs/{run_id}/run.yaml
inputs:
  - bank_statement_csv
  - invoice_register_csv
outputs:
  - reconciliation_report_md
  - staged_closing_journal_json
units:
  - units/normalize-records.sop.md
  - units/three-way-match.sop.md
last_verified: "2026-12-05"
---

# Monthly Ledger Three-Way Reconciliation & Closing Flow

## 1. Objective & Information Boundary

- **Domain**: Finance, Accounting & Internal Audit (100% local file or ERP ledger compatible).
- **Initial Inputs**: Raw bank/settlement statement (`bank_statement_csv`) and issued invoice register (`invoice_register_csv`).
- **Deliverables**: Exact-cent reconciliation report (`reconciliation_report_md`) and unposted closing journal (`staged_closing_journal_json`).

## 2. Information-Flow Topology

```mermaid
flowchart LR
    I["Inputs<br/>Statement + Invoices"] --> S1["01_normalize<br/>units/normalize-records.sop.md (auto)"]
    S1 --> S2["02_match<br/>units/three-way-match.sop.md (human_signoff)"]
    S2 --> S3{"03_controller_signoff<br/>Human Financial Controller"}
    S3 --> O["Committed Period Archive"]
```

## 3. Unit Coupling Table

| Stage | Sub-SOP | `inputs` | `outputs` | Gate |
| :--- | :--- | :--- | :--- | :--- |
| `01_normalize` | [`units/normalize-records.sop.md`](./units/normalize-records.sop.md) | `bank_statement_csv`, `invoice_register_csv` | `normalized_ledger_json` | `auto` |
| `02_match` | [`units/three-way-match.sop.md`](./units/three-way-match.sop.md) | `normalized_ledger_json` | `reconciliation_report_md`, `staged_closing_journal_json` | `human_signoff` |
