#!/usr/bin/env python3
"""
sop_cli.py — Domain-agnostic workflow contract validator, routing log evaluator & hygiene scanner for SOP.md (v0.3.3).

Requires ONLY Python 3.8+ standard library (zero external dependencies).

Commands (workspace/path defaults to `.` with automatic upward `sop-workspace.yaml` discovery):
  python3 scripts/sop_cli.py validate [path]
  python3 scripts/sop_cli.py validate-graph [workspace_or_dir]
  python3 scripts/sop_cli.py activate [workspace_or_dir] --query "<intent>" [--unit <filter>] [--today YYYY-MM-DD] [--all-trails]
  python3 scripts/sop_cli.py trail [workspace_or_dir] <+|-|x|~|!> <target> "<note>" [--date YYYY-MM-DD] [--until YYYY-MM-DD] [--req "<cond>"] [--local]
  python3 scripts/sop_cli.py smell [workspace_or_dir] [--today YYYY-MM-DD] [--target <substr>] [--limit <N>]
  python3 scripts/sop_cli.py impact <workspace_or_dir> <unit_ref>
  python3 scripts/sop_cli.py graph [workspace_or_dir]
  python3 scripts/sop_cli.py backprop <workspace_or_dir> <unit_ref> --title "<t>" --note "<n>"
  python3 scripts/sop_cli.py sanitize [path] [--allow-domain <domain>]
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


CLI_VERSION = "0.3.3"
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
ACTIVATE_DEFAULT_ACTIVE_TRAIL_LIMIT = 10


def safe_read_text(path: Path) -> Tuple[Optional[str], Optional[str]]:
    """Read UTF-8 (including UTF-8 BOM) text safely without unhandled UnicodeDecodeError or OSError."""
    try:
        return path.read_text(encoding="utf-8-sig"), None
    except UnicodeDecodeError as exc:
        return None, f"Invalid UTF-8 encoding in `{path}` ({exc.reason})"
    except OSError as exc:
        return None, f"Cannot read `{path}` ({exc.strerror or exc})"


def parse_iso_date_safe(raw: str) -> Optional[dt.date]:
    try:
        return dt.date.fromisoformat(raw)
    except (TypeError, ValueError):
        return None


def strip_yaml_inline_comment(val: str) -> str:
    """Strip unquoted `# ...` inline comments while preserving `#` inside single or double quotes."""
    in_quote: Optional[str] = None
    escaped = False
    for idx, ch in enumerate(val):
        if escaped:
            escaped = False
            continue
        if ch == "\\" and in_quote == '"':
            escaped = True
            continue
        if ch in ('"', "'"):
            if in_quote is None:
                in_quote = ch
            elif in_quote == ch:
                in_quote = None
            continue
        if ch == "#" and in_quote is None and (idx == 0 or val[idx - 1].isspace()):
            return val[:idx].rstrip()
    return val.rstrip()


def unquote_yaml_scalar(val: str) -> str:
    cleaned = strip_yaml_inline_comment(val).strip()
    if len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in ('"', "'"):
        inner = cleaned[1:-1]
        if cleaned[0] == '"':
            inner = inner.replace('\\"', '"').replace("\\\\", "\\")
        else:
            inner = inner.replace("''", "'")
        return inner
    return cleaned


def split_flow_items(inner: str, sep: str = ",") -> List[str]:
    """Split flow sequence/map items on unquoted separators."""
    items: List[str] = []
    buf: List[str] = []
    in_quote: Optional[str] = None
    escaped = False
    for ch in inner:
        if escaped:
            buf.append(ch)
            escaped = False
            continue
        if ch == "\\" and in_quote == '"':
            buf.append(ch)
            escaped = True
            continue
        if ch in ('"', "'"):
            if in_quote is None:
                in_quote = ch
            elif in_quote == ch:
                in_quote = None
            buf.append(ch)
            continue
        if ch == sep and in_quote is None:
            piece = "".join(buf).strip()
            if piece:
                items.append(piece)
            buf = []
            continue
        buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        items.append(tail)
    return items


def parse_yaml_block(text: str) -> Dict[str, object]:
    """Pure-stdlib YAML subset parser supporting flat maps/lists, flow collections, and `units` with optional `use:`/`bind:`."""
    data: Dict[str, object] = {}
    section: Optional[str] = None
    in_bind = False
    current_unit: Optional[Dict[str, object]] = None
    multiline_key: Optional[str] = None
    multiline_style: str = ">"
    multiline_buf: List[str] = []

    def flush_multiline() -> None:
        nonlocal multiline_key, multiline_buf
        if multiline_key is not None:
            if multiline_style.startswith("|"):
                data[multiline_key] = "\n".join(multiline_buf).strip("\n")
            else:
                data[multiline_key] = " ".join(s.strip() for s in multiline_buf if s.strip())
            multiline_key = None
            multiline_buf = []

    cleaned_text = text.lstrip("\ufeff")
    for raw in cleaned_text.splitlines():
        expanded = raw.expandtabs(2)
        stripped = expanded.strip()
        indent = len(expanded) - len(expanded.lstrip(" "))

        if multiline_key is not None:
            if not stripped:
                multiline_buf.append("")
                continue
            if indent >= 2:
                multiline_buf.append(expanded[2:] if multiline_style.startswith("|") else stripped)
                continue
            flush_multiline()

        if not stripped or stripped.startswith("#"):
            continue

        if indent == 0 and ":" in stripped and not stripped.startswith("- "):
            section = None
            in_bind = False
            current_unit = None
            key_raw, rest_raw = stripped.split(":", 1)
            key = unquote_yaml_scalar(key_raw)
            rest = strip_yaml_inline_comment(rest_raw).strip()
            if rest in (">", ">-", "|", "|-"):
                multiline_key = key
                multiline_style = rest
                multiline_buf = []
            elif rest == "":
                section = key
                data[key] = [] if key in ("masters", "units", "blockers", "triggers", "inputs", "outputs", "extends") else {}
            elif rest.startswith("[") and rest.endswith("]"):
                inner = rest[1:-1].strip()
                data[key] = [unquote_yaml_scalar(x) for x in split_flow_items(inner)] if inner else []
            elif rest == "{}":
                data[key] = {}
            else:
                data[key] = unquote_yaml_scalar(rest_raw)
            continue

        if section == "units":
            units_list = data.setdefault("units", [])
            if isinstance(units_list, list):
                if indent >= 2 and (stripped == "-" or stripped.startswith("- ")):
                    in_bind = False
                    item_body = stripped[1:].strip()
                    if not item_body:
                        continue
                    if item_body.startswith("use:"):
                        ref = unquote_yaml_scalar(item_body.split(":", 1)[1])
                        current_unit = {"use": ref, "bind": {}}
                        units_list.append(current_unit)
                    else:
                        ref = unquote_yaml_scalar(item_body)
                        current_unit = {"use": ref, "bind": {}}
                        units_list.append(current_unit)
                    continue
                if indent >= 4 and stripped.startswith("bind:") and current_unit is not None:
                    rest = strip_yaml_inline_comment(stripped.split(":", 1)[1]).strip()
                    if rest.startswith("{") and rest.endswith("}"):
                        for pair in split_flow_items(rest[1:-1]):
                            if ":" in pair:
                                bk, bv = pair.split(":", 1)
                                current_unit["bind"][unquote_yaml_scalar(bk)] = unquote_yaml_scalar(bv)  # type: ignore[index]
                        in_bind = False
                    else:
                        in_bind = True
                    continue
                if indent >= 6 and in_bind and ":" in stripped and current_unit is not None:
                    bk, bv = stripped.split(":", 1)
                    current_unit["bind"][unquote_yaml_scalar(bk)] = unquote_yaml_scalar(bv)  # type: ignore[index]
                    continue

        if section and indent >= 2:
            if stripped == "-" or stripped.startswith("- "):
                item_val = unquote_yaml_scalar(stripped[1:])
                lst = data.get(section)
                if not isinstance(lst, list):
                    lst = []
                    data[section] = lst
                if item_val:
                    lst.append(item_val)
            elif ":" in stripped:
                mp = data.get(section)
                if not isinstance(mp, dict):
                    mp = {}
                    data[section] = mp
                mk, mv = stripped.split(":", 1)
                mk_clean = unquote_yaml_scalar(mk)
                mv_clean = unquote_yaml_scalar(mv)
                if mk_clean:
                    mp[mk_clean] = mv_clean

    flush_multiline()
    return data


def parse_frontmatter(text: str) -> Tuple[Optional[Dict[str, object]], str]:
    cleaned = text.lstrip("\ufeff")
    lines = cleaned.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, cleaned
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() in ("---", "..."):
            end_idx = idx
            break
    if end_idx is None:
        return None, cleaned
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
    cur = start_path.resolve() if start_path.exists() else start_path
    if cur.is_file():
        cur = cur.parent
    while True:
        cand = cur / "sop-workspace.yaml"
        if cand.is_file():
            return cand
        if cur.parent == cur:
            break
        cur = cur.parent
    return None


def resolve_workspace_arg(ws_arg: Optional[str]) -> Tuple[Optional[Path], Optional[str]]:
    """Accept an explicit sop-workspace.yaml file, a directory, or None/'.' (upward auto-discovery)."""
    raw = ws_arg or "."
    p = Path(raw).resolve()
    if not p.exists():
        return None, f"Workspace path not found: {p}"
    if p.is_file():
        return p, None
    if p.is_dir():
        found = find_nearest_workspace(p)
        if found:
            return found, None
        return None, f"No `sop-workspace.yaml` found in `{p}` or any parent directory."
    return None, f"Invalid workspace path: {p}"


def load_workspace(ws_file: Path, _seen: Optional[Set[Path]] = None, _stack: Optional[Set[Path]] = None) -> Dict[str, object]:
    ws_resolved = ws_file.resolve()
    seen = set(_seen) if _seen is not None else set()
    stack = set(_stack) if _stack is not None else set()
    empty_ctx: Dict[str, object] = {
        "ws_dir": ws_resolved.parent,
        "env": {},
        "mounts": {},
        "registry": {},
        "masters": [],
        "runs_dir": ws_resolved.parent / "runs",
        "trails_file": ws_resolved.parent / "trails.log",
        "write_trails_file": ws_resolved.parent / "trails.log",
        "trails_files": [],
        "extends_cycles": [],
        "load_errors": [],
    }
    if ws_resolved in stack:
        cyc = dict(empty_ctx)
        cyc["extends_cycles"] = [f"Circular workspace extends detected at `{ws_resolved.name}`"]
        return cyc
    if ws_resolved in seen:
        return dict(empty_ctx)
    seen.add(ws_resolved)
    stack.add(ws_resolved)

    ws_dir = ws_resolved.parent
    raw_txt, read_err = safe_read_text(ws_resolved)
    if raw_txt is None:
        err_ctx = dict(empty_ctx)
        err_ctx["load_errors"] = [read_err or f"Unreadable workspace file: {ws_resolved}"]
        return err_ctx
    ws = parse_yaml_block(raw_txt)

    env: Dict[str, str] = {}
    mounts: Dict[str, Path] = {}
    registry: Dict[str, Path] = {}
    masters: List[Path] = []
    trails_files: List[Path] = []
    extends_cycles: List[str] = []
    load_errors: List[str] = []

    ext_val = ws.get("extends")
    if isinstance(ext_val, list):
        raw_extends = [str(x) for x in ext_val if str(x).strip()]
    elif isinstance(ext_val, str) and ext_val.strip():
        raw_extends = [ext_val.strip()]
    else:
        raw_extends = []

    for ext in raw_extends:
        cand_parent = (ws_dir / ext).resolve()
        if cand_parent.is_dir():
            cand_parent = (cand_parent / "sop-workspace.yaml").resolve()
        if cand_parent.is_file():
            pctx = load_workspace(cand_parent, seen, stack)
            env.update(pctx["env"])  # type: ignore[arg-type]
            mounts.update(pctx["mounts"])  # type: ignore[arg-type]
            registry.update(pctx["registry"])  # type: ignore[arg-type]
            for pm in pctx["masters"]:  # type: ignore[union-attr]
                if pm not in masters:
                    masters.append(pm)
            extends_cycles.extend(pctx.get("extends_cycles", []))  # type: ignore[arg-type]
            load_errors.extend(pctx.get("load_errors", []))  # type: ignore[arg-type]
            for tf in pctx["trails_files"]:  # type: ignore[union-attr]
                if tf not in trails_files:
                    trails_files.append(tf)
        else:
            load_errors.append(f"Workspace `{ws_resolved.name}` extends missing target: {cand_parent}")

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
    for m in raw_masters:
        mp = (ws_dir / str(m)).resolve()
        if mp not in masters:
            masters.append(mp)

    runs_dir = (ws_dir / str(ws.get("runs_dir", "runs"))).resolve()
    declared_local_trails = "trails_file" in ws
    local_trails = (ws_dir / str(ws.get("trails_file", "trails.log"))).resolve()
    inherited_existing_trails = [tf for tf in trails_files if tf.is_file()]
    if local_trails not in trails_files:
        trails_files.append(local_trails)

    # Thin Anchor workspaces without an explicit trails_file or local trails.log write back to the inherited hub log
    if declared_local_trails or local_trails.is_file() or not inherited_existing_trails:
        write_trails_file = local_trails
    else:
        write_trails_file = inherited_existing_trails[-1]

    return {
        "ws_dir": ws_dir,
        "env": env,
        "mounts": mounts,
        "registry": registry,
        "masters": masters,
        "runs_dir": runs_dir,
        "trails_file": local_trails,
        "write_trails_file": write_trails_file,
        "trails_files": trails_files,
        "extends_cycles": extends_cycles,
        "load_errors": load_errors,
    }


def lint_trails_file(tf: Path) -> List[str]:
    """Check a trails.log file for schema drift (blank lines, invalid dates, redundant prefixes, extra pipes)."""
    issues: List[str] = []
    if not tf.is_file():
        return issues
    raw_txt, read_err = safe_read_text(tf)
    if raw_txt is None:
        return [f"{tf.name}:1: {read_err}"]
    for idx, raw in enumerate(raw_txt.splitlines(), start=1):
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
        d_raw, sym, target, note = parts[0], parts[1], parts[2], "|".join(parts[3:])
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", d_raw) or parse_iso_date_safe(d_raw) is None:
            issues.append(f"{tf.name}:{idx}: invalid calendar date `{d_raw}` (expected valid `YYYY-MM-DD`)")
        if sym not in VALID_TRAIL_SYMBOLS:
            issues.append(f"{tf.name}:{idx}: invalid symbol `{sym}`")
        if not target or target.startswith("target:") or any(ch.isspace() for ch in target):
            issues.append(f"{tf.name}:{idx}: non-canonical target `{target}` (omit `target:` prefix and spaces)")
        for um in re.finditer(r"\buntil:([^\s;,|]+)", note):
            u_tok = um.group(1)
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", u_tok) or parse_iso_date_safe(u_tok) is None:
                issues.append(f"{tf.name}:{idx}: invalid `until:{u_tok}` date (expected valid `YYYY-MM-DD`)")
    return issues


def evaluate_trails(
    trails_files: List[Path],
    today: dt.date,
    target_filter: Optional[str] = None,
) -> Dict[str, List[Tuple[str, float, str, str]]]:
    """Compute read-time half-life decayed routing state across workspace + inherited trails.log."""
    state: Dict[str, Dict[str, object]] = {}
    filt = target_filter.lower() if target_filter else None
    seq = 0

    for tf in trails_files:
        if not tf.is_file():
            continue
        raw_txt, _ = safe_read_text(tf)
        if raw_txt is None:
            continue
        for raw in raw_txt.splitlines():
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
            ev_date = parse_iso_date_safe(d_str)
            if ev_date is None:
                continue
            target = target_raw[7:].strip() if target_raw.startswith("target:") else target_raw
            if not target or any(ch.isspace() for ch in target):
                continue
            if filt and filt not in target.lower():
                continue

            seq += 1
            order_key = (ev_date, seq)
            age = max(0, (today - ev_date).days)
            info = state.setdefault(
                target,
                {
                    "score": 0.0,
                    "last_pos": None,
                    "last_pos_key": None,
                    "last_neg": None,
                    "last_neg_key": None,
                    "hard_inhibit_date": None,
                    "hard_inhibit_key": None,
                    "cooldown_until": None,
                    "cooldown_date": None,
                    "cooldown_key": None,
                    "cooldown_reqs": [],
                    "last_incident_date": None,
                    "last_incident_key": None,
                    "notes": [],
                },
            )
            info["notes"].append((order_key, f"[{d_str} {sym}] {note}"))  # type: ignore[union-attr]
            if sym == "+":
                # When a verified `+` supersedes a prior `x` hard inhibit, clear pre-recovery veto debt
                if info["hard_inhibit_key"] is not None and order_key > info["hard_inhibit_key"]:  # type: ignore[operator]
                    if float(info["score"]) < 0.0:  # type: ignore[arg-type]
                        info["score"] = 0.0
                info["score"] = float(info["score"]) + 1.0 * math.pow(2.0, -age / 30.0)  # type: ignore[arg-type]
                if info["last_pos_key"] is None or order_key > info["last_pos_key"]:  # type: ignore[operator]
                    info["last_pos"] = ev_date
                    info["last_pos_key"] = order_key
                # If this positive verification occurred chronologically after a cooldown/precondition, clear stale cooldown gates
                if info["cooldown_key"] is not None and order_key > info["cooldown_key"]:  # type: ignore[operator]
                    info["cooldown_until"] = None
                    info["cooldown_reqs"] = []
            elif sym == "-":
                info["score"] = float(info["score"]) - 0.6 * math.pow(2.0, -age / 45.0)  # type: ignore[arg-type]
                if info["last_neg_key"] is None or order_key > info["last_neg_key"]:  # type: ignore[operator]
                    info["last_neg"] = ev_date
                    info["last_neg_key"] = order_key
            elif sym == "x":
                info["score"] = float(info["score"]) - 2.5 * math.pow(2.0, -age / 150.0)  # type: ignore[arg-type]
                if info["hard_inhibit_key"] is None or order_key > info["hard_inhibit_key"]:  # type: ignore[operator]
                    info["hard_inhibit_date"] = ev_date
                    info["hard_inhibit_key"] = order_key
            elif sym == "~":
                is_newer_cd = info["cooldown_key"] is None or order_key > info["cooldown_key"]  # type: ignore[operator]
                if is_newer_cd:
                    info["cooldown_date"] = ev_date
                    info["cooldown_key"] = order_key
                # Ignore stale historical cooldowns that were already superseded by a newer `+`
                if info["last_pos_key"] is not None and order_key < info["last_pos_key"]:  # type: ignore[operator]
                    continue
                m = re.search(r"\buntil:(\d{4}-\d{2}-\d{2})\b", note)
                if m:
                    cd = parse_iso_date_safe(m.group(1))
                    if cd is not None:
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
                if info["last_incident_key"] is None or order_key > info["last_incident_key"]:  # type: ignore[operator]
                    info["last_incident_date"] = ev_date
                    info["last_incident_key"] = order_key

    active: List[Tuple[str, float, str, str]] = []
    cooling: List[Tuple[str, float, str, str]] = []
    check_req: List[Tuple[str, float, str, str]] = []
    inhibited: List[Tuple[str, float, str, str]] = []
    regrown: List[Tuple[str, float, str, str]] = []

    for target, info in state.items():
        score = round(float(info["score"]), 3)  # type: ignore[arg-type]
        cd: Optional[dt.date] = info["cooldown_until"]  # type: ignore[assignment]
        cd_key = info["cooldown_key"]
        cd_reqs: List[str] = info["cooldown_reqs"]  # type: ignore[assignment]
        inh_d: Optional[dt.date] = info["hard_inhibit_date"]  # type: ignore[assignment]
        inh_key = info["hard_inhibit_key"]
        last_pos: Optional[dt.date] = info["last_pos"]  # type: ignore[assignment]
        last_pos_key = info["last_pos_key"]
        last_neg: Optional[dt.date] = info["last_neg"]  # type: ignore[assignment]
        inc_key = info["last_incident_key"]
        notes: List[Tuple[Tuple[dt.date, int], str]] = info["notes"]  # type: ignore[assignment]
        latest = max(notes, key=lambda x: x[0])[1] if notes else ""

        activity_dates = [d for d in (last_pos, last_neg) if d is not None]
        last_activity = max(activity_dates) if activity_dates else None
        req_suffix = f" (req: {', '.join(cd_reqs)})" if cd_reqs else ""
        cd_active = cd is not None and today <= cd and (last_pos_key is None or (cd_key is not None and cd_key > last_pos_key))  # type: ignore[operator]
        req_active = bool(cd_reqs) and (last_pos_key is None or (cd_key is not None and cd_key > last_pos_key))  # type: ignore[operator]

        # Precedence: Hard inhibit (x) > Active cooldown (~) > Unverified precondition gate (req:) > Active friction (-) > Regrown/Faded > Active/Neutral
        if inh_d is not None and (last_pos_key is None or (inh_key is not None and inh_key > last_pos_key)):  # type: ignore[operator]
            age = max(0, (today - inh_d).days)
            tag = f"OLD INHIBIT ({age}d ago) — still pruned, ask human if re-check needed" if age >= 150 else f"HARD INHIBITED ({age}d ago)"
            inhibited.append((target, score, tag, latest))
        elif cd_active:
            cooling.append((target, score, f"cooldown until {cd}{req_suffix}", latest))
        elif req_active:
            check_req.append((target, score, f"verify precondition: {', '.join(cd_reqs)}", latest))
        elif score <= -0.15:
            inhibited.append((target, score, "recent negative friction", latest))
        elif last_activity is not None and abs(score) < 0.15 and (today - last_activity).days >= 90:
            age = (today - last_activity).days
            regrown.append((target, score, f"faded trail (inactive {age}d)", latest))
        elif last_activity is None:
            active.append((target, score, "neutral (! incident log — check note)", latest))
        elif inc_key is not None and (last_pos_key is None or inc_key > last_pos_key):  # type: ignore[operator]
            active.append((target, score, "active (latest: ! incident — check note)", latest))
        else:
            active.append((target, score, "active trail", latest))

    # Sort incident-flagged items and higher strengths clearly
    active.sort(key=lambda x: (1 if "! incident" in x[2] else 0, x[1]), reverse=True)
    return {"active": active, "cooling": cooling, "check_req": check_req, "inhibited": inhibited, "regrown": regrown}


def print_trails_summary(
    summary: Dict[str, List[Tuple[str, float, str, str]]],
    indent: str = "   ",
    active_limit: Optional[int] = None,
) -> None:
    if summary["inhibited"]:
        print(f"{indent}[INHIBITED — DO NOT ROUTE]")
        for t, sc, tag, note in summary["inhibited"]:
            print(f"{indent}  - {t:20s} | strength={sc:+.3f} | {tag} | {note}")
    if summary["cooling"]:
        print(f"{indent}[COOLDOWN]")
        for t, sc, tag, note in summary["cooling"]:
            print(f"{indent}  - {t:20s} | base={sc:+.3f}     | {tag} | {note}")
    if summary.get("check_req"):
        print(f"{indent}[PRECONDITION GATE — VERIFY BEFORE ROUTING]")
        for t, sc, tag, note in summary["check_req"]:
            print(f"{indent}  - {t:20s} | base={sc:+.3f}     | {tag} | {note}")
    if summary["active"]:
        act_items = summary["active"]
        shown = act_items[:active_limit] if (active_limit and active_limit > 0) else act_items
        omitted = len(act_items) - len(shown)
        print(f"{indent}[ACTIVE]")
        for t, sc, tag, note in shown:
            print(f"{indent}  - {t:20s} | strength={sc:+.3f} | {tag} | {note}")
        if omitted > 0:
            print(f"{indent}  ... (+{omitted} more active target(s); run `sop_cli.py smell` or pass `--all-trails` for full list)")
    if summary["regrown"]:
        print(f"{indent}[FADED — INACTIVE >= 90D]")
        for t, sc, tag, note in summary["regrown"]:
            print(f"{indent}  - {t:20s} | strength={sc:+.3f} | {tag} | {note}")


def check_compaction_hints(tfiles: List[Path], runs_dir: Optional[Path] = None) -> List[str]:
    """Lightweight read-only sentinel hints for hot/cold archival compaction (zero automatic file mutation)."""
    hints: List[str] = []
    for tf in tfiles:
        if not tf.is_file():
            continue
        raw_txt, _ = safe_read_text(tf)
        if raw_txt is None:
            continue
        entries = sum(1 for raw in raw_txt.splitlines() if raw.strip() and not raw.strip().startswith("#"))
        if entries > TRAILS_SOFT_CAP_LINES:
            hints.append(
                f"`{tf.name}` has {entries} entries (soft cap: {TRAILS_SOFT_CAP_LINES}); "
                "fold stale lines into `archive/trails-YYYY.log` per header Compaction Policy (ALWAYS preserve active `x` vetoes)."
            )
    if runs_dir and runs_dir.is_dir():
        stale_runs = 0
        for rf in runs_dir.rglob("run.yaml"):
            if RUNS_ARCHIVE_DIRNAME in rf.relative_to(runs_dir).parts:
                continue
            raw_txt, _ = safe_read_text(rf)
            if raw_txt is None:
                continue
            rdata = parse_yaml_block(raw_txt)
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
    force_local: bool = False,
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
    ws_path, ws_err = resolve_workspace_arg(ws_file_str)
    if ws_path is None:
        print(f"[ERROR] {ws_err}")
        return 1
    ctx = load_workspace(ws_path)
    tf: Path = ctx["trails_file"] if force_local else ctx["write_trails_file"]  # type: ignore[assignment]
    day = date_str or dt.date.today().isoformat()
    if parse_iso_date_safe(day) is None:
        print(f"[ERROR] Invalid `--date` `{day}` (expected valid ISO date `YYYY-MM-DD`).")
        return 1
    clean_note = " ".join(note.splitlines()).replace("|", "/").strip()
    tags: List[str] = []
    if until_str:
        if parse_iso_date_safe(until_str) is None:
            print(f"[ERROR] Invalid `--until` `{until_str}` (expected valid ISO date `YYYY-MM-DD`).")
            return 1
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
    tf.parent.mkdir(parents=True, exist_ok=True)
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
    print(f"Recorded trail outcome in `{tf}`:\n  {line.strip()}")
    for hint in check_compaction_hints([tf]):
        print(f"[Compaction Hint] {hint}")
    return 0


def cmd_smell(
    ws_file_str: str,
    today_str: Optional[str],
    target_filter: Optional[str] = None,
    active_limit: Optional[int] = None,
) -> int:
    ws_path, ws_err = resolve_workspace_arg(ws_file_str)
    if ws_path is None:
        print(f"[ERROR] {ws_err}")
        return 1
    if today_str:
        parsed_today = parse_iso_date_safe(today_str)
        if parsed_today is None:
            print(f"[ERROR] Invalid `--today` `{today_str}` (expected valid ISO date `YYYY-MM-DD`).")
            return 1
        today = parsed_today
    else:
        today = dt.date.today()

    ctx = load_workspace(ws_path)
    tfiles: List[Path] = ctx["trails_files"]  # type: ignore[assignment]
    runs_dir: Path = ctx["runs_dir"]  # type: ignore[assignment]
    summary = evaluate_trails(tfiles, today, target_filter=target_filter)
    existing = [p.name for p in tfiles if p.is_file()]
    filt_str = f", filter='{target_filter}'" if target_filter else ""
    print(f"=== SOP.md ROUTING LOG REPORT (today={today}, sources={len(existing)}{filt_str}) ===")
    for lerr in ctx.get("load_errors", []):  # type: ignore[union-attr]
        print(f"   [WARN] {lerr}")
    if not any(summary.values()):
        msg = f"No routing entries matching `{target_filter}`." if target_filter else "No routing entries recorded yet."
        print(f"   ({msg})")
    else:
        print_trails_summary(summary, indent="   ", active_limit=active_limit)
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
        if not fp.is_file():
            continue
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
        raw_txt, read_err = safe_read_text(sop_path)
        if raw_txt is None:
            errors.append(f"{rel}: {read_err}")
            continue
        fm, body = parse_frontmatter(raw_txt)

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
            if "state_file" in fm and not str(fm.get("state_file", "")).strip():
                errors.append(f"{rel}: Master SOP `state_file` cannot be empty when declared.")
            if "units" not in fm:
                errors.append(f"{rel}: Master SOP missing required field `units`.")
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
                    if not resolved or not resolved.is_file():
                        errors.append(f"{rel}: Broken Sub-SOP reference -> `{uref}`")
            else:
                errors.append(f"{rel}: `units` must be a non-empty YAML list.")

        elif kind == "sub":
            for s_opt in ("inputs", "outputs"):
                if s_opt in fm and not isinstance(fm.get(s_opt), list):
                    errors.append(f"{rel}: Sub-SOP `{s_opt}` must be a YAML list when declared.")
            if not RFC2119_PATTERN.search(body):
                warnings.append(f"{rel}: Sub-SOP body contains no RFC 2119 invariants (MUST / MUST NOT / SHOULD).")
            if "field notes" not in body.lower() and "备忘" not in body:
                warnings.append(f"{rel}: Sub-SOP should include a `Field Notes` operational lessons section.")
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


def _has_non_url_hardcoded_env(body: str, ev: str) -> bool:
    """Return True if `ev` (>= 16 chars) appears in prose outside URLs and Field Notes historical links."""
    if len(ev) < 16 or ev not in body:
        return False
    main_body = re.split(r"^##\s+Field Notes", body, maxsplit=1, flags=re.IGNORECASE | re.MULTILINE)[0]
    stripped_urls = re.sub(r"https?://[^\s)`\"'>]+", "", main_body)
    return ev in stripped_urls


def cmd_validate_graph(ws_file_str: str) -> int:
    ws_path, ws_err = resolve_workspace_arg(ws_file_str)
    if ws_path is None:
        print(f"[ERROR] {ws_err}")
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
    for lerr in ctx.get("load_errors", []):  # type: ignore[union-attr]
        errors.append(lerr)

    for alias, mp in mounts.items():
        if not mp.exists():
            errors.append(f"Mount `@{alias}` points to missing directory: {mp}")

    for uri, up in registry.items():
        if not up.is_file():
            errors.append(f"Registry `{uri}` points to missing file: {up}")
            continue
        raw_txt, read_err = safe_read_text(up)
        if raw_txt is None:
            errors.append(f"{up.name}: {read_err}")
            continue
        ufm, ubody = parse_frontmatter(raw_txt)
        if not ufm:
            errors.append(f"{up.name}: Missing frontmatter.")
            continue
        notes = extract_field_notes(ubody)
        if len(notes) > 12:
            warnings.append(f"{uri}: Field Notes has {len(notes)} entries (>12 soft cap; consolidate recommended).")
        for ek, ev in env.items():
            if _has_non_url_hardcoded_env(ubody, ev):
                warnings.append(
                    f"[ENV-SSOT] {uri} hardcodes env value `{ev}`; reference `env.{ek}` symbolically instead."
                )

    for mpath in masters:
        if not mpath.is_file():
            errors.append(f"Master SOP not found: {mpath}")
            continue
        m_txt, m_err = safe_read_text(mpath)
        if m_txt is None:
            errors.append(f"{mpath.name}: {m_err}")
            continue
        fm, _ = parse_frontmatter(m_txt)
        if not fm:
            errors.append(f"{mpath.name}: Missing frontmatter.")
            continue

        available: Set[str] = set(str(x) for x in fm.get("inputs", [])) if isinstance(fm.get("inputs"), list) else set()
        units = fm.get("units", []) if isinstance(fm.get("units"), list) else []
        adj.setdefault(mpath, [])

        for uitem in units:
            uref, binds = normalize_unit_entry(uitem)
            upath = resolve_unit_ref(uref, mpath, registry)
            if not upath or not upath.is_file():
                errors.append(f"{mpath.name}: Unresolved unit reference `{uref}`")
                continue
            adj[mpath].append(upath)
            u_txt, u_err = safe_read_text(upath)
            if u_txt is None:
                errors.append(f"{upath.name}: {u_err}")
                continue
            ufm, _ = parse_frontmatter(u_txt)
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
                expand_stack: List[Path] = [upath]
                expanded: Set[Path] = set()
                while expand_stack:
                    cur_m = expand_stack.pop()
                    if cur_m in expanded or not cur_m.is_file():
                        continue
                    expanded.add(cur_m)
                    cm_txt, _ = safe_read_text(cur_m)
                    if cm_txt is None:
                        continue
                    cm_fm, _ = parse_frontmatter(cm_txt)
                    if not cm_fm or cm_fm.get("kind") != "master":
                        continue
                    adj.setdefault(cur_m, [])
                    for su in (cm_fm.get("units", []) if isinstance(cm_fm.get("units"), list) else []):
                        sref, _ = normalize_unit_entry(su)
                        spath = resolve_unit_ref(sref, cur_m, registry)
                        if spath and spath.is_file():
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


def cmd_activate(
    ws_file_str: str,
    query: str,
    unit_filter: Optional[str],
    today_str: Optional[str] = None,
    all_trails: bool = False,
) -> int:
    ws_path, ws_err = resolve_workspace_arg(ws_file_str)
    if ws_path is None:
        print(f"[ERROR] {ws_err}")
        return 1
    if today_str:
        parsed_today = parse_iso_date_safe(today_str)
        if parsed_today is None:
            print(f"[ERROR] Invalid `--today` `{today_str}` (expected valid ISO date `YYYY-MM-DD`).")
            return 1
        today = parsed_today
    else:
        today = dt.date.today()

    ctx = load_workspace(ws_path)
    env: Dict[str, str] = ctx["env"]  # type: ignore[assignment]
    mounts: Dict[str, Path] = ctx["mounts"]  # type: ignore[assignment]
    registry: Dict[str, Path] = ctx["registry"]  # type: ignore[assignment]
    masters: List[Path] = ctx["masters"]  # type: ignore[assignment]
    runs_dir: Path = ctx["runs_dir"]  # type: ignore[assignment]
    tfiles: List[Path] = ctx["trails_files"]  # type: ignore[assignment]

    q = query.lower()
    best_score, best_master, best_fm, best_body = 0, None, None, ""
    for mp in masters:
        if not mp.is_file():
            continue
        m_txt, _ = safe_read_text(mp)
        if m_txt is None:
            continue
        fm, mbody = parse_frontmatter(m_txt)
        if not fm:
            continue
        score = 0
        for t in (fm.get("triggers", []) if isinstance(fm.get("triggers"), list) else []):
            t_low = str(t).lower()
            if t_low and (t_low in q or q in t_low):
                score += 3
        for tok in re.split(r"[\s_-]+", f"{fm.get('id', '')} {fm.get('title', '')}".lower()):
            if len(tok) >= 2 and tok in q:
                score += 1
        if score > best_score:
            best_score, best_master, best_fm, best_body = score, mp, fm, mbody

    if not best_master or not best_fm:
        print(f"[MISS] No Master SOP matched intent query: `{query}` (checked {len(masters)} Master SOP(s) via `{ws_path.name}`)")
        return 1

    mid = str(best_fm.get("id"))
    units = best_fm.get("units", []) if isinstance(best_fm.get("units"), list) else []
    selected: List[Tuple[str, Path, Dict[str, str]]] = []
    notes_pack: List[Tuple[str, List[str]]] = []
    combined_bodies = [best_body]

    for uitem in units:
        uref, binds = normalize_unit_entry(uitem)
        upath = resolve_unit_ref(uref, best_master, registry)
        if not upath or not upath.is_file():
            continue
        if unit_filter and not uref.startswith("sop://"):
            if unit_filter.lower() not in uref.lower():
                continue
        selected.append((uref, upath, binds))
        u_txt, _ = safe_read_text(upath)
        if u_txt is not None:
            _, ubody = parse_frontmatter(u_txt)
            combined_bodies.append(ubody)
            fn = extract_field_notes(ubody)
            if fn:
                notes_pack.append((uref, fn))

    # Also check inherited parent runs_dirs or local runs_dir without full-disk rglob("*")
    active_runs: List[Tuple[Path, Dict[str, object]]] = []
    candidate_runs_dirs = [runs_dir]
    master_runs = (best_master.parent.parent / "runs").resolve()
    if master_runs not in candidate_runs_dirs:
        candidate_runs_dirs.append(master_runs)
    for rdir in candidate_runs_dirs:
        if not rdir.is_dir():
            continue
        for rf in sorted(rdir.rglob("run.yaml")):
            if RUNS_ARCHIVE_DIRNAME in rf.relative_to(rdir).parts:
                continue
            r_txt, _ = safe_read_text(rf)
            if r_txt is None:
                continue
            rdata = parse_yaml_block(r_txt)
            st = str(rdata.get("status", ""))
            touches = rdata.get("also_touches", []) if isinstance(rdata.get("also_touches"), list) else []
            if st in ("running", "blocked", "awaiting_signoff") and (rdata.get("sop_id") == mid or mid in touches):
                active_runs.append((rf, rdata))

    act_paths = list(dict.fromkeys([ws_path, best_master] + [p for _, p, _ in selected] + [r for r, _ in active_runs]))
    act_bytes = sum(p.stat().st_size for p in act_paths if p.is_file())
    joined_text = "\n".join(combined_bodies)
    used_mounts = [(alias, mp) for alias, mp in mounts.items() if f"@{alias}" in joined_text]

    print(f'=== SOP.md ACTIVATION PACK (Query: "{query}") ===')
    print(f"Master   : `{mid}` — {best_fm.get('title')} (gate={best_fm.get('gate')})")
    print(f"Source   : {best_master}")
    if env:
        env_preview = " | ".join(f"{k}={v}" for k, v in env.items())
        print(f"Env      : {env_preview}")
    if used_mounts:
        print("Mounts   : " + " | ".join(f"@{a}={p}" for a, p in used_mounts))

    print(f"\n1. Activated Units ({len(selected)}):")
    for idx, (uref, upath, binds) in enumerate(selected, start=1):
        b_str = f"  bind={binds}" if binds else ""
        print(f"   {idx}. {uref} -> {upath}{b_str}")

    print(f"\n2. Unfinished Runs ({len(active_runs)}):")
    if not active_runs:
        print("   (None)")
    for rf, rdata in active_runs:
        print(f"   - `{rdata.get('run_id')}` [status={rdata.get('status')}, stage={rdata.get('stage')}] ({rf})")
        for b in (rdata.get("blockers", []) if isinstance(rdata.get("blockers"), list) else []):
            print(f"     * blocker: {b}")

    print("\n3. Field Notes:")
    if not notes_pack:
        print("   (None)")
    for uref, notes in notes_pack:
        for n in notes:
            print(f"   [{uref}] {n}")

    trails_summary = evaluate_trails(tfiles, today)
    if any(trails_summary.values()):
        limit = None if all_trails else ACTIVATE_DEFAULT_ACTIVE_TRAIL_LIMIT
        print(f"\n4. Routing State (today={today}):")
        print_trails_summary(trails_summary, indent="   ", active_limit=limit)

    print(f"\n5. Activated Context Size: {len(act_paths)} file(s) ({act_bytes:,} bytes)")
    hints = check_compaction_hints(tfiles, runs_dir)
    if hints:
        print("\n6. Compaction Hints:")
        for h in hints:
            print(f"   - {h}")
    return 0


def cmd_impact(ws_file_str: str, target_ref: str) -> int:
    ws_path, ws_err = resolve_workspace_arg(ws_file_str)
    if ws_path is None:
        print(f"[ERROR] {ws_err}")
        return 1
    ctx = load_workspace(ws_path)
    registry: Dict[str, Path] = ctx["registry"]  # type: ignore[assignment]
    masters: List[Path] = ctx["masters"]  # type: ignore[assignment]
    norm_ref = target_ref if target_ref.startswith("sop://") else f"sop://{target_ref}"
    target_path = registry.get(norm_ref)

    hits: List[Tuple[str, str]] = []
    for mp in masters:
        if not mp.is_file():
            continue
        m_txt, _ = safe_read_text(mp)
        if m_txt is None:
            continue
        fm, _ = parse_frontmatter(m_txt)
        if not fm:
            continue
        for uitem in (fm.get("units", []) if isinstance(fm.get("units"), list) else []):
            uref, _ = normalize_unit_entry(uitem)
            if uref == norm_ref or (target_path and resolve_unit_ref(uref, mp, registry) == target_path):
                hits.append((str(fm.get("id")), str(fm.get("title"))))
                break

    print(f"Impact Radius for `{norm_ref}`: {len(hits)} Master SOP(s)")
    for hid, title in hits:
        print(f"  - `{hid}` ({title})")
    return 0


def cmd_graph(ws_file_str: str) -> int:
    ws_path, ws_err = resolve_workspace_arg(ws_file_str)
    if ws_path is None:
        print(f"[ERROR] {ws_err}")
        return 1
    ctx = load_workspace(ws_path)
    registry: Dict[str, Path] = ctx["registry"]  # type: ignore[assignment]
    masters: List[Path] = ctx["masters"]  # type: ignore[assignment]

    usage: Dict[str, int] = {}
    edges: List[Tuple[str, str]] = []
    m_labels: Dict[str, str] = {}
    u_labels: Dict[str, str] = {}

    for mp in masters:
        if not mp.is_file():
            continue
        m_txt, _ = safe_read_text(mp)
        if m_txt is None:
            continue
        fm, _ = parse_frontmatter(m_txt)
        if not fm:
            continue
        mid = str(fm.get("id"))
        m_labels[mid] = str(fm.get("title"))
        for uitem in (fm.get("units", []) if isinstance(fm.get("units"), list) else []):
            uref, _ = normalize_unit_entry(uitem)
            uid = re.sub(r"[^a-zA-Z0-9_]", "_", uref)
            upath = resolve_unit_ref(uref, mp, registry)
            if upath and upath.is_file():
                u_txt, _ = safe_read_text(upath)
                ufm, _ = parse_frontmatter(u_txt or "")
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
        safe_title = title.replace('"', "'")
        print(f'    {sm}["Master: {mid}<br/>{safe_title}"]')
    for uid, label in u_labels.items():
        safe_lbl = label.replace('"', "'")
        print(f'    {uid}(["{safe_lbl}<br/>mounted by {usage.get(uid, 1)} master(s)"])')
    for mid, uid in edges:
        sm = re.sub(r"[^a-zA-Z0-9_]", "_", mid)
        print(f"    {sm} --> {uid}")
    print("```")
    return 0


def insert_field_note(text: str, entry: str) -> str:
    """Insert a bullet inside `## Field Notes` (or create `## Field Notes` if absent) so extract_field_notes always reads it."""
    lines = text.splitlines()
    sec_start: Optional[int] = None
    sec_end = len(lines)
    for idx, ln in enumerate(lines):
        if sec_start is None:
            if re.match(r"^##\s+Field Notes", ln, re.IGNORECASE):
                sec_start = idx
        elif ln.startswith("## "):
            sec_end = idx
            break

    if sec_start is None:
        base = text.rstrip("\n")
        return f"{base}\n\n## Field Notes\n\n{entry}\n"

    insert_at = sec_end
    while insert_at > sec_start + 1 and not lines[insert_at - 1].strip():
        insert_at -= 1
    updated = lines[:insert_at] + [entry] + lines[insert_at:]
    return "\n".join(updated) + "\n"


def cmd_backprop(ws_file_str: str, unit_ref: str, title: str, note: str) -> int:
    ws_path, ws_err = resolve_workspace_arg(ws_file_str)
    if ws_path is None:
        print(f"[ERROR] {ws_err}")
        return 1
    ctx = load_workspace(ws_path)
    registry: Dict[str, Path] = ctx["registry"]  # type: ignore[assignment]
    norm_ref = unit_ref if unit_ref.startswith("sop://") else f"sop://{unit_ref}"
    upath = registry.get(norm_ref)
    if not upath or not upath.is_file():
        print(f"[ERROR] Registered unit not found: `{norm_ref}`")
        return 1

    clean_title = " ".join(title.splitlines()).strip()
    clean_note = " ".join(note.splitlines()).strip()
    if not clean_title or not clean_note:
        print("[ERROR] Both `--title` and `--note` must be non-empty.")
        return 1

    ym = dt.date.today().strftime("%Y-%m")
    entry = f"- [verified: {ym}] **{clean_title}**: {clean_note}"
    text, read_err = safe_read_text(upath)
    if text is None:
        print(f"[ERROR] {read_err}")
        return 1
    if clean_title in text and clean_note in text:
        print(f"[SKIP] Field Note already exists in `{norm_ref}`.")
        return 0
    new_text = insert_field_note(text, entry)
    upath.write_text(new_text, encoding="utf-8")
    print(f"Recorded Field Note in `{norm_ref}` ({upath.name}):\n  + {entry}\n")
    return cmd_impact(str(ws_path), norm_ref)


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
    if not master_path.is_file():
        print(f"[ERROR] File not found: {master_path}")
        return 1

    m_txt, read_err = safe_read_text(master_path)
    if m_txt is None:
        print(f"[ERROR] {read_err}")
        return 1
    fm, _ = parse_frontmatter(m_txt)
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
        if upath and upath.is_file():
            u_txt, _ = safe_read_text(upath)
            ufm, _ = parse_frontmatter(u_txt or "")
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


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="sop_cli.py",
        description=f"Domain-agnostic workflow contract validator, routing log evaluator & hygiene scanner for SOP.md (v{CLI_VERSION}).",
    )
    parser.add_argument("--version", action="version", version=f"sop-md {CLI_VERSION}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate", help="Validate SOP.md / *.sop.md contracts and unit links.")
    p_val.add_argument("path", nargs="?", default=".")

    p_vg = sub.add_parser("validate-graph", help="Validate a sop-workspace.yaml workflow graph (accepts file or directory).")
    p_vg.add_argument("workspace", nargs="?", default=".")

    p_act = sub.add_parser("activate", help="Intent-driven SOP activation, run.yaml resume & routing log summary.")
    p_act.add_argument("workspace", nargs="?", default=".")
    p_act.add_argument("--query", required=True)
    p_act.add_argument("--unit", default=None, help="Optional filter to narrow non-shared local unit nodes.")
    p_act.add_argument("--today", default=None, help="Optional YYYY-MM-DD reference date for trail decay.")
    p_act.add_argument("--all-trails", action="store_true", help="Print all active trail targets without top-10 cap.")

    p_tr = sub.add_parser("trail", help="Atomically append a canonical 1-line outcome (+/-/x/~/!) to trails.log.")
    p_tr.add_argument("trail_args", nargs="+", metavar="[workspace] <+|-|x|~|!> <target> <note>")
    p_tr.add_argument("--date", default=None, help="Optional YYYY-MM-DD date (default: today).")
    p_tr.add_argument("--until", default=None, help="Optional YYYY-MM-DD cooldown expiry for `~` entries.")
    p_tr.add_argument("--req", action="append", default=[], help="Optional precondition gate token (e.g. `stars>=25`, repeatable).")
    p_tr.add_argument("--local", action="store_true", help="Write to child directory trails.log instead of inherited hub trails.log.")

    p_sm = sub.add_parser("smell", help="Evaluate read-time half-life decayed routing logs across workspace + extends.")
    p_sm.add_argument("workspace", nargs="?", default=".")
    p_sm.add_argument("--today", default=None, help="Optional YYYY-MM-DD date (default: today).")
    p_sm.add_argument("--target", default=None, help="Optional case-insensitive target substring filter.")
    p_sm.add_argument("--limit", type=int, default=None, help="Optional cap on `[ACTIVE]` targets displayed.")

    p_imp = sub.add_parser("impact", help="Show all Master SOPs mounting a shared unit.")
    p_imp.add_argument("workspace")
    p_imp.add_argument("unit_ref")

    p_g = sub.add_parser("graph", help="Render the workspace Master -> Unit graph as a Mermaid flowchart.")
    p_g.add_argument("workspace", nargs="?", default=".")

    p_bp = sub.add_parser("backprop", help="Insert a verified Field Note bullet into a registered unit's `## Field Notes` section.")
    p_bp.add_argument("workspace")
    p_bp.add_argument("unit_ref")
    p_bp.add_argument("--title", required=True)
    p_bp.add_argument("--note", required=True)

    p_san = sub.add_parser("sanitize", help="Lightweight pre-commit scan for local paths, common token prefixes, or private emails.")
    p_san.add_argument("path", nargs="?", default=".")
    p_san.add_argument("--allow-domain", action="append", default=[])

    p_init = sub.add_parser("init-run", help="Initialize a new run.yaml instance from a Master SOP.")
    p_init.add_argument("master_sop")
    p_init.add_argument("--name", required=True)

    args = parser.parse_args(argv)
    if args.command == "validate":
        return cmd_validate(args.path)
    if args.command == "validate-graph":
        return cmd_validate_graph(args.workspace)
    if args.command == "activate":
        return cmd_activate(args.workspace, args.query, args.unit, args.today, args.all_trails)
    if args.command == "trail":
        targs = args.trail_args
        if len(targs) == 3 and targs[0] in VALID_TRAIL_SYMBOLS:
            ws_arg, sym, tgt, note = ".", targs[0], targs[1], targs[2]
        elif len(targs) == 4:
            ws_arg, sym, tgt, note = targs[0], targs[1], targs[2], targs[3]
        else:
            print("[ERROR] Usage: sop_cli.py trail [workspace_or_dir] <+|-|x|~|!> <target> \"<note>\"")
            return 1
        return cmd_trail(ws_arg, sym, tgt, note, args.date, args.until, args.req, args.local)
    if args.command == "smell":
        return cmd_smell(args.workspace, args.today, args.target, args.limit)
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
