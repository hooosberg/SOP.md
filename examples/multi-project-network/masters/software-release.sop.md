---
sop_version: "0.2"
id: network-software-release
kind: master
title: Software Release Flow (Shared Memory Network)
triggers: [release, deploy, semver, software]
gate: human_signoff
state_file: ../runs/{run_id}/run.yaml
inputs: [release_manifest, release_notes_draft, release_summary]
outputs: [integrity_receipt, sanitization_report, run_digest_md, signoff_decision]
units:
  - use: sop://shared/integrity-audit
    bind:
      source_manifest: release_manifest
  - use: sop://shared/privacy-sanitize
    bind:
      outbound_draft: release_notes_draft
  - use: sop://shared/change-digest
    bind:
      upstream_summary: release_summary
  - use: sop://shared/human-signoff-gate
---

# Software Release Flow (Shared Memory Network)

## Asset Mounts
- `@release/SOP.md`

## Information Flow
1. Audit release candidate manifests via `sop://shared/integrity-audit`.
2. Scan public release notes via `sop://shared/privacy-sanitize` (shared with syndication).
3. Persist structured run digest via `sop://shared/change-digest` (slot-bound from `release_summary`).
4. Halt for explicit release-manager approval via `sop://shared/human-signoff-gate`.
