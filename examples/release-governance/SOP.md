---
sop_version: "0.3"
id: release-governance
kind: master
title: "Production Software Release & Rollback Governance Flow"
summary: Software engineering flow coupling build verification, migration safety checks, and release manager sign-off.
gate: human_signoff
state_file: runs/{run_id}/run.yaml
inputs:
  - release_candidate_sha
  - migration_manifest
outputs:
  - preflight_dossier_md
  - production_release_record
units:
  - units/preflight-verify.sop.md
  - units/canary-evaluate.sop.md
last_verified: "2026-12-05"
---

# Production Software Release & Rollback Governance Flow

## 1. Objective & Information Boundary

- **Domain**: Software Engineering, DevOps & Change Management (demonstrating how `SOP.md` orchestrates multi-gate engineering flows alongside atomic coding `SKILL.md` tools).
- **Inputs**: Immutable commit/artifact digest (`release_candidate_sha`) and schema change manifest (`migration_manifest`).
- **Deliverables**: Verified preflight dossier (`preflight_dossier_md`) and signed-off release record (`production_release_record`).

## 2. Information-Flow Topology

1. `01_preflight`: Execute [`units/preflight-verify.sop.md`](./units/preflight-verify.sop.md) (`gate: checkpoint`).
2. `02_canary`: Execute [`units/canary-evaluate.sop.md`](./units/canary-evaluate.sop.md) (`gate: human_signoff`).
3. `03_promote_or_rollback`: Upon release manager sign-off, promote traffic to `100%` or execute rollback plan; record final digest in `run.yaml`.

## 3. Unit Coupling Table

| Stage | Sub-SOP | `inputs` | `outputs` | Gate |
| :--- | :--- | :--- | :--- | :--- |
| `01_preflight` | [`units/preflight-verify.sop.md`](./units/preflight-verify.sop.md) | `release_candidate_sha`, `migration_manifest` | `verified_artifact_digest`, `rollback_sql_verified` | `checkpoint` |
| `02_canary` | [`units/canary-evaluate.sop.md`](./units/canary-evaluate.sop.md) | `verified_artifact_digest`, `rollback_sql_verified` | `preflight_dossier_md`, `production_release_record` | `human_signoff` |
