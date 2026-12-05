---
sop_version: "0.1"
id: normalize-records
kind: sub
title: "Statement & Invoice Schema Normalization Unit"
inputs:
  - bank_statement_csv
  - invoice_register_csv
outputs:
  - normalized_ledger_json
gate: auto
status: active
last_verified: "2026-12-05"
---

# Statement & Invoice Schema Normalization Unit

## 1. Data Contract

- **Inputs**: Raw CSV exports with institution-specific date formats, currency symbols, and header encodings.
- **Output (`normalized_ledger_json`)**: Canonical UTF-8 JSON records with ISO-8601 dates (`YYYY-MM-DD`), ISO-4217 currency codes, and string-encoded exact decimals.

## 2. Invariants & Constraints

- Monetary values **MUST** be parsed as exact decimal strings; binary floating-point conversion (`float`) **MUST NOT** be used at any step.
- Row count and sum of raw inputs **MUST** equal row count and sum of normalized output before advancing.

## 3. Procedure

1. Detect character encoding and strip byte-order marks (BOM) or thousands separators.
2. Normalize transaction timestamps to the organization's fiscal timezone.
3. Verify pre-normalization vs. post-normalization control totals and write `normalized_ledger_json` to `run.yaml`.

## 4. Field Notes (Living Tacit Knowledge)

- **UTF-8-SIG & Quoted Negatives**: Several commercial bank CSV exports wrap debit amounts in parentheses `(1,250.00)` instead of leading minus signs `-1250.00`. Parse parenthesized amounts explicitly as negative decimals.

## 5. Verification Checklist

- [ ] Zero rows dropped during normalization.
- [ ] Exact decimal sum matches source CSV control total.
