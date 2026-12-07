---
sop_version: "0.3"
id: stage-endpoint
kind: sub
title: "Isolated Endpoint Draft Staging Unit"
inputs:
  - primary_bulletin_md
  - canonical_record_url
outputs:
  - staged_draft_ref
  - endpoint_receipt_map
gate: human_signoff
resources:
  isolation: dedicated_slot
  mutex: interactive_session_lock
status: active
last_verified: "2026-12-05"
---

# Isolated Endpoint Draft Staging Unit

## 1. Data Contract

- **Inputs**: Approved source content (`primary_bulletin_md`) and verified `canonical_record_url`.
- **Outputs**: Verified unsubmitted draft slot reference (`staged_draft_ref`), plus post-signoff external receipt mapping (`endpoint_receipt_map`) recorded after human release.

## 2. Invariants & Constraints

- When operating in a shared stateful client, each pending draft **MUST** occupy a `dedicated_slot` (`MUST NOT` overwrite another pending draft in the same workspace).
- Foreground-stealing actions **MUST** acquire and release `interactive_session_lock`, and execution **MUST** halt at `human_signoff` prior to final dispatch.

## 3. Procedure

1. Allocate an isolated workspace slot and adapt `primary_bulletin_md` to the target endpoint's field schema and length quotas.
2. Persist the record as a draft and read back persisted field counters to confirm integrity.
3. Write `staged_draft_ref` to `run.yaml` and pause for human confirmation.

## 4. Field Notes (Living Tacit Knowledge)

- **Attachment Re-Upload Field Reset**: Re-uploading a primary attachment in several enterprise portals resets previously entered title/subject fields back to the filename. Always perform a read-back check of all metadata fields after any attachment modification.

## 5. Verification Checklist

- [ ] Canonical link verified reachable before insertion.
- [ ] All metadata fields read back intact after saving draft; stopped at `human_signoff`.
