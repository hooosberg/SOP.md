---
sop_version: "0.2"
id: shared-integrity-audit
kind: sub
title: Cross-Domain Artifact Presence & Checksum Audit
inputs: [source_manifest]
outputs: [integrity_receipt]
gate: auto
last_verified: "2026-12-05"
---

# Cross-Domain Artifact Presence & Checksum Audit

## Invariants
- Every asset path in `source_manifest` MUST resolve cleanly via `sop-workspace.yaml` `mounts` and exist on disk.
- Agents MUST compute file size and checksum using `env.hash_algorithm` and record the result in `integrity_receipt`.

## Field Notes (Living Memory, Soft Cap <= 12)
- [verified: 2026-12] **Storage–Topology Decoupling**: Expand `@mount/...` aliases dynamically from `sop-workspace.yaml` so physical directory moves never break SOP bodies.
