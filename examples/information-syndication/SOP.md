---
sop_version: "0.3"
id: information-syndication
kind: master
title: "Multi-Endpoint Information Staging & Receipt Backfill Flow"
summary: Cross-system flow illustrating temporal causality (pre-known source vs. post-signoff receipts) and shared resource mutexes.
gate: human_signoff
state_file: runs/{run_id}/run.yaml
inputs:
  - primary_bulletin_md
  - canonical_record_url
outputs:
  - staged_draft_ref
  - endpoint_receipt_map
units:
  - units/stage-endpoint.sop.md
last_verified: "2026-12-05"
---

# Multi-Endpoint Information Staging & Receipt Backfill Flow

## 1. Objective & Temporal Causality

Demonstrates how `SOP.md` prevents circular deadlocks when synchronizing announcements, regulatory notices, or documentation across multiple internal/external endpoints:

1. **Tier 1 (Pre-known)**: `canonical_record_url` is established first (`01_establish_source`) so downstream summaries reference a valid source.
2. **Tier 2 (In-flight Staged)**: [`units/stage-endpoint.sop.md`](./units/stage-endpoint.sop.md) prepares unsubmitted drafts across endpoints (`02_stage_endpoints`) without waiting for final external receipt IDs.
3. **Tier 3 (Post-Signoff Backfill)**: Only after `03_human_signoff` releases the staged notices are final external receipt IDs written back into `endpoint_receipt_map` (`04_backfill`).

## 2. Unit Coupling Table

| Stage | Sub-SOP | `inputs` | `outputs` | Gate |
| :--- | :--- | :--- | :--- | :--- |
| `02_stage_endpoints` | [`units/stage-endpoint.sop.md`](./units/stage-endpoint.sop.md) | `primary_bulletin_md`, `canonical_record_url` | `staged_draft_ref`, `endpoint_receipt_map` | `human_signoff` |
