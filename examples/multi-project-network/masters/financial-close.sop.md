---
sop_version: "0.3"
id: network-financial-close
kind: master
title: Monthly Financial Close Flow (Shared Memory Network)
triggers: [finance, close, ledger, reconciliation, audit]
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

# Monthly Financial Close Flow (Shared Memory Network)

## Asset Mounts
- `@finance/SOP.md`

## Information Flow
1. Verify statement and invoice CSVs exist and record checksums via `sop://shared/integrity-audit` (in `env.default_currency`).
2. Record closing summary and backpropagate reconciliation exceptions via `sop://shared/change-digest` (slot-bound from `ledger_summary`).
3. Notice this internal flow mounts zero public-outbound units, isolating finance runs from external syndication noise.
