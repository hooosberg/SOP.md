---
name: sop-runner
description: Execute, resume, and maintain stateful multi-step workflows, cross-project workspace graphs, and dynamic target routing logs (SOP.md v0.3). Use whenever the user asks to run or resume a recurring workflow (releases, audits, reconciliation, syndication, migrations), check which targets, endpoints, or channels are hard-inhibited, rate-limited, cooling down, degraded, or healthy, inspect unfinished cross-session runs (run.yaml), check trails.log, or save operational lessons into Field Notes.
license: MIT
compatibility: Works across any SKILL.md-compatible AI agent (Claude Code, OpenAI Codex, Gemini CLI, OpenCode, Antigravity, Cursor, Zed, Kilo Code, Qwen Code, Goose, CodeBuddy/WorkBuddy, Trae, Qoder) in code, local-file, CLI, database, or GUI environments.
---

# `SOP.md` v0.3 Workflow Contract & Routing Log Runner

## 1. Selective Loading & Routing Log Inspection First (MCP-First + CLI Fallback)

1. **Activate via `sop-md` MCP (or `sop-workspace.yaml` / `SOP.md`) Before Scanning Folders**:
   - When the `sop-md` MCP server is connected, call **`sop_activate(workspace="<project_abs_path>", query="<intent>")`** FIRST (always pass the active project's absolute directory path in `workspace`; omit `query` or pass `query="*"` for a zero-error startup catalog showing `available_masters`, `unfinished_runs`, and `routing_guardrails`). When `workspace` is omitted, resolution falls back strictly in order: `CWD -> MCP client roots -> SOP_WORKSPACE`. In environments without MCP, run `sop-md activate <workspace> --query "<intent>"` (or `uvx sop-md activate ...`) or read `sop-workspace.yaml` / standalone `SOP.md` directly.
   - Read runtime constants from `env:` (Single Source of Truth) and expand physical asset paths via `mounts:` (`@alias/...`).
   - Load ONLY the matched Master SOP, its required `sop://` shared units (respecting any `bind:` slot mappings), and the specific local unit(s) needed. If `sop_activate` returns a `[MISS]`, inspect its `available_masters` catalog and re-select directly instead of crawling directories.
2. **Inspect Routing Logs (`trails.log`) Before Selecting External Targets**:
   - Check the scoped `routing` / `routing_guardrails` returned by `sop_activate`, or call **`sop_smell(workspace="<project_abs_path>")`** (CLI fallback: `sop-md smell <workspace>`):
     - Prioritize high-weight **`+`** healthy targets.
     - Skip targets under active **`~`** cooldown (`until:YYYY-MM-DD`). When a `~` entry also declares precondition tokens (`req:<cond>`), verify those preconditions before re-routing once the date passes (`[PRECONDITION GATE]`).
     - **NEVER auto-route** to **`x`** hard-inhibited targets; treat **`x`** as a **per-target skip-not-abort guardrail** — skip only the restricted item (or apply the documented workaround in its `trails.log` note) and continue completing all remaining tasks, rather than aborting the entire run. If an `x` entry is older than 150 days, ask the human whether to re-verify.
     - Treat **`!`** transient blips as informational only (zero penalty) and flag stale paths with low recent activity for lightweight confirmation.
3. **Auto-Resume & Atomically Update Run State (`run.yaml`)**:
   - Inspect hot `runs/*/run.yaml` (skipping cold `runs/archive/`) for unfinished records (`status` in `running`, `blocked`, `awaiting_signoff`, `staged_for_signoff`) matching the active Master SOP.
   - Start new runs via **`sop_init_run`** (`sop-md init-run`) and persist stage/unit/artifact checkpoints atomically via **`sop_update_run`** (`sop-md update-run`) instead of hand-editing `run.yaml`. Resume from the exact unfinished `stage` and `blockers` without re-running already committed units, and move completed/abandoned batches into `runs/archive/YYYY-QN/` to keep active context bounded.
4. **Standalone Procedure Mode (Level 0)**:
   - If no `sop-workspace.yaml` exists, read `SOP.md` directly and progressively load child `units/*.sop.md` files as their `inputs` become available in `run.yaml`.

## 2. Governance Gates & Resource Concurrency

- **Accountability Gates (`gate`)**:
  - `auto`: Transition automatically once verification assertions pass.
  - `checkpoint`: Persist verification evidence in `run.yaml` before advancing.
  - `human_signoff`: Halt cleanly in a staged state before any irreversible financial, production, legal, or external side effect, and present a concise summary for explicit human approval.
- **Shared Resource Serialization (`resources`)**: Stateless units run concurrently. When a Sub-SOP declares `isolation: dedicated_slot` or `mutex: <lock_name>`, serialize access accordingly.
- **Compliance & Privacy Red Line**: Never store credentials in `env:`, `.sop.md`, `trails.log`, or `run.yaml`, and never bypass authentication, CAPTCHAs, access controls, or verification boundaries.

## 3. Outcome Logging & Field Notes Maintenance

- **Append 1-Line Routing Outcomes (Never Mutate Static `.sop.md` YAML for Weights)**:
  - Keep unit `.sop.md` files clean and static. Whenever a real run yields a notable channel or target outcome, call **`sop_trail(workspace="<project_abs_path>", symbol="<+|-|x|~|!>", target="<target_id>", note="<reason>", until="YYYY-MM-DD", req=["<cond>"])`** (CLI fallback: `sop-md trail <workspace> <+|-|x|~|!> <target_id> "<reason>" [--until YYYY-MM-DD] [--req "<cond>"]`) to append ONE canonical line atomically:
    `YYYY-MM-DD | <+|-|x|~|!> | <target_id> | <concise reason>`
  - **Global vs. Project Scope**: Keep a shared parent hub's `trails.log` strictly for cross-project channel, environment, or tool routing signals; keep single-project release receipts and build telemetry inside that project's `runs/<id>/run.yaml` or project-local `trails.log`.
  - Never record `x` (hard inhibit) unilaterally on a single transient network blip; use `!` for transient timeouts and obtain `human_signoff` before permanently inhibiting a shared node.
- **Durable Operational Lessons (`Field Notes`)**:
  - When a run uncovers a durable structural edge case (especially after `>= 2` retries), ask the operator and call **`sop_backprop(workspace="<project_abs_path>", unit="<sop://unit>", title="<pattern>", note="<lesson>")`** (CLI fallback: `sop-md backprop <workspace> <unit> --title "<pattern>" --note "<lesson>"`) to record a concise `[verified: YYYY-MM]` entry into the responsible Sub-SOP's `Field Notes` (soft cap `<= 12` entries; never leak personal paths or secrets).
- **Bounded Growth & Archival Compaction**:
  - Keep `sop-workspace.yaml` a thin routing index (never append diaries into it), and never scan `archive/` directories during routine execution.
  - When `trails.log` exceeds its `150`-entry soft cap (flagged by `[Compaction Hint]` or header inspection), propose folding stale entries per its header `# Compaction Policy`: append evicted lines to cold `archive/trails-YYYY.log`, drop expired `~` and `> 30d` `!`, summarize repetitive old `+`/`-` by frequency, and **ALWAYS preserve active `x` hard vetoes**.
