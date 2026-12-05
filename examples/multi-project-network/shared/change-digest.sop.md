---
sop_version: "0.2"
id: shared-change-digest
kind: sub
title: Structured Run Digest & Field Notes Backpropagation
inputs: [upstream_summary]
outputs: [run_digest_md]
gate: auto
last_verified: "2026-12-05"
---

# Structured Run Digest & Field Notes Backpropagation

## Invariants
- Agents MUST write a compact summary of `upstream_summary` into the active `run.yaml` and `run_digest_md` rather than appending raw logs to an unbounded global diary.
- When a durable, reusable pitfall is encountered, agents SHOULD backpropagate a 1–3 line entry tagged `[verified: YYYY-MM]` into the responsible shared Sub-SOP's `Field Notes`.

## Field Notes (Living Memory, Soft Cap <= 12)
- [verified: 2026-12] **Slot Binding Friendly**: Callers across different domains MAY bind domain-native summary names (e.g. `ledger_summary`, `release_summary`) into `upstream_summary` via `bind:`.
- [verified: 2026-12] **Memory Consolidation**: When any unit's `Field Notes` exceeds 12 entries, consolidate overlapping rules rather than appending indefinitely.
