---
name: sop-runner
description: Execute, resume, and maintain stateful information-flow procedures written in the SOP.md format (Master SOPs, Sub-SOP units, and run.yaml state files). Use whenever the user asks to run an SOP pipeline, resume an unfinished run.yaml batch, or structure a local operational procedure into reusable master/sub SOP files.
license: Apache-2.0
compatibility: Works across any SKILL.md-compatible AI agent (Claude Code, Codex, Antigravity, Cursor, WorkBuddy) in code, local-file, CLI, database, or GUI environments.
---

# `SOP.md` Information-Flow Runner & Living Wiki Maintainer

## 1. Contract-Driven Execution Protocol

1. **Inspect Shared State Bus First (`run.yaml`)**:
   - Check `runs/*/run.yaml` before initializing a new run.
   - When resuming, read `stage`, `artifacts`, `units`, and `blockers` to continue from the exact unfinished unit without repeating committed work.
   - When starting a new run, initialize `runs/<YYYY-MM-DD_slug>/run.yaml` from the Master SOP's topology.
2. **Orchestrate via Master SOP (`kind: master`)**:
   - Follow the Master SOP's stage order and temporal causality rules (*pre-known inputs* vs. *in-flight derived artifacts* vs. *post-signoff feedback*).
3. **Load Sub-SOPs Progressively (`kind: sub`)**:
   - Read a child `units/*.sop.md` file only when its required `inputs` are present in `run.yaml`.
   - Enforce every RFC 2119 invariant (`MUST`, `MUST NOT`, `SHOULD`) and check `Field Notes` before executing.
   - Write verified `outputs` back to `run.yaml`.

## 2. Governance Gates & Resource Concurrency

- **Accountability Gates (`gate`)**:
  - `auto`: Transition automatically once verification assertions pass.
  - `checkpoint`: Persist verification evidence in `run.yaml` before advancing.
  - `human_signoff`: Halt cleanly in `staged_for_signoff` status before any irreversible financial, production, legal, or external side effect, and request explicit human approval.
- **Shared Resource Serialization (`resources`)**: Stateless units run concurrently. When a Sub-SOP declares `isolation: dedicated_slot` or `mutex: <lock_name>`, serialize access to that shared database, device, or interactive session accordingly.
- **Compliance Red Line**: Never store credentials in `.sop.md` or `run.yaml`, and never bypass authentication, access controls, or verification boundaries.

## 3. Living Tacit Knowledge Maintenance

- When an operator walks through a procedure manually and asks to capture it, generate modular `master` / `sub` SOP files with explicit `inputs` -> `outputs` contracts.
- When a new domain exception or edge case is discovered in practice, append a concise entry under the Sub-SOP's `Field Notes` and `Changelog` without leaking personal paths (`/Users/<username>/`) or confidential data.
