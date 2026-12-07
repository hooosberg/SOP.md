#!/usr/bin/env python3
"""
sop_cli.py — Domain-agnostic validator, sanitizer, Procedural Memory Graph & Stigmergy Trail CLI for SOP.md (v0.3.2).

Requires ONLY Python 3.8+ standard library (zero external dependencies).

Commands:
  python3 scripts/sop_cli.py validate <path>
  python3 scripts/sop_cli.py validate-graph <sop-workspace.yaml>
  python3 scripts/sop_cli.py activate <sop-workspace.yaml> --query "<intent>" [--unit <filter>] [--today YYYY-MM-DD]
  python3 scripts/sop_cli.py trail <sop-workspace.yaml> <+|-|x|~|!> <target> "<note>" [--date YYYY-MM-DD] [--until YYYY-MM-DD] [--req "<cond>"]
  python3 scripts/sop_cli.py smell <sop-workspace.yaml> [--today YYYY-MM-DD]
  python3 scripts/sop_cli.py impact <sop-workspace.yaml> <unit_ref>
  python3 scripts/sop_cli.py graph <sop-workspace.yaml>
  python3 scripts/sop_cli.py backprop <sop-workspace.yaml> <unit_ref> --title "<t>" --note "<n>"
  python3 scripts/sop_cli.py sanitize <path> [--allow-domain <domain>]
  python3 scripts/sop_cli.py init-run <SOP.md> --name <slug>

Licensed under the Apache License 2.0.
"""

from __future__ import annotations

import argparse
import datetime as dt
import math
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple


CLI_VERSION = "0.3.2"
RFC2119_PATTERN = re.compile(r"\b(MUST|MUST NOT|REQUIRED|SHALL|SHALL NOT|SHOULD|SHOULD NOT|MAY|NEVER)\b")
ID_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
VALID_GATES = {"auto", "checkpoint", "human_signoff"}
VALID_VERSIONS = {"0.3"}
VALID_TRAIL_SYMBOLS = {"+", "-", "x", "~", "!"}
TRAIL_DATE_PREFIX = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:T.*)?$")
TRAIL_REQ_PATTERN = re.compile(r"\breq:([^\s;,|]+)")
TRAILS_SOFT_CAP_LINES = 150
RUNS_ARCHIVE_DIRNAME = "archive"
RUNS_STALE_HINT_THRESHOLD = 10

TRAILS_HEADER = (
    "# SOP.md v0.3 Append-Only Stigmergic Trail Log\n"
    "# Format: YYYY-MM-DD | <+|-|x|~|!> | <target_id> | <concise note (for ~ include until:YYYY-MM-DD and/or req:<cond>)>\n"
    "# Scope: Global trails.log tracks cross-project channel/tool/env signals; keep single-project release logs in runs/.\n"
    "# Compaction Policy (Soft Cap: 150 entries; no daemon required):\n"
    "#   When entries > 150, append stale lines to archive/trails-YYYY.log (cold audit; skip on hot reads),\n"
    "#   drop expired (~) and >30d (!), fold repetitive (+)/(-) by frequency, and ALWAYS keep active (x) vetoes.\n"
)

LOCAL_PATH_PATTERNS = [
    (
        "macOS/Linux personal home path",
        re.compile(r"(?:/Users/|/home/)(?!<|\.\.\.|username\b|realname\b|user\b|example\b)[A-Za-z0-9._-]{2,}"),
    ),
    (
        "Windows personal home path",
        re.compile(r"[A-Za-z]:\\Users\\(?!<|\.\.\.|username\b|user\b|example\b)[A-Za-z0-9._-]{2,}"),
    ),
]

SECRET_PATTERNS = [
    ("API Secret Key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("GitHub Token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{25,}\b")),
    ("AWS Access Key ID", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Private Key Block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("Internal Profile Hash", re.compile(r"\bProfile-[0-9a-fA-F]{6,}\b")),
]

EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
SAFE_EMAIL_DOMAINS = {"example.com", "example.org"}


def parse_yaml_block(text: str) -> Dict[str, object]:
    """Pure-stdlib YAML subset parser supporting flat maps/lists and `units` with optional `use:`/`bind:`."""
    data: Dict[str, object] = {}
    section: Optional[str] = None
    in_bind = False
    current_unit: Optional[Dict[str, object]] = None
    multiline_key: Optional[str] = None
    multiline_buf: List[str] = []

    def flush_multiline() -> None:
        nonlocal multiline_key, multiline_buf
        if multiline_key is not None:
            data[multiline_key] = " ".join(s.strip() for s in multiline_buf if s.strip())
            multiline_key = None
            multiline_buf = []

    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))

        if multiline_key is not None:
            if indent >= 2:
                multiline_buf.append(stripped)
                continue
            flush_multiline()

        if indent == 0 and ":" in stripped:
            section = None
            in_bind = False
            current_unit = None
            key, rest = stripped.split(":", 1)
            key, rest = key.strip().strip("\"'"), rest.strip()
            if rest in (">", ">-", "|", "|-"):
                multiline_key = key
                multiline_buf = []
            elif rest == "":
                section = key
                data[key] = [] if key in ("masters", "units", "blockers", "triggers", "inputs", "outputs", "extends") else {}
            elif rest.startswith("[") and rest.endswith("]"):
                inner = rest[1:-1].strip()
                data[key] = [x.strip().strip("\"'") for x in inner.split(",") if x.strip()] if inner else []
            else:
                if not (rest.startswith('"') or rest.startswith("'")):
                    rest = rest.split(" #", 1)[0].strip()
                data[key] = rest.strip("\"'")
            continue

        if section == "units":
            units_list = data.setdefault("units", [])
            if isinstance(units_list, list):
                if indent == 2 and stripped.startswith("- "):
                    in_bind = False
                    item_body = stripped[2:].strip()
                    if item_body.startswith("use:"):
                        ref = item_body.split(":", 1)[1].strip().split(" #", 1)[0].strip().strip("\"'")
                        current_unit = {"use": ref, "bind": {}}
                        units_list.append(current_unit)
                    else:
                        ref = item_body.split(" #", 1)[0].strip().strip("\"'")
                        current_unit = {"use": ref, "bind": {}}
                        units_list.append(current_unit)
                    continue
                if indent == 4 and stripped.startswith("bind:") and current_unit is not None:
                    rest = stripped.split(":", 1)[1].strip()
                    if rest.startswith("{") and rest.endswith("}"):
                        for pair in rest[1:-1].split(","):
                            if ":" in pair:
                                bk, bv = pair.split(":", 1)
                                current_unit["bind"][bk.strip()] = bv.strip().strip("\"'")  # type: ignore[index]
                        in_bind = False
                    else:
                        in_bind = True
                    continue
                if indent >= 6 and in_bind and ": " in stripped and current_unit is not None:
                    bk, bv = stripped.split(": ", 1)
                    current_unit["bind"][bk.strip()] = bv.strip().split(" #", 1)[0].strip().strip("\"'")  # type: ignore[index]
                    continue

        if section and indent >= 2:
            if stripped.startswith("- "):
                lst = data.get(section)
                if not isinstance(lst, list):
                    lst = []
                    data[section] = lst
                lst.append(stripped[2:].strip().split(" #", 1)[0].strip().strip("\"'"))
            elif ": " in stripped:
                mp = data.get(section)
                if not isinstance(mp, dict):
                    mp = {}
                    data[section] = mp
                mk, mv = stripped.split(": ", 1)
                mk = mk.strip().strip("\"'")
                mv = mv.strip().split(" #", 1)[0].strip().strip("\"'")
                mp[mk] = mv

    flush_multiline()
    return data


def parse_frontmatter(text: str) -> Tuple[Optional[Dict[str, object]], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None, text
    return parse_yaml_block("\n".join(lines[1:end_idx])), "\n".join(lines[end_idx + 1 :])


def extract_field_notes(body: str) -> List[str]:
    notes: List[str] = []
    in_sec = False
    for line in body.splitlines():
        if re.match(r"^##\s+Field Notes", line, re.IGNORECASE):
            in_sec = True
            continue
        if in_sec and line.startswith("## "):
            break
        if in_sec and line.strip().startswith("- "):
            notes.append(line.strip())
    return notes


def normalize_unit_entry(item: object) -> Tuple[str, Dict[str, str]]:
    if isinstance(item, dict):
        return str(item.get("use", "")), dict(item.get("bind", {}))  # type: ignore[arg-type]
    return str(item), {}


def find_nearest_workspace(start_path: Path) -> Optional[Path]:
    cur = start_path if start_path.is_dir() else start_path.parent
    for _ in range(5):
        cand = cur / "sop-workspace.yaml"
        if cand.exists():
            return cand
        if cur.parent == cur:
            break
        cur = cur.parent
    return None


def load_workspace(ws_file: Path, _seen: Optional[Set[Path]] = None, _stack: Optional[Set[Path]] = None) -> Dict[str, object]:
    ws_resolved = ws_file.resolve()
    seen = set(_seen) if _seen is not None else set()
    stack = set(_stack) if _stack is not None else set()
    if ws_resolved in stack:
        return {
            "ws_dir": ws_resolved.parent,
            "env": {},
            "mounts": {},
            "registry": {},
            "masters": [],
            "runs_dir": ws_resolved.parent / "runs",
            "trails_file": ws_resolved.parent / "trails.log",
            "trails_files": [],
            "extends_cycles": [f"Circular workspace extends detected at `{ws_resolved.name}`"],
        }
    if ws_resolved in seen:
        return {
            "ws_dir": ws_resolved.parent,
            "env": {},
            "mounts": {},
            "registry": {},
            "masters": [],
            "runs_dir": ws_resolved.parent / "runs",
            "trails_file": ws_resolved.parent / "trails.log",
            "trails_files": [],
            "extends_cycles": [],
        }
    seen.add(ws_resolved)
    stack.add(ws_resolved)

    ws_dir = ws_resolved.parent
    ws = parse_yaml_block(ws_resolved.read_text(encoding="utf-8"))

    env: Dict[str, str] = {}
    mounts: Dict[str, Path] = {}
    registry: Dict[str, Path] = {}
    trails_files: List[Path] = []
    extends_cycles: List[str] = []

    raw_extends = ws.get("extends") if isinstance(ws.get("extends"), list) else []
    for ext in raw_extends:
        parent_ws = (ws_dir / str(ext)).resolve()
        if parent_ws.exists():
            pctx = load_workspace(parent_ws, seen, stack)
            env.update(pctx["env"])  # type: ignore[arg-type]
            mounts.update(pctx["mounts"])  # type: ignore[arg-type]
            registry.update(pctx["registry"])  # type: ignore[arg-type]
            extends_cycles.extend(pctx.get("extends_cycles", []))  # type: ignore[arg-type]
            for tf in pctx["trails_files"]:  # type: ignore[union-attr]
                if tf not in trails_files:
                    trails_files.append(tf)

    raw_mounts = ws.get("mounts") if isinstance(ws.get("mounts"), dict) else {}
    raw_reg = ws.get("registry") if isinstance(ws.get("registry"), dict) else {}
    raw_masters = ws.get("masters") if isinstance(ws.get("masters"), list) else []
    raw_env = ws.get("env") if isinstance(ws.get("env"), dict) else {}

    env.update({str(k): str(v) for k, v in raw_env.items()})
    mounts.update({str(k): (ws_dir / str(v)).resolve() for k, v in raw_mounts.items()})
    registry.update({
        (str(k) if str(k).startswith("sop://") else f"sop://{k}"): (ws_dir / str(v)).resolve()
        for k, v in raw_reg.items()
    })
    masters = [(ws_dir / str(m)).resolve() for m in raw_masters]
    runs_dir = (ws_dir / str(ws.get("runs_dir", "runs"))).resolve()
    local_trails = (ws_dir / str(ws.get("trails_file", "trails.log"))).resolve()
    if local_trails not in trails_files:
        trails_files.append(local_trails)

    return {
        "ws_dir": ws_dir,
        "env": env,
        "mounts": mounts,
        "registry": registry,
        "masters": masters,
        "runs_dir": runs_dir,
        "trails_file": local_trails,
        "trails_files": trails_files,
        "extends_cycles": extends_cycles,
    }


def lint_trails_file(tf: Path) -> List[str]:
    """Check a trails.log file for schema drift (blank lines, non-YYYY-MM-DD dates, redundant prefixes, extra pipes)."""
    issues: List[str] = []
    if not tf.exists():
        return issues
    for idx, raw in enumerate(tf.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line:
            issues.append(f"{tf.name}:{idx}: blank line detected (prefer atomic `sop_cli.py trail` writes)")
            continue
        if line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 4:
            issues.append(f"{tf.name}:{idx}: fewer than 4 pipe-separated columns")
            continue
        if len(parts) > 4:
            issues.append(f"{tf.name}:{idx}: extra `|` delimiter(s) in note column ({len(parts)} columns; expected 4)")
        d_raw, sym, target = parts[0], parts[1], parts[2]
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", d_raw):
            issues.append(f"{tf.name}:{idx}: non-canonical date `{d_raw}` (expected `YYYY-MM-DD`)")
        if sym not in VALID_TRAIL_SYMBOLS:
            issues.append(f"{tf.name}:{idx}: invalid symbol `{sym}`")
        if target.startswith("target:") or " " in target:
            issues.append(f"{tf.name}:{idx}: non-canonical target `{target}` (omit `target:` prefix and spaces)")
    return issues


def evaluate_trails(trails_files: List[Path], today: dt.date) -> Dict[str, List[Tuple[str, float, str, str]]]:
    """Compute read-time half-life evaporated stigmergic trail strength across workspace + inherited trails.log."""
    state: Dict[str, Dict[str, object]] = {}
    for tf in trails_files:
        if not tf.exists():
            continue
        for raw in tf.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            parts = [p.strip() for p in line.split("|", 3)]
            if len(parts) < 4:
                continue
            d_raw, sym, target_raw, note = parts
            if sym not in VALID_TRAIL_SYMBOLS:
                continue
            m_date = TRAIL_DATE_PREFIX.match(d_raw)
            if not m_date:
                continue
            d_str = m_date.group(1)
            try:
                ev_date = dt.date.fromisoformat(d_str)
            except ValueError:
                continue
            target = target_raw[7:].strip() if target_raw.startswith("target:") else target_raw
            if not target:
                continue
            age = max(0, (today - ev_date).days)
            info = state.setdefault(
                target,
                {
                    "score": 0.0,
                    "last_pos": None,
                    "last_neg": None,
                    "hard_inhibit_date": None,
                    "cooldown_until": None,
                    "cooldown_date": None,
                    "cooldown_reqs": [],
                    "notes": [],
                },
            )
            info["notes"].append(f"[{d_str} {sym}] {note}")  # type: ignore[union-attr]
            if sym == "+":
                info["score"] = float(info["score"]) + 1.0 * math.pow(2.0, -age / 30.0)  # type: ignore[arg-type]
                if info["last_pos"] is None or ev_date > info["last_pos"]:  # type: ignore[operator]
                    info["last_pos"] = ev_date
            elif sym == "-":
                info["score"] = float(info["score"]) - 0.6 * math.pow(2.0, -age / 45.0)  # type: ignore[arg-type]
                if info["last_neg"] is None or ev_date > info["last_neg"]:  # type: ignore[operator]
                    info["last_neg"] = ev_date
            elif sym == "x":
                info["score"] = float(info["score"]) - 2.5 * math.pow(2.0, -age / 150.0)  # type: ignore[arg-type]
                if info["hard_inhibit_date"] is None or ev_date > info["hard_inhibit_date"]:  # type: ignore[operator]
                    info["hard_inhibit_date"] = ev_date
            elif sym == "~":
                if info["cooldown_date"] is None or ev_date > info["cooldown_date"]:  # type: ignore[operator]
                    info["cooldown_date"] = ev_date
                m = re.search(r"until:(\d{4}-\d{2}-\d{2})", note)
                if m:
                    cd = dt.date.fromisoformat(m.group(1))
                    cur_cd = info["cooldown_until"]
                    if cur_cd is None or cd > cur_cd:  # type: ignore[operator]
                        info["cooldown_until"] = cd
                reqs = TRAIL_REQ_PATTERN.findall(note)
                if reqs:
                    cur_reqs: List[str] = info["cooldown_reqs"]  # type: ignore[assignment]
                    for r in reqs:
                        if r not in cur_reqs:
                            cur_reqs.append(r)
            elif sym == "!":
                pass  # Transient incident: zero weight penalty

    active: List[Tuple[str, float, str, str]] = []
    cooling: List[Tuple[str, float, str, str]] = []
    check_req: List[Tuple[str, float, str, str]] = []
    inhibited: List[Tuple[str, float, str, str]] = []
    regrown: List[Tuple[str, float, str, str]] = []

    for target, info in state.items():
        score = round(float(info["score"]), 3)  # type: ignore[arg-type]
        cd: Optional[dt.date] = info["cooldown_until"]  # type: ignore[assignment]
        cd_date: Optional[dt.date] = info["cooldown_date"]  # type: ignore[assignment]
        cd_reqs: List[str] = info["cooldown_reqs"]  # type: ignore[assignment]
        inh_d: Optional[dt.date] = info["hard_inhibit_date"]  # type: ignore[assignment]
        last_pos: Optional[dt.date] = info["last_pos"]  # type: ignore[assignment]
        last_neg: Optional[dt.date] = info["last_neg"]  # type: ignore[assignment]
        notes: List[str] = info["notes"]  # type: ignore[assignment]
        latest = notes[-1] if notes else ""

        activity_dates = [d for d in (last_pos, last_neg) if d is not None]
        last_activity = max(activity_dates) if activity_dates else None
        req_suffix = f" (req: {', '.join(cd_reqs)})" if cd_reqs else ""

        # Precedence: Hard inhibit (x) > Active cooldown (~) > Unverified precondition gate (req:) > Active friction (-) > Regrown grass > Active/Neutral
        if inh_d is not None and (last_pos is None or inh_d >= last_pos):
            age = (today - inh_d).days
            tag = f"OLD INHIBIT ({age}d ago) — still pruned, ask human if re-check needed" if age >= 150 else f"HARD INHIBITED ({age}d ago)"
            inhibited.append((target, score, tag, latest))
        elif cd and today <= cd:
            cooling.append((target, score, f"cooldown until {cd}{req_suffix}", latest))
        elif cd_reqs and (last_pos is None or (cd_date is not None and cd_date >= last_pos)):
            check_req.append((target, score, f"verify precondition: {', '.join(cd_reqs)}", latest))
        elif score <= -0.15:
            inhibited.append((target, score, "recent negative friction", latest))
        elif last_activity is not None and abs(score) < 0.15 and (today - last_activity).days >= 90:
            age = (today - last_activity).days
            regrown.append((target, score, f"grass regrown (unwalked {age}d)", latest))
        elif last_activity is None:
            active.append((target, score, "neutral (incident log only)", latest))
        else:
            active.append((target, score, "active trail", latest))

    active.sort(key=lambda x: x[1], reverse=True)
    return {"active": active, "cooling": cooling, "check_req": check_req, "inhibited": inhibited, "regrown": regrown}


def print_trails_summary(summary: Dict[str, List[Tuple[str, float, str, str]]], indent: str = "   ") -> None:
    if summary["active"]:
        print(f"{indent}[ACTIVE]")
        for t, sc, tag, note in summary["active"]:
            print(f"{indent}  - {t:20s} | strength={sc:+.3f} | {tag} | {note}")
    if summary["cooling"]:
        print(f"{indent}[COOLDOWN]")
        for t, sc, tag, note in summary["cooling"]:
            print(f"{indent}  - {t:20s} | base={sc:+.3f}     | {tag} | {note}")
    if summary.get("check_req"):
        print(f"{indent}[PRECONDITION GATE — VERIFY BEFORE ROUTING]")
        for t, sc, tag, note in summary["check_req"]:
            print(f"{indent}  - {t:20s} | base={sc:+.3f}     | {tag} | {note}")
    if summary["inhibited"]:
        print(f"{indent}[INHIBITED — DO NOT ROUTE]")
        for t, sc, tag, note in summary["inhibited"]:
            print(f"{indent}  - {t:20s} | strength={sc:+.3f} | {tag} | {note}")
    if summary["regrown"]:
        print(f"{indent}[REGROWN GRASS — FADED]")
        for t, sc, tag, note in summary["regrown"]:
            print(f"{indent}  - {t:20s} | strength={sc:+.3f} | {tag} | {note}")


def check_compaction_hints(tfiles: List[Path], runs_dir: Optional[Path] = None) -> List[str]:
    """Lightweight read-only sentinel hints for hot/cold memory consolidation (zero automatic file mutation)."""
    hints: List[str] = []
    for tf in tfiles:
        if not tf.exists():
            continue
        entries = sum(1 for raw in tf.read_text(encoding="utf-8").splitlines() if raw.strip() and not raw.strip().startswith("#"))
        if entries > TRAILS_SOFT_CAP_LINES:
            hints.append(
                f"`{tf.name}` has {entries} entries (soft cap: {TRAILS_SOFT_CAP_LINES}); "
                "fold stale lines into `archive/trails-YYYY.log` per header Compaction Policy (ALWAYS preserve active `x` vetoes)."
            )
    if runs_dir and runs_dir.exists():
        stale_runs = 0
        for rf in runs_dir.rglob("run.yaml"):
            if RUNS_ARCHIVE_DIRNAME in rf.relative_to(runs_dir).parts:
                continue
            rdata = parse_yaml_block(rf.read_text(encoding="utf-8"))
            if str(rdata.get("status", "")) in ("completed", "abandoned"):
                stale_runs += 1
        if stale_runs >= RUNS_STALE_HINT_THRESHOLD:
            hints.append(
                f"{stale_runs} completed/abandoned run(s) remain in hot `{runs_dir.name}/`; "
                f"move them to `{runs_dir.name}/{RUNS_ARCHIVE_DIRNAME}/YYYY-QN/` to keep active resume context bounded."
            )
    return hints


def cmd_trail(
    ws_file_str: str,
    symbol: str,
    target: str,
    note: str,
    date_str: Optional[str],
    until_str: Optional[str] = None,
    reqs: Optional[List[str]] = None,
) -> int:
    if symbol not in VALID_TRAIL_SYMBOLS:
        print(f"[ERROR] Invalid trail symbol `{symbol}`. Use one of: + (positive), - (friction), x (hard inhibit), ~ (cooldown), ! (transient blip).")
        return 1
    clean_target = target.strip()
    if clean_target.startswith("target:"):
        clean_target = clean_target[7:].strip()
    if not clean_target or "|" in clean_target or any(ch.isspace() for ch in clean_target):
        print(f"[ERROR] Invalid trail target `{target}`. Use a single slug without spaces or `|` (e.g. `ci-runner-eu`).")
        return 1
    ws_path = Path(ws_file_str).resolve()
    if not ws_path.exists():
        print(f"[ERROR] Workspace index not found: {ws_path}")
        return 1
    ctx = load_workspace(ws_path)
    tf: Path = ctx["trails_file"]  # type: ignore[assignment]
    day = date_str or dt.date.today().isoformat()
    dt.date.fromisoformat(day)  # validate ISO date
    clean_note = " ".join(note.splitlines()).replace("|", "/").strip()
    tags: List[str] = []
    if until_str:
        dt.date.fromisoformat(until_str)  # validate ISO date
        if f"until:{until_str}" not in clean_note:
            tags.append(f"until:{until_str}")
    for r in reqs or []:
        r_clean = r.strip()
        if not r_clean or any(ch.isspace() for ch in r_clean) or "|" in r_clean:
            print(f"[ERROR] Invalid --req precondition `{r}`. Avoid spaces and `|` (e.g. `stars>=25`).")
            return 1
        token = r_clean if r_clean.startswith("req:") else f"req:{r_clean}"
        if token not in clean_note:
            tags.append(token)
    if tags:
        clean_note = f"{clean_note} {' '.join(tags)}".strip()
    line = f"{day} | {symbol} | {clean_target} | {clean_note}\n"
    if not tf.exists():
        tf.write_text(TRAILS_HEADER, encoding="utf-8")
    else:
        existing_bytes = tf.read_bytes()
        if existing_bytes and not existing_bytes.endswith(b"\n"):
            line = "\n" + line
    fd = os.open(str(tf), os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        os.write(fd, line.encode("utf-8"))
    finally:
        os.close(fd)
    print(f"Dropped trail footprint in `{tf.name}`:\n  {line.strip()}")
    for hint in check_compaction_hints([tf]):
        print(f"[Compaction Hint] {hint}")
    return 0


def cmd_smell(ws_file_str: str, today_str: Optional[str]) -> int:
    ws_path = Path(ws_file_str).resolve()
    if not ws_path.exists():
        print(f"[ERROR] Workspace index not found: {ws_path}")
        return 1
    ctx = load_workspace(ws_path)
    today = dt.date.fromisoformat(today_str) if today_str else dt.date.today()
    tfiles: List[Path] = ctx["trails_files"]  # type: ignore[assignment]
    runs_dir: Path = ctx["runs_dir"]  # type: ignore[assignment]
    summary = evaluate_trails(tfiles, today)
    existing = [p.name for p in tfiles if p.exists()]
    print(f"=== SOP.md STIGMERGY SMELL REPORT (today={today}, sources={len(existing)}) ===")
    if not any(summary.values()):
        print("   (Untouched grass — no trail footprints recorded yet.)")
    else:
        print_trails_summary(summary, indent="   ")
    lint_issues: List[str] = []
    for tf in tfiles:
        lint_issues.extend(lint_trails_file(tf))
    if lint_issues:
        print(f"\n[Trail Format Lint — {len(lint_issues)} issue(s)]")
        for li in lint_issues[:10]:
            print(f"   - {li}")
        if len(lint_issues) > 10:
            print(f"   - ... ({len(lint_issues) - 10} more)")
    hints = check_compaction_hints(tfiles, runs_dir)
    if hints:
        print("\n[Compaction Hints]")
        for h in hints:
            print(f"   - {h}")
    return 0


def resolve_unit_ref(ref: str, parent_sop: Path, registry: Dict[str, Path]) -> Optional[Path]:
    if ref.startswith("sop://"):
        return registry.get(ref)
    return (parent_sop.parent / ref).resolve()


def collect_sop_files(target: Path) -> List[Path]:
    if target.is_file():
        return [target]
    candidates: List[Path] = []
    for fp in sorted(target.rglob("*.md")):
        if "templates" in fp.parts or ".git" in fp.parts:
            continue
        if fp.name == "SOP.md" or fp.name.endswith(".sop.md"):
            candidates.append(fp)
    return candidates


def cmd_validate(target_str: str) -> int:
    target = Path(target_str).resolve()
    if not target.exists():
        print(f"[ERROR] Path not found: {target}")
        return 1

    sop_files = collect_sop_files(target)
    if not sop_files:
        print(f"[WARN] No SOP.md or *.sop.md files found under {target}")
        return 0

    errors: List[str] = []
    warnings: List[str] = []
    ws_cache: Dict[Path, Dict[str, Path]] = {}

    for sop_path in sop_files:
        rel = sop_path.relative_to(target if target.is_dir() else target.parent)
        fm, body = parse_frontmatter(sop_path.read_text(encoding="utf-8"))

        if fm is None:
            errors.append(f"{rel}: Missing YAML frontmatter (`--- ... ---`).")
            continue

        for req in ("sop_version", "id", "kind", "title", "gate"):
            if not fm.get(req):
                errors.append(f"{rel}: Missing required contract field `{req}`.")

        ver = str(fm.get("sop_version", ""))
        if ver and ver not in VALID_VERSIONS:
            errors.append(f"{rel}: Unsupported `sop_version: {ver}` (expected one of {sorted(VALID_VERSIONS)}).")

        sop_id = str(fm.get("id", ""))
        if sop_id and not ID_PATTERN.match(sop_id):
            errors.append(f"{rel}: `id: {sop_id}` must be lowercase kebab-case (`a-z0-9-`).")

        gate = str(fm.get("gate", ""))
        if gate and gate not in VALID_GATES:
            errors.append(f"{rel}: Invalid `gate: {gate}` (expected one of {sorted(VALID_GATES)}).")

        kind = str(fm.get("kind", ""))
        if kind not in ("master", "sub"):
            errors.append(f"{rel}: Invalid `kind: {kind}` (expected `master` or `sub`).")
            continue

        if kind == "master":
            for m_req in ("state_file", "units"):
                if m_req not in fm:
                    errors.append(f"{rel}: Master SOP missing required field `{m_req}`.")
            units = fm.get("units")
            if isinstance(units, list) and units:
                ws_file = find_nearest_workspace(sop_path)
                registry: Dict[str, Path] = {}
                if ws_file:
                    if ws_file not in ws_cache:
                        ws_cache[ws_file] = load_workspace(ws_file)["registry"]  # type: ignore[assignment]
                    registry = ws_cache[ws_file]
                for uitem in units:
                    uref, _ = normalize_unit_entry(uitem)
                    resolved = resolve_unit_ref(uref, sop_path, registry)
                    if not resolved or not resolved.exists():
                        errors.append(f"{rel}: Broken Sub-SOP reference -> `{uref}`")
            else:
                errors.append(f"{rel}: `units` must be a non-empty YAML list.")

        elif kind == "sub":
            for s_req in ("inputs", "outputs"):
                if s_req not in fm or not isinstance(fm.get(s_req), list):
                    errors.append(f"{rel}: Sub-SOP must declare `{s_req}` as a list contract.")
            if not RFC2119_PATTERN.search(body):
                warnings.append(f"{rel}: Sub-SOP body contains no RFC 2119 invariants (MUST / MUST NOT / SHOULD).")
            if "field notes" not in body.lower() and "备忘" not in body:
                warnings.append(f"{rel}: Sub-SOP should include a `Field Notes` living tacit knowledge section.")
            notes = extract_field_notes(body)
            if len(notes) > 12:
                warnings.append(f"{rel}: `Field Notes` has {len(notes)} entries (>12 soft cap; consolidate recommended).")

    print(f"Validated {len(sop_files)} SOP contract file(s) in `{target.name}`:")
    for w in warnings:
        print(f"  [WARN]  {w}")
    for e in errors:
        print(f"  [ERROR] {e}")

    if errors:
        print(f"\nResult: FAILED ({len(errors)} error(s), {len(warnings)} warning(s)).")
        return 1
    print(f"\nResult: PASSED (0 errors, {len(warnings)} warning(s)).")
    return 0


def cmd_validate_graph(ws_file_str: str) -> int:
    ws_path = Path(ws_file_str).resolve()
    if not ws_path.exists():
        print(f"[ERROR] Workspace index not found: {ws_path}")
        return 1

    ctx = load_workspace(ws_path)
    env: Dict[str, str] = ctx["env"]  # type: ignore[assignment]
    mounts: Dict[str, Path] = ctx["mounts"]  # type: ignore[assignment]
    registry: Dict[str, Path] = ctx["registry"]  # type: ignore[assignment]
    masters: List[Path] = ctx["masters"]  # type: ignore[assignment]

    errors: List[str] = []
    warnings: List[str] = []
    adj: Dict[Path, List[Path]] = {}

    for cyc_msg in ctx.get("extends_cycles", []):  # type: ignore[union-attr]
        errors.append(f"[CYCLE] {cyc_msg}")

    for alias, mp in mounts.items():
        if not mp.exists():
            errors.append(f"Mount `@{alias}` points to missing directory: {mp}")

    for uri, up in registry.items():
        if not up.exists():
            errors.append(f"Registry `{uri}` points to missing file: {up}")
            continue
        ufm, ubody = parse_frontmatter(up.read_text(encoding="utf-8"))
        if not ufm:
            errors.append(f"{up.name}: Missing frontmatter.")
            continue
        notes = extract_field_notes(ubody)
        if len(notes) > 12:
            warnings.append(f"{uri}: Field Notes has {len(notes)} entries (>12 soft cap; consolidate recommended).")
        # Anti-drift check: warn if long non-trivial env constants are hardcoded inside unit bodies
        for ek, ev in env.items():
            if len(ev) >= 8 and ev in ubody:
                warnings.append(
                    f"[ENV-SSOT] {uri} hardcodes env value `{ev}`; reference `env.{ek}` symbolically instead."
                )

    for mpath in masters:
        if not mpath.exists():
            errors.append(f"Master SOP not found: {mpath}")
            continue
        fm, _ = parse_frontmatter(mpath.read_text(encoding="utf-8"))
        if not fm:
            errors.append(f"{mpath.name}: Missing frontmatter.")
            continue

        available: Set[str] = set(str(x) for x in fm.get("inputs", [])) if isinstance(fm.get("inputs"), list) else set()
        units = fm.get("units", []) if isinstance(fm.get("units"), list) else []
        adj.setdefault(mpath, [])

        for uitem in units:
            uref, binds = normalize_unit_entry(uitem)
            upath = resolve_unit_ref(uref, mpath, registry)
            if not upath or not upath.exists():
                errors.append(f"{mpath.name}: Unresolved unit reference `{uref}`")
                continue
            adj[mpath].append(upath)
            ufm, _ = parse_frontmatter(upath.read_text(encoding="utf-8"))
            if not ufm:
                errors.append(f"{upath.name}: Missing frontmatter.")
                continue

            u_in = ufm.get("inputs", []) if isinstance(ufm.get("inputs"), list) else []
            u_out = ufm.get("outputs", []) if isinstance(ufm.get("outputs"), list) else []
            missing = []
            for slot in u_in:
                slot_s = str(slot)
                src_name = binds.get(slot_s, slot_s)
                if src_name not in available:
                    missing.append(f"{slot_s}<-{src_name}" if slot_s in binds else slot_s)
            if missing:
                errors.append(
                    f"[CONTRACT] {mpath.name} -> `{uref}` missing inputs {missing}; upstream provides {sorted(available)}"
                )
            available.update(str(o) for o in u_out)

            if ufm.get("kind") == "master":
                # Recursively collect nested Master -> Master/Sub edges for arbitrary-depth cycle detection
                expand_stack: List[Path] = [upath]
                expanded: Set[Path] = set()
                while expand_stack:
                    cur_m = expand_stack.pop()
                    if cur_m in expanded or not cur_m.exists():
                        continue
                    expanded.add(cur_m)
                    cm_fm, _ = parse_frontmatter(cur_m.read_text(encoding="utf-8"))
                    if not cm_fm or cm_fm.get("kind") != "master":
                        continue
                    adj.setdefault(cur_m, [])
                    for su in (cm_fm.get("units", []) if isinstance(cm_fm.get("units"), list) else []):
                        sref, _ = normalize_unit_entry(su)
                        spath = resolve_unit_ref(sref, cur_m, registry)
                        if spath and spath.exists():
                            if spath not in adj[cur_m]:
                                adj[cur_m].append(spath)
                            if spath not in expanded:
                                expand_stack.append(spath)

        declared_out = fm.get("outputs", []) if isinstance(fm.get("outputs"), list) else []
        miss_out = [str(o) for o in declared_out if str(o) not in available]
        if miss_out:
            errors.append(f"[CONTRACT] {mpath.name} promises outputs {miss_out} never produced by its units.")

    visited: Set[Path] = set()

    def dfs_cycle(node: Path, stack: Set[Path]) -> None:
        stack.add(node)
        for nxt in adj.get(node, []):
            if nxt in stack:
                errors.append(f"[CYCLE] Circular dependency detected: `{node.name}` -> `{nxt.name}`")
            elif nxt not in visited:
                dfs_cycle(nxt, stack)
        stack.remove(node)
        visited.add(node)

    for node in list(adj.keys()):
        if node not in visited:
            dfs_cycle(node, set())

    for tf in ctx["trails_files"]:  # type: ignore[union-attr]
        for li in lint_trails_file(tf):
            warnings.append(f"[TRAIL-LINT] {li}")

    print(
        f"SOP.md Graph Validation for `{ws_path.name}` "
        f"({len(masters)} masters, {len(registry)} registered nodes, {len(mounts)} mounts):"
    )
    for w in warnings:
        print(f"  [WARN]  {w}")
    for e in errors:
        print(f"  [ERROR] {e}")
    if errors:
        print(f"\nResult: FAILED ({len(errors)} error(s), {len(warnings)} warning(s)).")
        return 1
    print(f"\nResult: PASSED (0 errors, {len(warnings)} warning(s)).")
    return 0


def cmd_activate(ws_file_str: str, query: str, unit_filter: Optional[str], today_str: Optional[str] = None) -> int:
    ws_path = Path(ws_file_str).resolve()
    if not ws_path.exists():
        print(f"[ERROR] Workspace index not found: {ws_path}")
        return 1

    ctx = load_workspace(ws_path)
    ws_dir: Path = ctx["ws_dir"]  # type: ignore[assignment]
    env: Dict[str, str] = ctx["env"]  # type: ignore[assignment]
    registry: Dict[str, Path] = ctx["registry"]  # type: ignore[assignment]
    masters: List[Path] = ctx["masters"]  # type: ignore[assignment]
    runs_dir: Path = ctx["runs_dir"]  # type: ignore[assignment]
    tfiles: List[Path] = ctx["trails_files"]  # type: ignore[assignment]
    today = dt.date.fromisoformat(today_str) if today_str else dt.date.today()

    q = query.lower()
    best_score, best_master, best_fm = 0, None, None
    for mp in masters:
        if not mp.exists():
            continue
        fm, _ = parse_frontmatter(mp.read_text(encoding="utf-8"))
        if not fm:
            continue
        score = 0
        for t in (fm.get("triggers", []) if isinstance(fm.get("triggers"), list) else []):
            if str(t).lower() in q:
                score += 3
        for tok in re.split(r"[\s_-]+", f"{fm.get('id', '')} {fm.get('title', '')}".lower()):
            if len(tok) >= 3 and tok in q:
                score += 1
        if score > best_score:
            best_score, best_master, best_fm = score, mp, fm

    if not best_master or not best_fm:
        print(f"[MISS] No Master SOP matched intent query: `{query}`")
        return 1

    mid = str(best_fm.get("id"))
    units = best_fm.get("units", []) if isinstance(best_fm.get("units"), list) else []
    selected: List[Tuple[str, Path, Dict[str, str]]] = []
    notes_pack: List[Tuple[str, List[str]]] = []

    for uitem in units:
        uref, binds = normalize_unit_entry(uitem)
        upath = resolve_unit_ref(uref, best_master, registry)
        if not upath or not upath.exists():
            continue
        if unit_filter and not uref.startswith("sop://shared/"):
            if unit_filter.lower() not in uref.lower():
                continue
        selected.append((uref, upath, binds))
        _, ubody = parse_frontmatter(upath.read_text(encoding="utf-8"))
        fn = extract_field_notes(ubody)
        if fn:
            notes_pack.append((uref, fn))

    active_runs: List[Tuple[Path, Dict[str, object]]] = []
    if runs_dir.exists():
        for rf in sorted(runs_dir.rglob("run.yaml")):
            if RUNS_ARCHIVE_DIRNAME in rf.relative_to(runs_dir).parts:
                continue
            rdata = parse_yaml_block(rf.read_text(encoding="utf-8"))
            st = str(rdata.get("status", ""))
            touches = rdata.get("also_touches", []) if isinstance(rdata.get("also_touches"), list) else []
            if st in ("running", "blocked", "awaiting_signoff") and (rdata.get("sop_id") == mid or mid in touches):
                active_runs.append((rf, rdata))

    act_paths = list(dict.fromkeys([ws_path, best_master] + [p for _, p, _ in selected] + [r for r, _ in active_runs]))
    act_bytes = sum(p.stat().st_size for p in act_paths if p.exists())
    all_files = [p for p in ws_dir.rglob("*") if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts]
    total_bytes = sum(p.stat().st_size for p in all_files)

    print(f'=== SOP.md SPARSE ACTIVATION PACK (Query: "{query}") ===')
    print(f"Master   : `{mid}` — {best_fm.get('title')} (gate={best_fm.get('gate')})")
    if env:
        env_preview = " | ".join(f"{k}={v}" for k, v in env.items())
        print(f"Env SSOT : {env_preview}")
    print(f"\n1. Activated Procedural Nodes ({len(selected)}):")
    for idx, (uref, _, binds) in enumerate(selected, start=1):
        b_str = f"  bind={binds}" if binds else ""
        print(f"   {idx}. {uref}{b_str}")

    print(f"\n2. Auto-Resumed Episodic Runs ({len(active_runs)}):")
    if not active_runs:
        print("   (None — ready to initialize a fresh run.yaml)")
    for _, rdata in active_runs:
        print(f"   - `{rdata.get('run_id')}` [status={rdata.get('status')}, stage={rdata.get('stage')}]")
        for b in (rdata.get("blockers", []) if isinstance(rdata.get("blockers"), list) else []):
            print(f"     * blocker: {b}")

    print("\n3. Inherited Living Memory (`Field Notes`):")
    for uref, notes in notes_pack:
        for n in notes:
            print(f"   [{uref}] {n}")

    trails_summary = evaluate_trails(tfiles, today)
    if any(trails_summary.values()):
        print(f"\n4. Stigmergic Trail Routing (today={today}):")
        print_trails_summary(trails_summary, indent="   ")

    reduction = (1.0 - act_bytes / total_bytes) * 100.0 if total_bytes else 0.0
    print("\n5. Sparse Activation Footprint:")
    print(f"   - Activated: {len(act_paths)}/{len(all_files)} files ({act_bytes:,}/{total_bytes:,} bytes, {reduction:.1f}% filtered)")
    hints = check_compaction_hints(tfiles, runs_dir)
    if hints:
        print("\n6. Compaction Hints (Hot/Cold Consolidation):")
        for h in hints:
            print(f"   - {h}")
    return 0


def cmd_impact(ws_file_str: str, target_ref: str) -> int:
    ws_path = Path(ws_file_str).resolve()
    ctx = load_workspace(ws_path)
    registry: Dict[str, Path] = ctx["registry"]  # type: ignore[assignment]
    masters: List[Path] = ctx["masters"]  # type: ignore[assignment]
    norm_ref = target_ref if target_ref.startswith("sop://") else f"sop://{target_ref}"
    target_path = registry.get(norm_ref)

    hits: List[Tuple[str, str]] = []
    for mp in masters:
        if not mp.exists():
            continue
        fm, _ = parse_frontmatter(mp.read_text(encoding="utf-8"))
        if not fm:
            continue
        for uitem in (fm.get("units", []) if isinstance(fm.get("units"), list) else []):
            uref, _ = normalize_unit_entry(uitem)
            if uref == norm_ref or (target_path and resolve_unit_ref(uref, mp, registry) == target_path):
                hits.append((str(fm.get("id")), str(fm.get("title"))))
                break

    print(f"Impact & Memory Propagation Radius for `{norm_ref}`: {len(hits)} Master thread(s)")
    for hid, title in hits:
        print(f"  - `{hid}` ({title})")
    return 0


def cmd_graph(ws_file_str: str) -> int:
    ws_path = Path(ws_file_str).resolve()
    ctx = load_workspace(ws_path)
    registry: Dict[str, Path] = ctx["registry"]  # type: ignore[assignment]
    masters: List[Path] = ctx["masters"]  # type: ignore[assignment]

    usage: Dict[str, int] = {}
    edges: List[Tuple[str, str]] = []
    m_labels: Dict[str, str] = {}
    u_labels: Dict[str, str] = {}

    for mp in masters:
        if not mp.exists():
            continue
        fm, _ = parse_frontmatter(mp.read_text(encoding="utf-8"))
        if not fm:
            continue
        mid = str(fm.get("id"))
        m_labels[mid] = str(fm.get("title"))
        for uitem in (fm.get("units", []) if isinstance(fm.get("units"), list) else []):
            uref, _ = normalize_unit_entry(uitem)
            uid = re.sub(r"[^a-zA-Z0-9_]", "_", uref)
            upath = resolve_unit_ref(uref, mp, registry)
            if upath and upath.exists():
                ufm, _ = parse_frontmatter(upath.read_text(encoding="utf-8"))
                lbl = str(ufm.get("id")) if ufm else upath.stem
            else:
                lbl = uref
            prefix = "[SHARED] " if uref.startswith("sop://") else "[LOCAL] "
            u_labels[uid] = f"{prefix}{lbl}"
            usage[uid] = usage.get(uid, 0) + 1
            edges.append((mid, uid))

    print("```mermaid")
    print("flowchart LR")
    for mid, title in m_labels.items():
        sm = re.sub(r"[^a-zA-Z0-9_]", "_", mid)
        print(f'    {sm}["Master: {mid}<br/>{title}"]')
    for uid, label in u_labels.items():
        print(f'    {uid}(["{label}<br/>mounted by {usage.get(uid, 1)} thread(s)"])')
    for mid, uid in edges:
        sm = re.sub(r"[^a-zA-Z0-9_]", "_", mid)
        print(f"    {sm} --> {uid}")
    print("```")
    return 0


def cmd_backprop(ws_file_str: str, unit_ref: str, title: str, note: str) -> int:
    ws_path = Path(ws_file_str).resolve()
    ctx = load_workspace(ws_path)
    registry: Dict[str, Path] = ctx["registry"]  # type: ignore[assignment]
    norm_ref = unit_ref if unit_ref.startswith("sop://") else f"sop://{unit_ref}"
    upath = registry.get(norm_ref)
    if not upath or not upath.exists():
        print(f"[ERROR] Registered unit not found: `{norm_ref}`")
        return 1

    ym = dt.date.today().strftime("%Y-%m")
    entry = f"- [verified: {ym}] **{title}**: {note}"
    text = upath.read_text(encoding="utf-8")
    if title in text and note in text:
        print(f"[SKIP] Field Note already exists in `{norm_ref}`.")
        return 0
    if not text.endswith("\n"):
        text += "\n"
    text += entry + "\n"
    upath.write_text(text, encoding="utf-8")
    print(f"Backpropagated Field Note into `{norm_ref}` ({upath.name}):\n  + {entry}\n")
    return cmd_impact(ws_file_str, norm_ref)


def cmd_sanitize(target_str: str, allow_domains: List[str]) -> int:
    target = Path(target_str).resolve()
    if not target.exists():
        print(f"[ERROR] Path not found: {target}")
        return 1

    allowed = set(SAFE_EMAIL_DOMAINS) | {d.lower() for d in allow_domains}
    text_exts = {".md", ".yaml", ".yml", ".json", ".cff", ".txt", ".py", ".sh", ".csv", ".log"}
    files = [target] if target.is_file() else sorted(target.rglob("*"))

    findings: List[str] = []
    scanned = 0

    for fp in files:
        if not fp.is_file() or fp.name == "sop_cli.py":
            continue
        if any(p == ".git" or p == "__pycache__" for p in fp.parts):
            continue
        if fp.suffix.lower() not in text_exts and not fp.name.startswith("LICENSE"):
            continue

        scanned += 1
        rel = fp.relative_to(target if target.is_dir() else target.parent)
        try:
            lines = fp.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            continue

        for lineno, line in enumerate(lines, start=1):
            for label, pat in LOCAL_PATH_PATTERNS:
                m = pat.search(line)
                if m:
                    findings.append(f"{rel}:{lineno} [{label}] -> `{m.group(0)}`")
            for label, pat in SECRET_PATTERNS:
                m = pat.search(line)
                if m:
                    findings.append(f"{rel}:{lineno} [{label}] -> `{m.group(0)}`")
            for em in EMAIL_PATTERN.finditer(line):
                if em.group(1).lower() not in allowed:
                    findings.append(f"{rel}:{lineno} [Email `{em.group(0)}`] (use example.com or --allow-domain)")

    print(f"Sanitization scan completed across {scanned} file(s):")
    if findings:
        for item in findings:
            print(f"  [LEAK RISK] {item}")
        print(f"\nResult: BLOCKED ({len(findings)} item(s) flagged).")
        return 1
    print("\nResult: CLEAN (0 local paths, secrets, profile hashes, or private emails detected).")
    return 0


def cmd_init_run(master_sop_str: str, run_name: str) -> int:
    master_path = Path(master_sop_str).resolve()
    if not master_path.exists():
        print(f"[ERROR] File not found: {master_path}")
        return 1

    fm, _ = parse_frontmatter(master_path.read_text(encoding="utf-8"))
    if not fm or fm.get("kind") != "master":
        print(f"[ERROR] `{master_path.name}` is not a valid `kind: master` SOP.")
        return 1

    today = dt.date.today().isoformat()
    slug = re.sub(r"[^A-Za-z0-9_-]+", "-", run_name.strip()).strip("-") or "batch"
    run_id = f"{today}_{slug}"

    ws_file = find_nearest_workspace(master_path)
    registry: Dict[str, Path] = {}
    if ws_file:
        ws_ctx = load_workspace(ws_file)
        registry = ws_ctx["registry"]  # type: ignore[assignment]
        run_file = ws_ctx["runs_dir"] / run_id / "run.yaml"  # type: ignore[operator]
    else:
        run_file = master_path.parent / "runs" / run_id / "run.yaml"

    if run_file.exists():
        print(f"[ERROR] Run state file already exists: {run_file}")
        return 1

    inputs = fm.get("inputs") if isinstance(fm.get("inputs"), list) else []
    outputs = fm.get("outputs") if isinstance(fm.get("outputs"), list) else []
    units = fm.get("units") if isinstance(fm.get("units"), list) else []
    now_iso = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    lines = [
        f"# Shared State Bus (SOP.md v{fm.get('sop_version', '0.3')})",
        f"sop_id: {fm.get('id', 'unnamed-sop')}",
        f"run_id: {run_id}",
        "stage: 01_init",
        "status: running",
        f'created_at: "{now_iso}"',
        f'updated_at: "{now_iso}"',
        "",
        "artifacts:",
    ]
    seen_art: Set[str] = set()
    for art in list(inputs) + list(outputs):
        a = str(art)
        if a not in seen_art:
            seen_art.add(a)
            lines.append(f"  {a}: null")

    lines.append("")
    lines.append("units:")
    for uitem in units:
        uref, _ = normalize_unit_entry(uitem)
        upath = resolve_unit_ref(uref, master_path, registry)
        uid = Path(uref).stem.replace(".sop", "")
        ugate = "auto"
        if upath and upath.exists():
            ufm, _ = parse_frontmatter(upath.read_text(encoding="utf-8"))
            if ufm:
                uid = str(ufm.get("id", uid))
                ugate = str(ufm.get("gate", ugate))
        lines.append(f"  {uid}:")
        lines.append("    status: pending")
        lines.append(f"    gate: {ugate}")
        lines.append('    notes: ""')

    lines.append("")
    lines.append("blockers: []")

    run_file.parent.mkdir(parents=True, exist_ok=True)
    run_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Initialized shared state bus: {run_file}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="sop_cli.py",
        description=f"Domain-agnostic validator, sanitizer, Procedural Memory Graph & Stigmergy CLI for SOP.md (v{CLI_VERSION}).",
    )
    parser.add_argument("--version", action="version", version=f"sop-md {CLI_VERSION}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate", help="Validate SOP.md / *.sop.md contracts and unit links.")
    p_val.add_argument("path")

    p_vg = sub.add_parser("validate-graph", help="Validate a sop-workspace.yaml procedural memory graph.")
    p_vg.add_argument("workspace")

    p_act = sub.add_parser("activate", help="Intent-driven sparse activation, run.yaml resume & live stigmergy smell.")
    p_act.add_argument("workspace")
    p_act.add_argument("--query", required=True)
    p_act.add_argument("--unit", default=None, help="Optional filter to narrow non-shared platform/unit nodes.")
    p_act.add_argument("--today", default=None, help="Optional YYYY-MM-DD reference date for trail decay.")

    p_tr = sub.add_parser("trail", help="Atomically append a canonical 1-line stigmergic footprint (+/-/x/~/!) to trails.log.")
    p_tr.add_argument("workspace")
    p_tr.add_argument("symbol", choices=["+", "-", "x", "~", "!"])
    p_tr.add_argument("target")
    p_tr.add_argument("note")
    p_tr.add_argument("--date", default=None, help="Optional YYYY-MM-DD date (default: today).")
    p_tr.add_argument("--until", default=None, help="Optional YYYY-MM-DD cooldown expiry for `~` footprints.")
    p_tr.add_argument("--req", action="append", default=[], help="Optional precondition gate token (e.g. `stars>=25`, repeatable).")

    p_sm = sub.add_parser("smell", help="Evaluate live half-life decayed stigmergic trails across workspace + extends.")
    p_sm.add_argument("workspace")
    p_sm.add_argument("--today", default=None, help="Optional YYYY-MM-DD date (default: today).")

    p_imp = sub.add_parser("impact", help="Show all Master SOPs mounting a shared unit (blast/propagation radius).")
    p_imp.add_argument("workspace")
    p_imp.add_argument("unit_ref")

    p_g = sub.add_parser("graph", help="Render the workspace Procedural Memory Graph as a Mermaid flowchart.")
    p_g.add_argument("workspace")

    p_bp = sub.add_parser("backprop", help="Append a verified pattern-level Field Note to a shared unit.")
    p_bp.add_argument("workspace")
    p_bp.add_argument("unit_ref")
    p_bp.add_argument("--title", required=True)
    p_bp.add_argument("--note", required=True)

    p_san = sub.add_parser("sanitize", help="Scan files for leaked local paths, secrets, profile IDs, or private emails.")
    p_san.add_argument("path")
    p_san.add_argument("--allow-domain", action="append", default=[])

    p_init = sub.add_parser("init-run", help="Initialize a new run.yaml instance from a Master SOP.")
    p_init.add_argument("master_sop")
    p_init.add_argument("--name", required=True)

    args = parser.parse_args()
    if args.command == "validate":
        return cmd_validate(args.path)
    if args.command == "validate-graph":
        return cmd_validate_graph(args.workspace)
    if args.command == "activate":
        return cmd_activate(args.workspace, args.query, args.unit, args.today)
    if args.command == "trail":
        return cmd_trail(args.workspace, args.symbol, args.target, args.note, args.date, args.until, args.req)
    if args.command == "smell":
        return cmd_smell(args.workspace, args.today)
    if args.command == "impact":
        return cmd_impact(args.workspace, args.unit_ref)
    if args.command == "graph":
        return cmd_graph(args.workspace)
    if args.command == "backprop":
        return cmd_backprop(args.workspace, args.unit_ref, args.title, args.note)
    if args.command == "sanitize":
        return cmd_sanitize(args.path, args.allow_domain)
    if args.command == "init-run":
        return cmd_init_run(args.master_sop, args.name)
    return 1


if __name__ == "__main__":
    sys.exit(main())
