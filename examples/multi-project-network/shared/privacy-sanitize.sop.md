---
sop_version: "0.3"
id: shared-privacy-sanitize
kind: sub
title: Cross-Project Privacy & Leak Sanitization Gate
inputs: [outbound_draft]
outputs: [sanitization_report]
gate: checkpoint
last_verified: "2026-12-05"
---

# Cross-Project Privacy & Leak Sanitization Gate

## Invariants
- Agents MUST run `env.sanitizer_cmd` against `outbound_draft` and verify zero personal home paths (`/Users/<username>/`), secrets, or private emails.
- If any leak risk is detected, this unit MUST mark `sanitization_report` as `blocked` and MUST NOT allow downstream release gates to proceed.

## Field Notes (Living Memory, Soft Cap <= 12)
- [verified: 2026-12] **Comment & Sibling Check**: Inspect markdown comments and sibling hidden backup files (`.env*`, `*.backup`) in the same folder—leaks frequently hide outside the main document body.
- [verified: 2026-12] **Shared Propagation**: Any new pattern added here automatically protects both software release notes and external syndication drafts.
