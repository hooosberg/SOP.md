---
sop_version: "0.3"
id: canary-evaluate
kind: sub
title: "Canary Telemetry Evaluation & Promotion Sign-Off Unit"
inputs:
  - verified_artifact_digest
  - rollback_sql_verified
outputs:
  - preflight_dossier_md
  - production_release_record
gate: human_signoff
status: active
last_verified: "2026-12-05"
---

# Canary Telemetry Evaluation & Promotion Sign-Off Unit

## 1. Data Contract

- **Inputs**: `verified_artifact_digest` and `rollback_sql_verified: true`.
- **Outputs**: Structured comparison dossier (`preflight_dossier_md`) for human sign-off, followed by the signed-off promotion/rollback receipt (`production_release_record`) after `human_signoff`.

## 2. Invariants & Constraints

- Full production promotion **MUST NOT** proceed automatically; the agent **MUST** stage `preflight_dossier_md` and pause at `human_signoff`.
- If canary 5xx error rate exceeds baseline by `> 0.2%`, the unit **MUST** immediately flag `blocked` and recommend rollback.

## 3. Procedure

1. Observe canary cohort metrics over the minimum soak window.
2. Compare error rates, p95/p99 latency, and queue depth against the control baseline.
3. Compile `preflight_dossier_md` and halt in `staged_for_signoff` status.

## 4. Field Notes (Living Tacit Knowledge)

- **Low-Traffic Nightly Canary Illusion**: Evaluating a 5% canary during off-peak hours with `< 50` requests yields false-green error percentages. Require both minimum wall-clock soak time AND minimum request sample count (`>= 500` requests) before marking ready for sign-off.

## 5. Verification Checklist

- [ ] Minimum soak duration and minimum sample size satisfied.
- [ ] Dossier staged; paused awaiting release manager sign-off.
