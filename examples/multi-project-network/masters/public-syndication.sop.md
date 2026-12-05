---
sop_version: "0.3"
id: network-public-syndication
kind: master
title: Public Announcement Syndication Flow (Shared Memory Network)
triggers: [syndication, announcement, publish, launch, campaign]
gate: human_signoff
state_file: ../runs/{run_id}/run.yaml
inputs: [campaign_assets, announcement_draft, campaign_brief]
outputs: [integrity_receipt, sanitization_report, run_digest_md, signoff_decision]
units:
  - use: sop://shared/integrity-audit
    bind:
      source_manifest: campaign_assets
  - use: sop://shared/privacy-sanitize
    bind:
      outbound_draft: announcement_draft
  - use: sop://shared/change-digest
    bind:
      upstream_summary: campaign_brief
  - use: sop://shared/human-signoff-gate
---

# Public Announcement Syndication Flow (Shared Memory Network)

## Asset Mounts
- `@syndication/SOP.md`

## Information Flow
1. Verify outbound assets exist via `sop://shared/integrity-audit`.
2. Sanitize outbound copy via `sop://shared/privacy-sanitize` (automatically inherits `Field Notes` discovered during software releases).
3. Record campaign digest via `sop://shared/change-digest` (slot-bound from `campaign_brief`).
4. Halt for operator sign-off via `sop://shared/human-signoff-gate`.
