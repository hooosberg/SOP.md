---
name: sop-runner
description: Execute, resume, and evolve stateful information-flow procedures and multi-project Procedural Memory Graphs written in the SOP.md (v0.1 / v0.2) format. Use whenever the user asks to run an SOP pipeline, resume an unfinished run.yaml batch, structure local operational workflows, or backpropagate lessons into shared Sub-SOP Field Notes.
license: Apache-2.0
compatibility: Works across any SKILL.md-compatible AI agent (Claude Code, Codex, Antigravity, Cursor, WorkBuddy) in code, local-file, CLI, database, or GUI environments.
---

# `SOP.md` Procedural Memory Graph Runner & Living Wiki Maintainer

## 1. Sparse Activation First (v0.2 Workspace Mode)

1. **Check for `sop-workspace.yaml` Before Scanning Folders**:
   - If a workspace contains `sop-workspace.yaml`, read it FIRST instead of recursively scanning unrelated project directories or sprawling historical diaries.
   - Read runtime constants from `env:` (Single Source of Truth) and expand physical asset paths via `mounts:` (`@alias/...`).
   - Match the operator's intent against `masters:` (`triggers` / `title`), then load ONLY the matched Master SOP, its required `sop://` shared units (respecting any `bind:` slot mappings), and the specific local unit(s) needed.
2. **Auto-Resume Unfinished Episodic State (`run.yaml`)**:
   - Inspect `runs/*/run.yaml` for unfinished records (`status` in `running`, `blocked`, `awaiting_signoff`) matching the active Master SOP.
   - Resume from the exact unfinished `stage` and `blockers` without re-running already committed units.
   - When starting a fresh batch, initialize `runs/<YYYY-MM-DD_slug>/run.yaml` from the Master SOP contract.
3. **Standalone Procedure Mode (v0.1 Compatible)**:
   - If no `sop-workspace.yaml` exists, read `SOP.md` directly and progressively load child `units/*.sop.md` files as their `inputs` become available in `run.yaml`.

## 2. Governance Gates & Resource Concurrency

- **Accountability Gates (`gate`)**:
  - `auto`: Transition automatically once verification assertions pass.
  - `checkpoint`: Persist verification evidence in `run.yaml` before advancing.
  - `human_signoff`: Halt cleanly in a staged state before any irreversible financial, production, legal, or external side effect, and present a concise summary for explicit human approval.
- **Shared Resource Serialization (`resources`)**: Stateless units run concurrently. When a Sub-SOP declares `isolation: dedicated_slot` or `mutex: <lock_name>`, serialize access to that shared database, device, or interactive session accordingly.
- **Compliance & Privacy Red Line**: Never store credentials in `env:`, `.sop.md`, or `run.yaml`, and never bypass authentication, CAPTCHAs, access controls, or verification boundaries.

## 3. Living Memory Backpropagation & Consolidation

- When an operator walks through a procedure manually and asks to capture it, generate modular `master` / `sub` SOP files with explicit `inputs` -> `outputs` contracts (and register reusable cross-project checks under `registry:` in `sop-workspace.yaml`).
- When a run uncovers a durable edge case, backpropagate a concise 1–3 line pattern-level entry tagged `[verified: YYYY-MM]` into the responsible Sub-SOP's `Field Notes`—never leak personal paths (`/Users/<username>/`), secrets, or one-off log dumps.
- Keep each unit's `Field Notes` at or below 12 entries; consolidate overlapping rules or archive obsolete notes when the cap is reached.
