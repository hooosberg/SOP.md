---
sop_version: "0.1"
id: three-way-match
kind: sub
title: "Decimal Three-Way Matching & Exception Staging Unit"
inputs:
  - normalized_ledger_json
outputs:
  - reconciliation_report_md
  - staged_closing_journal_json
gate: human_signoff
status: active
last_verified: "2026-12-05"
---

# Decimal Three-Way Matching & Exception Staging Unit

## 1. Data Contract

- **Input**: `normalized_ledger_json` containing standardized bank lines and invoice records.
- **Outputs**: Human-readable variance audit (`reconciliation_report_md`) and unposted journal entries (`staged_closing_journal_json`).

## 2. Invariants & Constraints

- Unexplained variances (`!= 0.00`) **MUST** be isolated under an explicit suspense/exception section and **MUST NOT** be auto-written off.
- Closing journals **MUST** remain in `staged` status until `human_signoff` is recorded by the financial reviewer.

## 3. Procedure

1. Match bank settlement lines against invoice IDs and counterparty references.
2. Separate gateway processing fees into distinct fee line items where supported by fee schedule rules.
3. Generate `reconciliation_report_md` and `staged_closing_journal_json`, then halt at `human_signoff`.

## 4. Field Notes (Living Tacit Knowledge)

- **T+2 Month-End Settlement Boundary**: Settlements arriving on business days 1–2 of month `M+1` frequently clear invoices dated on the last day of month `M`. Check the `T+2` clearing window before classifying an invoice as unpaid.

## 5. Verification Checklist

- [ ] Matched total + Fee total + Isolated exceptions == Raw statement total (`0.00` unattributed drift).
- [ ] Paused in `staged_for_signoff` awaiting human reviewer approval.
