---
name: sop-runner
description: Execute, resume, and evolve stateful multi-step workflows, cross-project Procedural Memory Graphs, and dynamic target routing logs (SOP.md v0.3). Use whenever the user asks to run or resume a recurring workflow (releases, audits, reconciliation, syndication, migrations), check which targets, endpoints, or channels are hard-inhibited, rate-limited, cooling down, degraded, or healthy, inspect unfinished cross-session runs (run.yaml), check trails.log, or save operational lessons into Field Notes.
license: Apache-2.0
compatibility: Works across any SKILL.md-compatible AI agent (Claude Code, OpenAI Codex, Gemini CLI, OpenCode, Antigravity, Cursor, Zed, Kilo Code, Qwen Code, Goose, CodeBuddy/WorkBuddy, Trae, Qoder) in code, local-file, CLI, database, or GUI environments.
---

# `SOP.md` v0.3 Procedural Memory Graph & Stigmergy Runner

## 1. Sparse Activation & Trail Smelling First (Workspace Mode)

1. **Check for `sop-workspace.yaml` Before Scanning Folders**:
   - If a workspace contains `sop-workspace.yaml`, read it FIRST (respecting any `extends:` parent hubs) instead of recursively scanning unrelated project directories or sprawling historical diaries.
   - Read runtime constants from `env:` (Single Source of Truth) and expand physical asset paths via `mounts:` (`@alias/...`).
   - Match the operator's intent against `masters:` (`triggers` / `title`), then load ONLY the matched Master SOP, its required `sop://` shared units (respecting any `bind:` slot mappings), and the specific local unit(s) needed.
2. **Smell Stigmergic Trails (`trails.log`) Before Routing**:
   - Check `trails.log` (workspace + any inherited parent `trails.log` via `extends:`) or run `sop_cli.py smell` / `activate`:
     - Prioritize high-strength **`+`** active trails.
     - Skip targets under active **`~`** refractory cooldown (`until:YYYY-MM-DD`). When a `~` entry also declares precondition tokens (`req:<cond>`), verify those preconditions before re-routing once the date passes (`[PRECONDITION GATE]`).
     - **NEVER auto-route** to **`x`** hard-inhibited targets (Negative Procedural Memory); if an `x` trail is older than 150 days, ask the human whether to re-verify.
     - Treat **`!`** transient blips as informational only (zero penalty) and flag long-unwalked faded paths ("regrown grass") for lightweight confirmation.
3. **Auto-Resume Unfinished Episodic State (`run.yaml`)**:
   - Inspect hot `runs/*/run.yaml` (skipping cold `runs/archive/`) for unfinished records (`status` in `running`, `blocked`, `awaiting_signoff`) matching the active Master SOP.
   - Resume from the exact unfinished `stage` and `blockers` without re-running already committed units. Move completed/abandoned batches into `runs/archive/YYYY-QN/` to keep hot scans $O(1)$.
4. **Standalone Procedure Mode (Level 0)**:
   - If no `sop-workspace.yaml` exists, read `SOP.md` directly and progressively load child `units/*.sop.md` files as their `inputs` become available in `run.yaml`.

## 2. Governance Gates & Resource Concurrency

- **Accountability Gates (`gate`)**:
  - `auto`: Transition automatically once verification assertions pass.
  - `checkpoint`: Persist verification evidence in `run.yaml` before advancing.
  - `human_signoff`: Halt cleanly in a staged state before any irreversible financial, production, legal, or external side effect, and present a concise summary for explicit human approval.
- **Shared Resource Serialization (`resources`)**: Stateless units run concurrently. When a Sub-SOP declares `isolation: dedicated_slot` or `mutex: <lock_name>`, serialize access accordingly.
- **Compliance & Privacy Red Line**: Never store credentials in `env:`, `.sop.md`, `trails.log`, or `run.yaml`, and never bypass authentication, CAPTCHAs, access controls, or verification boundaries.

## 3. Lazy Footprint Logging & Living Memory Backpropagation

- **Drop 1-Line Stigmergic Footprints (Never Mutate Static Station YAML for Weights)**:
  - Keep station `.sop.md` files clean and static. Whenever a real run yields a notable outcome, append ONE canonical line via `sop_cli.py trail <workspace> <+|-|x|~|!> <target_id> "<reason>" [--until YYYY-MM-DD] [--req "<cond>"]` (preferring atomic CLI writes over manual string editing to prevent blank lines or schema drift):
    `YYYY-MM-DD | <+|-|x|~|!> | <target_id> | <concise reason>`
  - **Global vs. Project Scope**: Keep a shared parent hub's `trails.log` strictly for cross-project channel, environment, or tool routing signals; keep single-project release receipts and build telemetry inside that project's `runs/<id>/run.yaml` or project-local `trails.log`.
  - Never record `x` (hard inhibit) unilaterally on a single transient network blip; use `!` for transient timeouts and obtain `human_signoff` before permanently inhibiting a shared node.
- **Durable Qualitative Lessons (`Field Notes`)**:
  - When a run uncovers a durable structural edge case (especially after `>= 2` retries), ask the operator and backpropagate a concise 1–3 line pattern-level entry tagged `[verified: YYYY-MM]` into the responsible Sub-SOP's `Field Notes` (soft cap `<= 12` entries; never leak personal paths or secrets).
- **Bounded Growth & Self-Compaction (Hot/Cold Consolidation)**:
  - Keep `sop-workspace.yaml` a thin routing index (never append diaries into it), and never scan `archive/` directories during routine execution.
  - When `trails.log` exceeds its `150`-entry soft cap (flagged by `[Compaction Hint]` or header inspection), propose folding stale entries per its header `# Compaction Policy`: append evicted lines to cold `archive/trails-YYYY.log`, drop expired `~` and `> 30d` `!`, summarize repetitive old `+`/`-` by frequency, and **ALWAYS preserve active `x` hard vetoes**.
