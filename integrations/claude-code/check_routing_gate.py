#!/usr/bin/env python3
"""
Deterministic Claude Code PreToolUse hook for SOP.md routing gates.

Reads Claude Code hook JSON from stdin, inspects active `HARD INHIBITED` (`x`)
targets via `sop-md smell --json` (or repo-local `python3 -m sop_md`), and
exits with code 2 to block tool calls that reference a hard-inhibited slug.

Licensed under the MIT License.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple


def find_workspace(start: Path) -> Optional[Path]:
    for d in [start] + list(start.parents):
        cand = d / "sop-workspace.yaml"
        if cand.is_file():
            return cand
    for d in [start] + list(start.parents):
        cand = d / "SOP.md"
        if cand.is_file():
            return cand
    env_ws = os.environ.get("SOP_WORKSPACE", "").strip()
    if env_ws:
        cand = Path(env_ws).expanduser().resolve()
        if cand.is_dir():
            for fname in ("sop-workspace.yaml", "SOP.md"):
                if (cand / fname).is_file():
                    return (cand / fname).resolve()
        elif cand.is_file():
            return cand
    return None


def build_cli_cmd(workspace: Path) -> Tuple[Optional[List[str]], Optional[Dict[str, str]]]:
    here = Path(__file__).resolve()
    if len(here.parents) > 2:
        repo_root = here.parents[2]
        if (repo_root / "sop_md" / "__main__.py").is_file():
            env = dict(os.environ)
            prev = env.get("PYTHONPATH", "")
            env["PYTHONPATH"] = f"{repo_root}{os.pathsep}{prev}" if prev else str(repo_root)
            return [sys.executable, "-m", "sop_md", "smell", str(workspace), "--json"], env
    if shutil.which("sop-md"):
        return ["sop-md", "smell", str(workspace), "--json"], None
    if shutil.which("uvx"):
        return ["uvx", "sop-md", "smell", str(workspace), "--json"], None
    return None, None


def main() -> int:
    raw = sys.stdin.read().strip()
    if not raw:
        return 0
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return 0

    cwd = Path(str(payload.get("cwd") or os.getcwd())).resolve()
    ws = find_workspace(cwd)
    if ws is None:
        return 0

    cmd, cmd_env = build_cli_cmd(ws)
    if cmd is None:
        return 0

    proc = subprocess.run(cmd, env=cmd_env, capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not proc.stdout.strip():
        return 0
    try:
        report = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return 0

    inhibited = report.get("routing", {}).get("inhibited", [])
    if not inhibited:
        return 0

    tool_name = str(payload.get("tool_name") or payload.get("toolName") or "")
    tool_input = payload.get("tool_input", {})

    # Prefer core intent-aware `evaluate_tool_guard` (distinguishes active outbound/publish/path actions
    # from read-only local inspection, memory queries, and local unit-test fixture strings).
    here = Path(__file__).resolve()
    if len(here.parents) > 2:
        repo_root = here.parents[2]
        if (repo_root / "sop_md" / "core" / "trails.py").is_file() and str(repo_root) not in sys.path:
            sys.path.insert(0, str(repo_root))
    try:
        from sop_md.core.trails import evaluate_tool_guard  # type: ignore[import-not-found]
    except Exception:
        evaluate_tool_guard = None  # type: ignore[assignment]

    if evaluate_tool_guard is not None:
        decision = evaluate_tool_guard(tool_name, tool_input, inhibited)
        if not decision.get("allowed", True):
            sys.stderr.write(
                f"[SOP.md Routing Gate] {decision.get('reason')}\n"
                "Confirm under human_signoff or log a verified `+` trail before re-enabling this target.\n"
            )
            return 2
        return 0

    # Minimal standalone fallback if `sop_md` package is not importable in this Python environment
    haystack = json.dumps(tool_input, ensure_ascii=False).lower()
    for item in inhibited:
        target = str(item.get("target", "")).strip()
        status = str(item.get("status", ""))
        if not target or ("HARD INHIBITED" not in status and "OLD INHIBIT" not in status):
            continue
        if re.search(rf"(?<![a-z0-9_-]){re.escape(target.lower())}(?![a-z0-9_-])", haystack):
            sys.stderr.write(
                f"[SOP.md Routing Gate] Blocked tool call targeting hard-inhibited `{target}` "
                f"({status} | {item.get('latest', '')}). Skip only this restricted item (or apply the workaround "
                "in its note) and continue finishing all remaining tasks — do NOT abort the entire run.\n"
            )
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
