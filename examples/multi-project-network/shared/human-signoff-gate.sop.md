---
sop_version: "0.2"
id: shared-human-signoff-gate
kind: sub
title: Irreversible External Action Human Sign-Off Gate
inputs: [sanitization_report, run_digest_md]
outputs: [signoff_decision]
gate: human_signoff
last_verified: "2026-12-05"
---

# Irreversible External Action Human Sign-Off Gate

## Invariants
- Agents MUST halt cleanly before any irreversible external release, publication, or transfer and present `sanitization_report` plus `run_digest_md` to the operator.
- Agents MUST NOT advance if `sanitization_report` is marked `blocked`.

## Field Notes (Living Memory, Soft Cap <= 12)
- [verified: 2026-12] **Concise Approval Brief**: Present a 3-bullet summary (artifact status, leak scan result, exact next human click) so sign-off takes seconds rather than minutes.
