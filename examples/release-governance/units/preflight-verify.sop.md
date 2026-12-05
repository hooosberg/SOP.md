---
sop_version: "0.2"
id: preflight-verify
kind: sub
title: "Artifact Integrity & Backward-Compatible Migration Check"
inputs:
  - release_candidate_sha
  - migration_manifest
outputs:
  - verified_artifact_digest
  - rollback_sql_verified
gate: checkpoint
status: active
last_verified: "2026-12-05"
---

# Artifact Integrity & Backward-Compatible Migration Check

## 1. Data Contract

- **Inputs**: Git commit SHA (`release_candidate_sha`) and database migration files (`migration_manifest`).
- **Outputs**: Reproducible build digest (`verified_artifact_digest`) and verified down-migration status (`rollback_sql_verified`).

## 2. Invariants & Constraints

- Database migrations deployed ahead of full rollout **MUST** remain backward-compatible with the currently running `N-1` application version (`MUST NOT` drop or rename live columns in the same release).
- Every forward migration **MUST** have a tested reversible rollback script before advancing.

## 3. Procedure

1. Verify CI test suite, dependency vulnerability scan, and reproducible artifact checksum for `release_candidate_sha`.
2. Inspect `migration_manifest` for destructive DDL statements (`DROP COLUMN`, `ALTER TYPE` with table lock).
3. Test forward and reverse migration against an ephemeral snapshot and write `verified_artifact_digest` + `rollback_sql_verified` to `run.yaml`.

## 4. Field Notes (Living Tacit Knowledge)

- **Index Creation Table Locks**: Standard `CREATE INDEX` without `CONCURRENTLY` acquires locks that stall live write traffic on large tables. Flag non-concurrent index DDL during preflight even when unit tests pass on small fixtures.

## 5. Verification Checklist

- [ ] Artifact checksum matches CI build attestation.
- [ ] Zero destructive or table-locking DDL in `migration_manifest`.
