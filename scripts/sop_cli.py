#!/usr/bin/env python3
"""
sop_cli.py — Domain-agnostic workflow contract validator, routing log evaluator, hygiene scanner & stdio MCP bridge for SOP.md (v0.3.7).

Requires ONLY Python 3.8+ standard library (zero external dependencies).

Commands (workspace/path defaults to `.` with automatic upward `sop-workspace.yaml` discovery):
  python3 scripts/sop_cli.py validate [path] [--json]
  python3 scripts/sop_cli.py validate-graph [workspace_or_dir] [--json]
  python3 scripts/sop_cli.py activate [workspace_or_dir] --query "<intent>" [--unit <filter>] [--today YYYY-MM-DD] [--all-trails] [--json]
  python3 scripts/sop_cli.py trail [workspace_or_dir] <+|-|x|~|!> <target> "<note>" [--date YYYY-MM-DD] [--until YYYY-MM-DD] [--req "<cond>"] [--local] [--json]
  python3 scripts/sop_cli.py smell [workspace_or_dir] [--today YYYY-MM-DD] [--target <substr>] [--limit <N>] [--json]
  python3 scripts/sop_cli.py impact <workspace_or_dir> <unit_ref> [--json]
  python3 scripts/sop_cli.py graph [workspace_or_dir]
  python3 scripts/sop_cli.py backprop <workspace_or_dir> <unit_ref> --title "<t>" --note "<n>" [--json]
  python3 scripts/sop_cli.py sanitize [path] [--allow-domain <domain>] [--json]
  python3 scripts/sop_cli.py init-run <SOP.md> --name <slug>
  python3 scripts/sop_cli.py mcp

Licensed under the MIT License.
"""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import io
import json
import math
import os
import re
import sys
import tempfile
import threading
import urllib.parse
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

try:
    import fcntl
except ImportError:  # Windows stdlib fallback
    fcntl = None  # type: ignore[assignment]


CLI_VERSION = "0.3.7"
MAX_SOP_TEXT_BYTES = 10 * 1024 * 1024
SKIP_WALK_DIRS = {
    ".git",
    "__pycache__",
    "node_modules",
    ".venv",
    "venv",
    ".tox",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
}
_FILE_WRITE_MUTEX = threading.Lock()
_MCP_STDOUT_MUTEX = threading.Lock()
_MCP_COMPACT_MODE = False
_MCP_SESSION_ROOTS: List[Path] = []
_MCP_CLIENT_SUPPORTS_ROOTS = False
_MCP_ROOTS_REQ_SEQ = 0
_MCP_PENDING_ROOTS_REQ_IDS: Set[str] = set()
_INTENT_STOPWORDS = {
    "the", "and", "for", "with", "from", "into", "this", "that", "check",
    "run", "how", "please", "help", "before", "after", "our", "all", "are",
}
RFC2119_PATTERN = re.compile(r"\b(MUST|MUST NOT|REQUIRED|SHALL|SHALL NOT|SHOULD|SHOULD NOT|MAY|NEVER)\b")
ID_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
VALID_GATES = {"auto", "checkpoint", "human_signoff"}
VALID_VERSIONS = {"0.3"}
VALID_TRAIL_SYMBOLS = {"+", "-", "x", "~", "!"}
ACTIVE_RUN_STATUSES = {"running", "blocked", "awaiting_signoff", "staged_for_signoff"}
VALID_RUN_STATUSES = ACTIVE_RUN_STATUSES | {"completed", "abandoned"}
VALID_RUN_UNIT_STATUSES = {"pending", "running", "completed", "blocked", "awaiting_signoff", "staged_for_signoff", "skipped"}
TRAIL_DATE_PREFIX = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:T.*)?$")
TRAIL_REQ_PATTERN = re.compile(r"\breq:([^\s;,|]+)")
TRAILS_SOFT_CAP_LINES = 150
RUNS_ARCHIVE_DIRNAME = "archive"
RUNS_STALE_HINT_THRESHOLD = 10

TRAILS_HEADER = (
    "# SOP.md v0.3 Append-Only Time-Decaying Routing Log\n"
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
    ("Google API Key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("Slack Token", re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}\b")),
    ("Stripe Live Key", re.compile(r"\b[sr]k_live_[0-9A-Za-z]{20,}\b")),
    ("JWT Token", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
    ("Private Key Block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("Internal Profile Hash", re.compile(r"\bProfile-[0-9a-fA-F]{6,}\b")),
]

EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
SAFE_EMAIL_DOMAINS = {"example.com", "example.org"}
ACTIVATE_DEFAULT_ACTIVE_TRAIL_LIMIT = 10


def _emit_json(payload: Dict[str, Any]) -> None:
    if _MCP_COMPACT_MODE:
        print(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
    else:
        print(json.dumps(payload, ensure_ascii=False, indent=2))


def safe_read_text(path: Path, max_bytes: int = MAX_SOP_TEXT_BYTES) -> Tuple[Optional[str], Optional[str]]:
    """Read UTF-8 (including UTF-8 BOM) text safely with size cap and zero unhandled exceptions."""
    try:
        st = path.stat()
        if st.st_size > max_bytes:
            return None, f"File `{path}` exceeds {max_bytes} byte safety cap ({st.st_size} bytes)"
        return path.read_text(encoding="utf-8-sig"), None
    except UnicodeDecodeError as exc:
        return None, f"Invalid UTF-8 encoding in `{path}` ({exc.reason})"
    except OSError as exc:
        return None, f"Cannot read `{path}` ({exc.strerror or exc})"


def _atomic_modify_file(target: Path, transform_fn: Callable[[str], Tuple[Optional[str], Any]]) -> Tuple[Optional[str], Any]:
    """Thread- and process-safe locked read-modify-replace write preserving UTF-8 integrity."""
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        lock_path = target.parent / f".{target.name}.sop.lock"
        with _FILE_WRITE_MUTEX:
            lock_fd = os.open(str(lock_path), os.O_RDWR | os.O_CREAT, 0o644)
            try:
                if fcntl is not None:
                    fcntl.flock(lock_fd, fcntl.LOCK_EX)
                cur_txt, read_err = safe_read_text(target)
                if cur_txt is None:
                    return read_err or f"Cannot read `{target}`", None
                new_txt, meta = transform_fn(cur_txt)
                if new_txt is not None:
                    try:
                        orig_mode = target.stat().st_mode & 0o777
                    except OSError:
                        orig_mode = 0o644
                    tmp_fd, tmp_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=str(target.parent))
                    try:
                        with os.fdopen(tmp_fd, "w", encoding="utf-8") as fh:
                            fh.write(new_txt)
                            fh.flush()
                            os.fsync(fh.fileno())
                        try:
                            os.chmod(tmp_name, orig_mode)
                        except OSError:
                            pass
                        os.replace(tmp_name, str(target))
                    except Exception:
                        try:
                            os.unlink(tmp_name)
                        except OSError:
                            pass
                        raise
                return None, meta
            finally:
                if fcntl is not None:
                    try:
                        fcntl.flock(lock_fd, fcntl.LOCK_UN)
                    except OSError:
                        pass
                os.close(lock_fd)
    except OSError as exc:
        return f"Cannot write `{target}` ({exc.strerror or exc})", None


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


def split_yaml_key_value(line: str) -> Optional[Tuple[str, str]]:
    """Split on the first unquoted `:` followed by whitespace or end-of-line (preserves `sop://` and quoted `:` keys)."""
    in_quote: Optional[str] = None
    escaped = False
    n = len(line)
    for idx, ch in enumerate(line):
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
        if ch == ":" and in_quote is None and (idx + 1 == n or line[idx + 1].isspace()):
            return line[:idx], line[idx + 1 :]
    return None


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
    """Pure-stdlib YAML subset parser supporting flat maps/lists, flow collections, `units` lists with `use:`/`bind:`, and nested `run.yaml` unit maps."""
    data: Dict[str, object] = {}
    section: Optional[str] = None
    in_bind = False
    current_unit: Optional[Dict[str, object]] = None
    current_run_unit: Optional[str] = None
    multiline_key: Optional[str] = None
    multiline_style: str = ">"
    multiline_indent: Optional[int] = None
    multiline_buf: List[str] = []

    def flush_multiline() -> None:
        nonlocal multiline_key, multiline_buf, multiline_indent
        if multiline_key is not None:
            if multiline_style.startswith("|"):
                data[multiline_key] = "\n".join(multiline_buf).strip("\n")
            else:
                data[multiline_key] = " ".join(s.strip() for s in multiline_buf if s.strip())
            multiline_key = None
            multiline_indent = None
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
                if multiline_indent is None:
                    multiline_indent = indent
                strip_n = min(multiline_indent, indent)
                multiline_buf.append(expanded[strip_n:] if multiline_style.startswith("|") else stripped)
                continue
            flush_multiline()

        if not stripped or stripped.startswith("#"):
            continue

        top_kv = split_yaml_key_value(stripped) if (indent == 0 and not stripped.startswith("- ")) else None
        if top_kv is not None:
            section = None
            in_bind = False
            current_unit = None
            current_run_unit = None
            key_raw, rest_raw = top_kv
            key = unquote_yaml_scalar(key_raw)
            rest = strip_yaml_inline_comment(rest_raw).strip()
            if rest in (">", ">-", "|", "|-"):
                multiline_key = key
                multiline_style = rest
                multiline_indent = None
                multiline_buf = []
            elif rest == "":
                section = key
                data[key] = (
                    []
                    if key in ("masters", "units", "blockers", "triggers", "inputs", "outputs", "extends", "targets", "also_touches")
                    else {}
                )
            elif rest.startswith("[") and rest.endswith("]"):
                inner = rest[1:-1].strip()
                data[key] = [unquote_yaml_scalar(x) for x in split_flow_items(inner)] if inner else []
            elif rest == "{}":
                data[key] = {}
            else:
                data[key] = unquote_yaml_scalar(rest_raw)
            continue

        if section == "units":
            if indent >= 2 and (stripped == "-" or stripped.startswith("- ")):
                current_run_unit = None
                units_val = data.get("units")
                if not isinstance(units_val, list):
                    units_val = []
                    data["units"] = units_val
                in_bind = False
                item_body = stripped[1:].strip()
                if not item_body:
                    continue
                use_kv = split_yaml_key_value(item_body)
                if use_kv is not None and unquote_yaml_scalar(use_kv[0]) == "use":
                    ref = unquote_yaml_scalar(use_kv[1])
                    current_unit = {"use": ref, "bind": {}}
                    units_val.append(current_unit)
                else:
                    ref = unquote_yaml_scalar(item_body)
                    current_unit = {"use": ref, "bind": {}}
                    units_val.append(current_unit)
                continue
            if indent >= 4 and stripped.startswith("bind:") and current_unit is not None:
                rest = strip_yaml_inline_comment(stripped.split(":", 1)[1]).strip()
                if rest.startswith("{") and rest.endswith("}"):
                    for pair in split_flow_items(rest[1:-1]):
                        pkv = split_yaml_key_value(pair)
                        if pkv is not None:
                            bk, bv = pkv
                            current_unit["bind"][unquote_yaml_scalar(bk)] = unquote_yaml_scalar(bv)  # type: ignore[index]
                    in_bind = False
                else:
                    in_bind = True
                continue
            if indent >= 6 and in_bind and current_unit is not None:
                bkv = split_yaml_key_value(stripped)
                if bkv is not None:
                    bk, bv = bkv
                    current_unit["bind"][unquote_yaml_scalar(bk)] = unquote_yaml_scalar(bv)  # type: ignore[index]
                    continue
            # Support nested mapping `units: { <unit_id>: { status: ..., gate: ..., notes: ... } }` used by `run.yaml`
            if current_unit is None:
                rkv = split_yaml_key_value(stripped)
                if rkv is not None:
                    k_raw, v_raw = rkv
                    k_clean = unquote_yaml_scalar(k_raw)
                    v_clean = strip_yaml_inline_comment(v_raw).strip()
                    if indent == 2 and v_clean == "" and k_clean:
                        units_map = data.get("units")
                        if not isinstance(units_map, dict):
                            units_map = {}
                            data["units"] = units_map
                        units_map[k_clean] = {}
                        current_run_unit = k_clean
                        continue
                    if indent >= 4 and current_run_unit is not None and isinstance(data.get("units"), dict) and k_clean:
                        unit_entry = data["units"].get(current_run_unit)  # type: ignore[union-attr]
                        if isinstance(unit_entry, dict):
                            unit_entry[k_clean] = unquote_yaml_scalar(v_raw)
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
            else:
                mkv = split_yaml_key_value(stripped)
                if mkv is not None:
                    mp = data.get(section)
                    if not isinstance(mp, dict):
                        mp = {}
                        data[section] = mp
                    mk, mv = mkv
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


def _find_nearest_standalone_sop(start_path: Path) -> Optional[Path]:
    """Level-0 fallback: discover a standalone `SOP.md` upward when no `sop-workspace.yaml` exists."""
    cur = start_path.resolve() if start_path.exists() else start_path
    if cur.is_file():
        cur = cur.parent
    while True:
        cand = cur / "SOP.md"
        if cand.is_file():
            return cand
        if cur.parent == cur:
            break
        cur = cur.parent
    return None


def _find_sop_in_candidate(cand: Path) -> Optional[Path]:
    if not cand.exists():
        return None
    if cand.is_file():
        return cand
    found_ws = find_nearest_workspace(cand)
    if found_ws:
        return found_ws
    return _find_nearest_standalone_sop(cand)


def resolve_workspace_with_source(ws_arg: Optional[str]) -> Tuple[Optional[Path], Optional[str], Optional[str]]:
    """Resolve `sop-workspace.yaml` or Level-0 `SOP.md` and return `(path, source, error)`.

    Precedence when `ws_arg` is omitted or `.`:
      1. `cwd`: upward discovery from the current working directory.
      2. `mcp_roots`: client-declared MCP roots (`roots/list` or `initialize`).
      3. `env:SOP_WORKSPACE`: global hub fallback when no local workspace exists.
    """
    is_default = ws_arg is None or str(ws_arg).strip() in ("", ".")
    if not is_default:
        p = Path(str(ws_arg).strip()).expanduser().resolve()
        if not p.exists():
            return None, None, f"Workspace path not found: {p}"
        found = _find_sop_in_candidate(p)
        if found is not None:
            return found, "explicit", None
        return (
            None,
            None,
            f"No `sop-workspace.yaml` (or standalone `SOP.md`) found in `{p}` or any parent directory. "
            "Pass the active project's absolute directory path in `workspace` (or set `SOP_WORKSPACE`).",
        )

    cwd_p = Path.cwd().resolve()
    found_cwd = _find_sop_in_candidate(cwd_p)
    if found_cwd is not None:
        return found_cwd, "cwd", None

    for root_p in list(_MCP_SESSION_ROOTS):
        found_root = _find_sop_in_candidate(root_p)
        if found_root is not None:
            return found_root, "mcp_roots", None

    env_ws = os.environ.get("SOP_WORKSPACE", "").strip()
    if env_ws:
        env_p = Path(env_ws).expanduser().resolve()
        found_env = _find_sop_in_candidate(env_p)
        if found_env is not None:
            return found_env, "env:SOP_WORKSPACE", None

    return (
        None,
        None,
        f"No `sop-workspace.yaml` (or standalone `SOP.md`) found in `{cwd_p}` or any parent directory. "
        "Pass the active project's absolute directory path in `workspace` (or set `SOP_WORKSPACE`).",
    )


def resolve_workspace_arg(ws_arg: Optional[str]) -> Tuple[Optional[Path], Optional[str]]:
    """Resolve `sop-workspace.yaml` or Level-0 `SOP.md` via explicit path, CWD, MCP roots, or `SOP_WORKSPACE`."""
    ws_path, _, ws_err = resolve_workspace_with_source(ws_arg)
    return ws_path, ws_err


def load_workspace(ws_file: Path, _seen: Optional[Set[Path]] = None, _stack: Optional[Set[Path]] = None) -> Dict[str, object]:
    ws_resolved = ws_file.expanduser().resolve()
    # Level-0 Standalone `SOP.md` (or direct `*.sop.md`) zero-ceremony synthesis
    if ws_resolved.is_file() and (ws_resolved.name == "SOP.md" or ws_resolved.name.endswith(".sop.md")):
        l0_dir = ws_resolved.parent
        l0_trails = (l0_dir / "trails.log").resolve()
        return {
            "ws_dir": l0_dir,
            "env": {},
            "mounts": {},
            "registry": {},
            "masters": [ws_resolved],
            "runs_dir": (l0_dir / "runs").resolve(),
            "trails_file": l0_trails,
            "write_trails_file": l0_trails,
            "trails_files": [l0_trails],
            "extends_cycles": [],
            "load_errors": [],
        }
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
    """Compute read-time half-life decayed routing state across workspace + inherited trails.log.

    Events across all files are sorted chronologically by `(date, sequence_index)` before replay so
    out-of-order entries or cross-file parent/child histories evaluate deterministically.
    """
    state: Dict[str, Dict[str, object]] = {}
    filt = target_filter.lower() if target_filter else None
    raw_events: List[Tuple[dt.date, int, str, str, str, str]] = []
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
            raw_events.append((ev_date, seq, sym, target, d_str, note))

    # Deterministic chronological replay across all merged trails.log files
    raw_events.sort(key=lambda item: (item[0], item[1]))

    for ev_date, ev_seq, sym, target, d_str, note in raw_events:
        order_key = (ev_date, ev_seq)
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


def serialize_trails_summary(
    summary: Dict[str, List[Tuple[str, float, str, str]]],
    active_limit: Optional[int] = None,
) -> Dict[str, Any]:
    def pack(items: List[Tuple[str, float, str, str]]) -> List[Dict[str, Any]]:
        return [{"target": t, "score": sc, "status": tag, "latest": note} for t, sc, tag, note in items]

    act_items = summary["active"]
    shown_act = act_items[:active_limit] if (active_limit and active_limit > 0) else act_items
    return {
        "inhibited": pack(summary["inhibited"]),
        "cooling": pack(summary["cooling"]),
        "check_req": pack(summary.get("check_req", [])),
        "active": pack(shown_act),
        "active_total": len(act_items),
        "faded": pack(summary["regrown"]),
    }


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


def _safe_append_trail_line(tf: Path, line: str) -> None:
    """Concurrency-safe append: initialize header atomically via O_EXCL and serialize newline check + append with flock on Unix."""
    tf.parent.mkdir(parents=True, exist_ok=True)
    try:
        init_fd = os.open(str(tf), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    except FileExistsError:
        pass
    else:
        try:
            os.write(init_fd, TRAILS_HEADER.encode("utf-8"))
        finally:
            os.close(init_fd)

    fd = os.open(str(tf), os.O_RDWR | os.O_CREAT, 0o644)
    try:
        if fcntl is not None:
            fcntl.flock(fd, fcntl.LOCK_EX)
        size = os.lseek(fd, 0, os.SEEK_END)
        payload = line
        if size > 0:
            os.lseek(fd, size - 1, os.SEEK_SET)
            last_byte = os.read(fd, 1)
            os.lseek(fd, 0, os.SEEK_END)
            if last_byte and last_byte != b"\n":
                payload = "\n" + line
        os.write(fd, payload.encode("utf-8"))
    finally:
        if fcntl is not None:
            try:
                fcntl.flock(fd, fcntl.LOCK_UN)
            except OSError:
                pass
        os.close(fd)


def cmd_trail(
    ws_file_str: str,
    symbol: str,
    target: str,
    note: str,
    date_str: Optional[str],
    until_str: Optional[str] = None,
    reqs: Optional[List[str]] = None,
    force_local: bool = False,
    as_json: bool = False,
) -> int:
    def fail(msg: str) -> int:
        if as_json:
            _emit_json({"ok": False, "error": msg})
        else:
            print(f"[ERROR] {msg}")
        return 1

    if symbol not in VALID_TRAIL_SYMBOLS:
        return fail(f"Invalid trail symbol `{symbol}`. Use one of: + (positive), - (friction), x (hard inhibit), ~ (cooldown), ! (transient blip).")
    clean_target = target.strip()
    if clean_target.startswith("target:"):
        clean_target = clean_target[7:].strip()
    if not clean_target or "|" in clean_target or any(ch.isspace() for ch in clean_target):
        return fail(f"Invalid trail target `{target}`. Use a single slug without spaces or `|` (e.g. `ci-runner-eu`).")
    ws_path, ws_err = resolve_workspace_arg(ws_file_str)
    if ws_path is None:
        return fail(ws_err or "Workspace not found.")
    ctx = load_workspace(ws_path)
    tf: Path = ctx["trails_file"] if force_local else ctx["write_trails_file"]  # type: ignore[assignment]
    day = date_str or dt.date.today().isoformat()
    if parse_iso_date_safe(day) is None:
        return fail(f"Invalid `--date` `{day}` (expected valid ISO date `YYYY-MM-DD`).")
    clean_note = " ".join(note.splitlines()).replace("|", "/").strip()
    tags: List[str] = []
    if until_str:
        if parse_iso_date_safe(until_str) is None:
            return fail(f"Invalid `--until` `{until_str}` (expected valid ISO date `YYYY-MM-DD`).")
        if f"until:{until_str}" not in clean_note:
            tags.append(f"until:{until_str}")
    for r in reqs or []:
        r_clean = r.strip()
        if not r_clean or any(ch.isspace() for ch in r_clean) or "|" in r_clean:
            return fail(f"Invalid --req precondition `{r}`. Avoid spaces and `|` (e.g. `quota_reset`).")
        token = r_clean if r_clean.startswith("req:") else f"req:{r_clean}"
        if token not in clean_note:
            tags.append(token)
    if tags:
        clean_note = f"{clean_note} {' '.join(tags)}".strip()
    line = f"{day} | {symbol} | {clean_target} | {clean_note}\n"
    try:
        with _FILE_WRITE_MUTEX:
            _safe_append_trail_line(tf, line)
    except OSError as exc:
        return fail(f"Cannot write trail log `{tf}` ({exc.strerror or exc})")
    hints = check_compaction_hints([tf])
    if as_json:
        _emit_json({
            "ok": True,
            "trails_file": str(tf),
            "entry": {"date": day, "symbol": symbol, "target": clean_target, "note": clean_note},
            "line": line.strip(),
            "compaction_hints": hints,
        })
        return 0
    print(f"Recorded trail outcome in `{tf}`:\n  {line.strip()}")
    for hint in hints:
        print(f"[Compaction Hint] {hint}")
    return 0


def cmd_smell(
    ws_file_str: str,
    today_str: Optional[str],
    target_filter: Optional[str] = None,
    active_limit: Optional[int] = None,
    as_json: bool = False,
) -> int:
    def fail(msg: str) -> int:
        if as_json:
            _emit_json({"ok": False, "error": msg})
        else:
            print(f"[ERROR] {msg}")
        return 1

    ws_path, ws_source, ws_err = resolve_workspace_with_source(ws_file_str)
    if ws_path is None:
        return fail(ws_err or "Workspace not found.")
    if today_str:
        parsed_today = parse_iso_date_safe(today_str)
        if parsed_today is None:
            return fail(f"Invalid `--today` `{today_str}` (expected valid ISO date `YYYY-MM-DD`).")
        today = parsed_today
    else:
        today = dt.date.today()

    ctx = load_workspace(ws_path)
    tfiles: List[Path] = ctx["trails_files"]  # type: ignore[assignment]
    runs_dir: Path = ctx["runs_dir"]  # type: ignore[assignment]
    summary = evaluate_trails(tfiles, today, target_filter=target_filter)
    existing = [str(p) for p in tfiles if p.is_file()]
    lint_issues: List[str] = []
    for tf in tfiles:
        lint_issues.extend(lint_trails_file(tf))
    hints = check_compaction_hints(tfiles, runs_dir)

    if as_json:
        _emit_json({
            "ok": True,
            "today": today.isoformat(),
            "workspace": str(ws_path),
            "workspace_source": ws_source,
            "sources": existing,
            "filter": target_filter,
            "warnings": list(ctx.get("load_errors", [])),  # type: ignore[arg-type]
            "routing": serialize_trails_summary(summary, active_limit=active_limit),
            "lint_issues": lint_issues,
            "compaction_hints": hints,
        })
        return 0

    filt_str = f", filter='{target_filter}'" if target_filter else ""
    print(f"=== SOP.md ROUTING LOG REPORT (today={today}, sources={len(existing)}{filt_str}) ===")
    for lerr in ctx.get("load_errors", []):  # type: ignore[union-attr]
        print(f"   [WARN] {lerr}")
    if not any(summary.values()):
        msg = f"No routing entries matching `{target_filter}`." if target_filter else "No routing entries recorded yet."
        print(f"   ({msg})")
    else:
        print_trails_summary(summary, indent="   ", active_limit=active_limit)
    if lint_issues:
        print(f"\n[Trail Format Lint — {len(lint_issues)} issue(s)]")
        for li in lint_issues[:10]:
            print(f"   - {li}")
        if len(lint_issues) > 10:
            print(f"   - ... ({len(lint_issues) - 10} more)")
    if hints:
        print("\n[Compaction Hints]")
        for h in hints:
            print(f"   - {h}")
    return 0


def resolve_unit_ref(ref: str, parent_sop: Path, registry: Dict[str, Path]) -> Optional[Path]:
    if ref.startswith("sop://"):
        return registry.get(ref)
    return (parent_sop.parent / ref).resolve()


def _iter_safe_files(target: Path) -> List[Path]:
    """Cycle-safe directory walker that skips heavy vendored/build folders and circular directory symlinks."""
    if target.is_file():
        return [target]
    results: List[Path] = []
    visited_dirs: Set[Tuple[int, int]] = set()
    for root_s, dirs, files in os.walk(str(target), followlinks=True):
        root_p = Path(root_s)
        try:
            st = root_p.stat()
            dir_key = (st.st_dev, st.st_ino)
        except OSError:
            dirs[:] = []
            continue
        if dir_key in visited_dirs:
            dirs[:] = []
            continue
        visited_dirs.add(dir_key)
        dirs[:] = sorted(d for d in dirs if d not in SKIP_WALK_DIRS)
        for fname in sorted(files):
            fp = root_p / fname
            if fp.is_file():
                results.append(fp)
    return results


def collect_sop_files(target: Path) -> List[Path]:
    if target.is_file():
        return [target]
    candidates: List[Path] = []
    for fp in _iter_safe_files(target):
        if "templates" in fp.parts or ".git" in fp.parts:
            continue
        if fp.name == "SOP.md" or fp.name.endswith(".sop.md"):
            candidates.append(fp)
    return candidates


def cmd_validate(target_str: str, as_json: bool = False) -> int:
    target = Path(target_str).resolve()
    if not target.exists():
        if as_json:
            _emit_json({"ok": False, "error": f"Path not found: {target}", "errors": [f"Path not found: {target}"], "warnings": []})
        else:
            print(f"[ERROR] Path not found: {target}")
        return 1

    sop_files = collect_sop_files(target)
    if not sop_files:
        if as_json:
            _emit_json({"ok": True, "target": str(target), "files_validated": 0, "errors": [], "warnings": [f"No SOP.md or *.sop.md files found under {target}"]})
        else:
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

    if as_json:
        _emit_json({
            "ok": not errors,
            "target": str(target),
            "files_validated": len(sop_files),
            "errors": errors,
            "warnings": warnings,
        })
        return 1 if errors else 0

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


def _validate_run_file(rf: Path) -> List[str]:
    """Validate an active run.yaml file against core schema/sop-run.schema.json invariants."""
    errs: List[str] = []
    raw_txt, read_err = safe_read_text(rf)
    if raw_txt is None:
        return [f"[RUN] {rf.name}: {read_err}"]
    rdata = parse_yaml_block(raw_txt)
    for req in ("sop_id", "run_id", "stage", "status"):
        if not str(rdata.get(req, "")).strip():
            errs.append(f"[RUN] {rf}: Missing required field `{req}`.")
    st = str(rdata.get("status", "")).strip()
    if st and st not in VALID_RUN_STATUSES:
        errs.append(f"[RUN] {rf}: Invalid `status: {st}` (expected one of {sorted(VALID_RUN_STATUSES)}).")
    units_val = rdata.get("units")
    if isinstance(units_val, dict):
        for uid, umeta in units_val.items():
            if not isinstance(umeta, dict):
                continue
            ust = str(umeta.get("status", "")).strip()
            if ust and ust not in VALID_RUN_UNIT_STATUSES:
                errs.append(f"[RUN] {rf}: Unit `{uid}` has invalid status `{ust}`.")
            ugate = str(umeta.get("gate", "")).strip()
            if ugate and ugate not in VALID_GATES:
                errs.append(f"[RUN] {rf}: Unit `{uid}` has invalid gate `{ugate}`.")
    return errs


def cmd_validate_graph(ws_file_str: str, as_json: bool = False) -> int:
    ws_path, ws_source, ws_err = resolve_workspace_with_source(ws_file_str)
    if ws_path is None:
        if as_json:
            _emit_json({"ok": False, "error": ws_err, "errors": [ws_err], "warnings": []})
        else:
            print(f"[ERROR] {ws_err}")
        return 1

    ctx = load_workspace(ws_path)
    env: Dict[str, str] = ctx["env"]  # type: ignore[assignment]
    mounts: Dict[str, Path] = ctx["mounts"]  # type: ignore[assignment]
    registry: Dict[str, Path] = ctx["registry"]  # type: ignore[assignment]
    masters: List[Path] = ctx["masters"]  # type: ignore[assignment]
    runs_dir: Path = ctx["runs_dir"]  # type: ignore[assignment]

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

    # Validate hot run.yaml files under runs_dir (skipping runs/archive/)
    runs_checked = 0
    if runs_dir.is_dir():
        for rf in sorted(runs_dir.rglob("run.yaml")):
            if RUNS_ARCHIVE_DIRNAME in rf.relative_to(runs_dir).parts:
                continue
            runs_checked += 1
            errors.extend(_validate_run_file(rf))

    for tf in ctx["trails_files"]:  # type: ignore[union-attr]
        for li in lint_trails_file(tf):
            warnings.append(f"[TRAIL-LINT] {li}")

    if as_json:
        _emit_json({
            "ok": not errors,
            "workspace": str(ws_path),
            "workspace_source": ws_source,
            "counts": {
                "masters": len(masters),
                "registered_nodes": len(registry),
                "mounts": len(mounts),
                "runs_checked": runs_checked,
            },
            "errors": errors,
            "warnings": warnings,
        })
        return 1 if errors else 0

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


def _extract_intent_features(text: str) -> Tuple[Set[str], Set[str]]:
    """Extract normalized alphanumeric word tokens and overlapping CJK 2-grams with zero external dependencies."""
    low = text.lower()
    words: Set[str] = set()
    for w in re.findall(r"[a-z0-9]{2,}", low):
        if w in _INTENT_STOPWORDS:
            continue
        words.add(w)
        if len(w) > 5 and w.endswith("ies"):
            words.add(w[:-3] + "y")
        elif len(w) > 4 and w.endswith("s") and not w.endswith("ss"):
            words.add(w[:-1])
    cjk_bigrams: Set[str] = set()
    for seq in re.findall(r"[\u4e00-\u9fff]{2,}", low):
        for i in range(len(seq) - 1):
            cjk_bigrams.add(seq[i : i + 2])
    return words, cjk_bigrams


def score_master_intent(
    query: str,
    fm: Dict[str, object],
    precomputed_q: Optional[Tuple[str, Set[str], Set[str]]] = None,
) -> int:
    """Hybrid phrase + word-token + CJK 2-gram intent scorer resilient to multi-word rephrasing."""
    if precomputed_q is not None:
        q, q_words, q_cjk = precomputed_q
    else:
        q = query.strip().lower()
        if not q:
            return 0
        q_words, q_cjk = _extract_intent_features(q)
    if not q:
        return 0
    score = 0
    raw_triggers = fm.get("triggers", []) if isinstance(fm.get("triggers"), list) else []
    triggers = [str(t).strip().lower() for t in raw_triggers if str(t).strip()]
    for t_low in triggers:
        if t_low == q:
            score += 8
        elif len(t_low) >= 2 and t_low in q:
            score += 5
        elif len(q) >= 3 and q in t_low:
            score += 3

    meta_text = f"{fm.get('id', '')} {fm.get('title', '')} {fm.get('summary', '')}".lower()
    for tok in re.split(r"[\s_-]+", f"{fm.get('id', '')} {fm.get('title', '')}".lower()):
        if len(tok) >= 2 and tok not in _INTENT_STOPWORDS and tok in q:
            score += 1

    t_words, t_cjk = _extract_intent_features(" ".join(triggers))
    m_words, m_cjk = _extract_intent_features(meta_text)

    score += 2 * len(q_words & t_words)
    score += 1 * len((q_words & m_words) - t_words)
    score += 2 * len(q_cjk & t_cjk)
    score += 1 * len((q_cjk & m_cjk) - t_cjk)
    return score


def _target_matches_pattern(target: str, pattern: str) -> bool:
    t_low = target.lower()
    p_low = pattern.strip().lower()
    if not p_low:
        return False
    if p_low.endswith("*"):
        return t_low.startswith(p_low[:-1])
    return t_low == p_low


_SLUG_TOKEN_RE = re.compile(r"[a-z0-9]+(?:[-_][a-z0-9]+)*")
_WORD_ONLY_RE = re.compile(r"[a-z0-9]{2,}")


def _scope_trails_for_activation(
    trails_summary: Dict[str, List[Tuple[str, float, str, str]]],
    declared_patterns: List[str],
    search_corpus: str,
    all_trails: bool,
) -> Tuple[Dict[str, List[Tuple[str, float, str, str]]], str, Dict[str, int], Dict[str, List[str]]]:
    """Keep activation context bounded on large multi-project hubs in O(N) time without per-target regex compilation."""
    totals = {
        "inhibited": len(trails_summary["inhibited"]),
        "cooling": len(trails_summary["cooling"]),
        "check_req": len(trails_summary["check_req"]),
        "active": len(trails_summary["active"]),
        "faded": len(trails_summary["regrown"]),
    }
    guardrails = {
        "inhibited_targets": [t for t, _, _, _ in trails_summary["inhibited"]],
        "cooling_targets": [f"{t} ({tag})" for t, _, tag, _ in trails_summary["cooling"]],
        "check_req_targets": [f"{t} ({tag})" for t, _, tag, _ in trails_summary["check_req"]],
    }
    total_count = sum(totals.values())
    if all_trails:
        return trails_summary, "all", totals, guardrails

    corpus_low = search_corpus.lower()
    slug_tokens = set(_SLUG_TOKEN_RE.findall(corpus_low))
    word_list = _WORD_ONLY_RE.findall(corpus_low)
    bigrams = {f"{word_list[i]} {word_list[i + 1]}" for i in range(len(word_list) - 1)}
    trigrams = {f"{word_list[i]} {word_list[i + 1]} {word_list[i + 2]}" for i in range(len(word_list) - 2)}

    known_targets = {t for bucket in trails_summary.values() for t, _, _, _ in bucket}
    mentioned: Set[str] = set()
    for t in known_targets:
        t_low = t.lower()
        if t_low in slug_tokens:
            mentioned.add(t)
            continue
        if "-" in t_low or "_" in t_low:
            parts = [p for p in t_low.replace("_", "-").split("-") if p]
            phrase = " ".join(parts)
            if (len(parts) == 2 and phrase in bigrams) or (len(parts) == 3 and phrase in trigrams):
                mentioned.add(t)

    if declared_patterns:
        keep = {
            t
            for t in known_targets
            if t in mentioned or any(_target_matches_pattern(t, pat) for pat in declared_patterns)
        }
        scoped = {k: [row for row in rows if row[0] in keep] for k, rows in trails_summary.items()}
        return scoped, "declared", totals, guardrails

    if total_count <= 8:
        return trails_summary, "full", totals, guardrails

    scoped = {k: [row for row in rows if row[0] in mentioned] for k, rows in trails_summary.items()}
    return scoped, "relevant", totals, guardrails


def _collect_unfinished_runs(
    candidate_runs_dirs: List[Path],
    master_id: Optional[str] = None,
) -> List[Tuple[Path, Dict[str, object]]]:
    active_runs: List[Tuple[Path, Dict[str, object]]] = []
    seen_files: Set[Path] = set()
    for rdir in candidate_runs_dirs:
        if not rdir.is_dir():
            continue
        for rf in sorted(rdir.rglob("run.yaml")):
            rf_resolved = rf.resolve()
            if rf_resolved in seen_files:
                continue
            if RUNS_ARCHIVE_DIRNAME in rf.relative_to(rdir).parts:
                continue
            r_txt, _ = safe_read_text(rf)
            if r_txt is None:
                continue
            rdata = parse_yaml_block(r_txt)
            st = str(rdata.get("status", ""))
            if st not in ACTIVE_RUN_STATUSES:
                continue
            if master_id is not None:
                touches = rdata.get("also_touches", []) if isinstance(rdata.get("also_touches"), list) else []
                if rdata.get("sop_id") != master_id and master_id not in touches:
                    continue
            seen_files.add(rf_resolved)
            active_runs.append((rf, rdata))
    return active_runs


def cmd_activate(
    ws_file_str: str,
    query: str,
    unit_filter: Optional[str],
    today_str: Optional[str] = None,
    all_trails: bool = False,
    as_json: bool = False,
) -> int:
    def fail(msg: str) -> int:
        if as_json:
            _emit_json({"ok": False, "error": msg, "query": query})
        else:
            print(f"[ERROR] {msg}")
        return 1

    ws_path, ws_source, ws_err = resolve_workspace_with_source(ws_file_str)
    if ws_path is None:
        return fail(ws_err or "Workspace not found.")
    if today_str:
        parsed_today = parse_iso_date_safe(today_str)
        if parsed_today is None:
            return fail(f"Invalid `--today` `{today_str}` (expected valid ISO date `YYYY-MM-DD`).")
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

    q = query.strip().lower()
    is_catalog_probe = q in ("", "*", "?", "list")
    pre_q = (q, *_extract_intent_features(q)) if not is_catalog_probe else None
    scored_masters: List[Tuple[int, Path, Dict[str, object], str]] = []
    available_masters: List[Dict[str, object]] = []
    for mp in masters:
        if not mp.is_file():
            continue
        m_txt, _ = safe_read_text(mp)
        if m_txt is None:
            continue
        fm, mbody = parse_frontmatter(m_txt)
        if not fm:
            continue
        raw_trigs = fm.get("triggers", []) if isinstance(fm.get("triggers"), list) else []
        available_masters.append({
            "id": str(fm.get("id", mp.stem)),
            "title": str(fm.get("title", "")),
            "gate": str(fm.get("gate", "auto")),
            "triggers": [str(x) for x in raw_trigs],
        })
        if not is_catalog_probe:
            score = score_master_intent(query, fm, precomputed_q=pre_q)
            if score > 0:
                scored_masters.append((score, mp, fm, mbody))

    if is_catalog_probe:
        cat_runs_dirs: List[Path] = [runs_dir]
        for mp in masters:
            mr = (mp.parent.parent / "runs").resolve()
            if mr not in cat_runs_dirs:
                cat_runs_dirs.append(mr)
        all_active_runs = _collect_unfinished_runs(cat_runs_dirs, master_id=None)
        full_trails = evaluate_trails(tfiles, today)
        _, _, routing_totals, routing_guardrails = _scope_trails_for_activation(full_trails, [], "", False)
        hints = check_compaction_hints(tfiles, runs_dir)
        warnings: List[str] = list(ctx.get("load_errors", []))  # type: ignore[arg-type]
        for tf in tfiles:
            for li in lint_trails_file(tf):
                warnings.append(f"[TRAIL-LINT] {li}")
        if as_json:
            payload_cat: Dict[str, Any] = {
                "ok": True,
                "mode": "catalog",
                "server_version": CLI_VERSION,
                "query": query or "*",
                "today": today.isoformat(),
                "workspace": str(ws_path),
                "workspace_source": ws_source,
                "counts": {
                    "masters": len(available_masters),
                    "registered_nodes": len(registry),
                    "mounts": len(mounts),
                    "trails_sources": sum(1 for tf in tfiles if tf.is_file()),
                },
                "available_masters": available_masters,
                "unfinished_runs": [
                    {
                        "run_id": rdata.get("run_id"),
                        "sop_id": rdata.get("sop_id"),
                        "status": rdata.get("status"),
                        "stage": rdata.get("stage"),
                        "path": str(rf),
                        "blockers": rdata.get("blockers", []) if isinstance(rdata.get("blockers"), list) else [],
                    }
                    for rf, rdata in all_active_runs
                ],
                "routing_totals": routing_totals,
                "routing_guardrails": routing_guardrails,
                "warnings": warnings,
                "compaction_hints": hints,
            }
            if all_trails:
                payload_cat["routing"] = serialize_trails_summary(full_trails, active_limit=None)
            _emit_json(payload_cat)
            return 0

        print(f"=== SOP.md WORKSPACE CATALOG & INIT STATUS (v{CLI_VERSION}) ===")
        print(f"Workspace: {ws_path} (source={ws_source})")
        print(f"Graph    : {len(available_masters)} master(s), {len(registry)} registered node(s), {len(mounts)} mount(s)")
        print("Available Master SOPs:")
        if not available_masters:
            print("  (none registered)")
        for am in available_masters:
            t_preview = ", ".join(am["triggers"][:5]) if am["triggers"] else "(no triggers)"  # type: ignore[index]
            print(f"  - `{am['id']}`: {am['title']} [gate={am['gate']}, triggers: {t_preview}]")
        if all_active_runs:
            print(f"\nUnfinished Runs ({len(all_active_runs)}):")
            for rf, rdata in all_active_runs:
                print(f"  - {rdata.get('run_id')} [{rdata.get('sop_id')}] status={rdata.get('status')} stage={rdata.get('stage')} ({rf})")
        if routing_guardrails["inhibited_targets"] or routing_guardrails["cooling_targets"] or routing_guardrails["check_req_targets"]:
            print("\nRouting Guardrails:")
            if routing_guardrails["inhibited_targets"]:
                print(f"  - HARD INHIBITED (x): {', '.join(routing_guardrails['inhibited_targets'])}")
            if routing_guardrails["cooling_targets"]:
                print(f"  - COOLING (~): {', '.join(routing_guardrails['cooling_targets'])}")
            if routing_guardrails["check_req_targets"]:
                print(f"  - CHECK REQ: {', '.join(routing_guardrails['check_req_targets'])}")
        for w in warnings:
            print(f"  [WARN] {w}")
        return 0

    if not scored_masters:
        msg = f"No Master SOP matched intent query: `{query}` (checked {len(available_masters)} Master SOP(s) via `{ws_path.name}`)"
        if as_json:
            _emit_json({
                "ok": False,
                "error": msg,
                "query": query,
                "workspace": str(ws_path),
                "workspace_source": ws_source,
                "masters_checked": len(available_masters),
                "available_masters": available_masters,
            })
        else:
            print(f"[MISS] {msg}")
            if available_masters:
                print("Available Master SOPs:")
                for am in available_masters:
                    t_preview = ", ".join(am["triggers"][:5]) if am["triggers"] else "(no triggers)"  # type: ignore[index]
                    print(f"  - `{am['id']}`: {am['title']} [triggers: {t_preview}]")
        return 1

    scored_masters.sort(key=lambda item: item[0], reverse=True)
    best_score, best_master, best_fm, best_body = scored_masters[0]
    tied_ids = [str(fm.get("id")) for sc, _, fm, _ in scored_masters[1:] if sc == best_score]

    mid = str(best_fm.get("id"))
    units = best_fm.get("units", []) if isinstance(best_fm.get("units"), list) else []
    selected: List[Tuple[str, Path, Dict[str, str]]] = []
    notes_pack: List[Tuple[str, List[str]]] = []
    combined_bodies = [best_body]
    declared_targets: List[str] = [
        str(x) for x in (best_fm.get("targets", []) if isinstance(best_fm.get("targets"), list) else []) if str(x).strip()
    ]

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
            ufm, ubody = parse_frontmatter(u_txt)
            if ufm and isinstance(ufm.get("targets"), list):
                for ut in ufm["targets"]:  # type: ignore[union-attr]
                    if str(ut).strip() and str(ut) not in declared_targets:
                        declared_targets.append(str(ut))
            combined_bodies.append(ubody)
            fn = extract_field_notes(ubody)
            if fn:
                notes_pack.append((uref, fn))

    # Also check inherited parent runs_dirs or local runs_dir without full-disk rglob("*")
    candidate_runs_dirs = [runs_dir]
    master_runs = (best_master.parent.parent / "runs").resolve()
    if master_runs not in candidate_runs_dirs:
        candidate_runs_dirs.append(master_runs)
    active_runs = _collect_unfinished_runs(candidate_runs_dirs, master_id=mid)

    act_paths = list(dict.fromkeys([ws_path, best_master] + [p for _, p, _ in selected] + [r for r, _ in active_runs]))
    act_bytes = sum(p.stat().st_size for p in act_paths if p.is_file())
    joined_text = "\n".join(combined_bodies)
    used_mounts = [(alias, mp) for alias, mp in mounts.items() if f"@{alias}" in joined_text]
    full_trails = evaluate_trails(tfiles, today)
    scoped_trails, routing_scope, routing_totals, routing_guardrails = _scope_trails_for_activation(
        full_trails,
        declared_targets,
        f"{query}\n{best_fm.get('id', '')}\n{best_fm.get('title', '')}\n{best_body}",
        all_trails,
    )
    limit = None if all_trails else ACTIVATE_DEFAULT_ACTIVE_TRAIL_LIMIT
    hints = check_compaction_hints(tfiles, runs_dir)

    if as_json:
        payload: Dict[str, Any] = {
            "ok": True,
            "mode": "matched",
            "query": query,
            "today": today.isoformat(),
            "workspace": str(ws_path),
            "workspace_source": ws_source,
            "master": {
                "id": mid,
                "title": best_fm.get("title"),
                "gate": best_fm.get("gate"),
                "source": str(best_master),
                "match_score": best_score,
                "tied_alternatives": tied_ids,
            },
            "env": env,
            "mounts": {a: str(p) for a, p in used_mounts},
            "units": [{"ref": uref, "path": str(upath), "bind": binds} for uref, upath, binds in selected],
            "unfinished_runs": [
                {
                    "run_id": rdata.get("run_id"),
                    "status": rdata.get("status"),
                    "stage": rdata.get("stage"),
                    "path": str(rf),
                    "blockers": rdata.get("blockers", []) if isinstance(rdata.get("blockers"), list) else [],
                }
                for rf, rdata in active_runs
            ],
            "field_notes": [{"unit": uref, "notes": notes} for uref, notes in notes_pack],
            "routing_scope": routing_scope,
            "routing_totals": routing_totals,
            "routing": serialize_trails_summary(scoped_trails, active_limit=limit),
            "context_files": len(act_paths),
            "context_bytes": act_bytes,
            "compaction_hints": hints,
        }
        if routing_scope in ("relevant", "declared"):
            payload["routing_guardrails"] = routing_guardrails
        _emit_json(payload)
        return 0

    print(f'=== SOP.md ACTIVATION PACK (Query: "{query}") ===')
    print(f"Master   : `{mid}` — {best_fm.get('title')} (gate={best_fm.get('gate')})")
    if tied_ids:
        print(f"Note     : Tied match score ({best_score}) with alternative Master SOP(s): {', '.join(tied_ids)}")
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

    if any(scoped_trails.values()):
        print(f"\n4. Routing State (today={today}, scope={routing_scope}):")
        print_trails_summary(scoped_trails, indent="   ", active_limit=limit)
    elif sum(routing_totals.values()) > 0:
        print(
            f"\n4. Routing State (today={today}, scope={routing_scope}): "
            f"0 matched targets in this SOP (workspace totals: {routing_totals['inhibited']} inhibited, "
            f"{routing_totals['cooling']} cooling, {routing_totals['active']} active; pass --all-trails to expand)."
        )

    print(f"\n5. Activated Context Size: {len(act_paths)} file(s) ({act_bytes:,} bytes)")
    if hints:
        print("\n6. Compaction Hints:")
        for h in hints:
            print(f"   - {h}")
    return 0


def cmd_impact(ws_file_str: str, target_ref: str, as_json: bool = False) -> int:
    ws_path, ws_err = resolve_workspace_arg(ws_file_str)
    if ws_path is None:
        if as_json:
            _emit_json({"ok": False, "error": ws_err})
        else:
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

    if as_json:
        _emit_json({
            "ok": True,
            "workspace": str(ws_path),
            "unit_ref": norm_ref,
            "impact_count": len(hits),
            "masters": [{"id": hid, "title": title} for hid, title in hits],
        })
        return 0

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


def cmd_backprop(ws_file_str: str, unit_ref: str, title: str, note: str, as_json: bool = False) -> int:
    def fail(msg: str) -> int:
        if as_json:
            _emit_json({"ok": False, "error": msg})
        else:
            print(f"[ERROR] {msg}")
        return 1

    ws_path, ws_err = resolve_workspace_arg(ws_file_str)
    if ws_path is None:
        return fail(ws_err or "Workspace not found.")
    ctx = load_workspace(ws_path)
    registry: Dict[str, Path] = ctx["registry"]  # type: ignore[assignment]
    norm_ref = unit_ref if unit_ref.startswith("sop://") else f"sop://{unit_ref}"
    upath = registry.get(norm_ref)
    if not upath or not upath.is_file():
        avail = sorted(registry.keys())
        hint = f" Available units: {avail}" if avail else ""
        return fail(f"Registered unit not found: `{norm_ref}`.{hint}")

    clean_title = " ".join(title.splitlines()).strip()
    clean_note = " ".join(note.splitlines()).strip()
    if not clean_title or not clean_note:
        return fail("Both `--title` and `--note` must be non-empty.")

    ym = dt.date.today().strftime("%Y-%m")
    entry = f"- [verified: {ym}] **{clean_title}**: {clean_note}"

    exact_sig = f"**{clean_title}**: {clean_note}"

    def _apply_note(cur_txt: str) -> Tuple[Optional[str], Dict[str, Any]]:
        _, cur_body = parse_frontmatter(cur_txt)
        cur_notes = extract_field_notes(cur_body)
        if any(n.endswith(exact_sig) or f"] {exact_sig}" in n or n == f"- {exact_sig}" for n in cur_notes):
            return None, {"skipped": True, "notes": cur_notes}
        updated = insert_field_note(cur_txt, entry)
        _, upd_body = parse_frontmatter(updated)
        upd_notes = extract_field_notes(upd_body)
        return updated, {"skipped": False, "notes": upd_notes}

    write_err, meta = _atomic_modify_file(upath, _apply_note)
    if write_err is not None:
        return fail(write_err)

    all_notes: List[str] = meta["notes"]
    skipped: bool = meta["skipped"]
    over_cap = len(all_notes) > 12

    if as_json:
        _emit_json({
            "ok": True,
            "workspace": str(ws_path),
            "unit_ref": norm_ref,
            "file": str(upath),
            "skipped_duplicate": skipped,
            "entry": entry,
            "field_notes_count": len(all_notes),
            "soft_cap_exceeded": over_cap,
            "consolidation_hint": (
                f"`{norm_ref}` now has {len(all_notes)} Field Notes (>12 soft cap); consider consolidating older entries."
                if over_cap
                else None
            ),
        })
        return 0

    if skipped:
        print(f"[SKIP] Field Note already exists in `{norm_ref}`.")
        return 0
    print(f"Recorded Field Note in `{norm_ref}` ({upath.name}):\n  + {entry}\n")
    if over_cap:
        print(f"[WARN] `{norm_ref}` now has {len(all_notes)} Field Notes (>12 soft cap; consolidate recommended).")
    return cmd_impact(str(ws_path), norm_ref)


def cmd_sanitize(target_str: str, allow_domains: List[str], as_json: bool = False) -> int:
    target = Path(target_str).expanduser().resolve()
    if not target.exists():
        if as_json:
            _emit_json({"ok": False, "error": f"Path not found: {target}", "findings": []})
        else:
            print(f"[ERROR] Path not found: {target}")
        return 1

    allowed = set(SAFE_EMAIL_DOMAINS) | {d.lower() for d in allow_domains}
    text_exts = {".md", ".yaml", ".yml", ".json", ".cff", ".txt", ".py", ".sh", ".csv", ".log"}
    files = _iter_safe_files(target)

    findings: List[str] = []
    scanned = 0

    for fp in files:
        if not fp.is_file() or fp.name == "sop_cli.py":
            continue
        if any(p in SKIP_WALK_DIRS for p in fp.parts):
            continue
        if fp.suffix.lower() not in text_exts and not fp.name.startswith("LICENSE"):
            continue
        try:
            if fp.stat().st_size > MAX_SOP_TEXT_BYTES:
                continue
        except OSError:
            continue

        scanned += 1
        rel = fp.relative_to(target if target.is_dir() else target.parent)
        try:
            with fp.open("r", encoding="utf-8") as fh:
                for lineno, line in enumerate(fh, start=1):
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
        except (UnicodeDecodeError, OSError):
            continue

    if as_json:
        _emit_json({
            "ok": not findings,
            "target": str(target),
            "files_scanned": scanned,
            "findings": findings,
        })
        return 1 if findings else 0

    print(f"Sanitization scan completed across {scanned} file(s):")
    if findings:
        for item in findings:
            print(f"  [LEAK RISK] {item}")
        print(f"\nResult: BLOCKED ({len(findings)} item(s) flagged).")
        return 1
    print("\nResult: CLEAN (0 local paths, secrets, profile hashes, or private emails detected).")
    return 0


def cmd_init_run(master_sop_str: str, run_name: str) -> int:
    master_path = Path(master_sop_str).expanduser().resolve()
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

    try:
        run_file.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(run_file), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    except FileExistsError:
        print(f"[ERROR] Run state file already exists: {run_file}")
        return 1
    except OSError as exc:
        print(f"[ERROR] Cannot create run state file `{run_file}` ({exc.strerror or exc})")
        return 1
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"Initialized shared state bus: {run_file}")
    return 0


MCP_SERVER_INSTRUCTIONS = (
    "SOP.md v0.3 plain-text workflow contract & routing MCP server. "
    "Before scanning project folders for multi-step workflows, releases, or external channels: "
    "1) Call `sop_activate(workspace=<project_abs_path>, query=<intent>)` to load matched Master/Sub-SOPs, active `run.yaml` resume state, Field Notes, and relevant routing guardrails (pass `query=\"*\"` or omit `query` for a workspace startup catalog & health summary). "
    "2) Call `sop_smell(workspace=<project_abs_path>)` when planning external channel/target selection. "
    "3) Record 1-line channel outcomes via `sop_trail` and durable structural lessons via `sop_backprop`."
)

MCP_TOOLS_SPEC: List[Dict[str, Any]] = [
    {
        "name": "sop_activate",
        "description": "Match a Master SOP workflow by intent query, returning mounts, ordered units, unfinished runs, Field Notes, and scoped routing guardrails as JSON. Pass `query=\"*\"` (or omit `query`) for workspace bootstrap / catalog inspection (`ok: true`, listing `available_masters`, `unfinished_runs`, and `routing_guardrails`).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workspace": {"type": "string", "description": "Absolute path to the active project directory or `sop-workspace.yaml` (recommended; falls back to CWD -> MCP client roots -> `SOP_WORKSPACE`)."},
                "query": {"type": "string", "description": "Intent keywords to match a Master SOP, or `*` (default when omitted) for workspace catalog & startup health summary."},
                "unit": {"type": "string", "description": "Optional substring filter for local units."},
                "today": {"type": "string", "description": "Optional YYYY-MM-DD reference date."},
                "all_trails": {"type": "boolean", "description": "Return all routing targets across the workspace instead of scoping to relevant targets."},
            },
        },
    },
    {
        "name": "sop_smell",
        "description": "Evaluate time-decaying routing state from trails.log (+/-/x/~/!) across workspace and inherited extends: hubs.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workspace": {"type": "string", "description": "Absolute path to the active project directory or `sop-workspace.yaml`."},
                "today": {"type": "string", "description": "Optional YYYY-MM-DD reference date."},
                "target": {"type": "string", "description": "Optional case-insensitive target substring filter."},
                "limit": {"type": "integer", "description": "Optional cap on active targets returned."},
            },
        },
    },
    {
        "name": "sop_trail",
        "description": "Safely append a canonical 1-line outcome (+/-/x/~/!) to trails.log. Permanent `x` vetoes should be confirmed under human_signoff.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workspace": {"type": "string", "description": "Absolute path to the active project directory or `sop-workspace.yaml`."},
                "symbol": {"type": "string", "enum": ["+", "-", "x", "~", "!"]},
                "target": {"type": "string", "description": "Opaque target slug without spaces or `|`."},
                "note": {"type": "string", "description": "Concise operational reason."},
                "date": {"type": "string", "description": "Optional YYYY-MM-DD date."},
                "until": {"type": "string", "description": "Optional YYYY-MM-DD cooldown expiry for `~`."},
                "req": {"type": "array", "items": {"type": "string"}, "description": "Optional precondition tokens for `~`."},
                "local": {"type": "boolean", "description": "Write to child-local trails.log instead of inherited hub log."},
            },
            "required": ["symbol", "target", "note"],
        },
    },
    {
        "name": "sop_backprop",
        "description": "Atomically record a verified durable operational lesson (`[verified: YYYY-MM]`) into a registered Sub-SOP's `## Field Notes` section.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workspace": {"type": "string", "description": "Absolute path to the active project directory or `sop-workspace.yaml`."},
                "unit": {"type": "string", "description": "Registered Sub-SOP URI (e.g. `sop://shared/guard` or `shared/guard`)."},
                "title": {"type": "string", "description": "Short 2-6 word pattern title."},
                "note": {"type": "string", "description": "Concise 1-2 sentence reusable operational lesson (zero PII or secrets)."},
            },
            "required": ["unit", "title", "note"],
        },
    },
    {
        "name": "sop_validate_graph",
        "description": "Statically validate a sop-workspace.yaml DAG, @mounts, extends: inheritance, dataflow contracts, active run.yaml files, and trails.log lint.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workspace": {"type": "string", "description": "Absolute path to the active project directory or `sop-workspace.yaml`."},
            },
        },
    },
]


def _reset_mcp_session_state() -> None:
    global _MCP_CLIENT_SUPPORTS_ROOTS, _MCP_ROOTS_REQ_SEQ
    _MCP_SESSION_ROOTS.clear()
    _MCP_CLIENT_SUPPORTS_ROOTS = False
    _MCP_ROOTS_REQ_SEQ = 0
    _MCP_PENDING_ROOTS_REQ_IDS.clear()


def _normalize_mcp_workspace_arg(ws_raw: Any) -> str:
    """Normalize per-call workspace argument without mutating session-wide MCP roots (prevents cross-chat bleed)."""
    s = str(ws_raw or "").strip()
    return s if s else "."


def _coerce_bool(val: Any, default: bool = False) -> bool:
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        low = val.strip().lower()
        if low in ("true", "1", "yes"):
            return True
        if low in ("false", "0", "no", ""):
            return False
    return bool(val)


def _coerce_optional_int(val: Any, field_name: str) -> Tuple[Optional[int], Optional[str]]:
    if val is None or val == "":
        return None, None
    if isinstance(val, bool):
        return None, f"Invalid integer for `{field_name}`: `{val}`"
    try:
        parsed = int(val)
    except (TypeError, ValueError):
        return None, f"Invalid integer for `{field_name}`: `{val}`"
    if parsed < 0:
        return None, f"`{field_name}` must be >= 0 (got `{parsed}`)"
    return parsed, None


def _coerce_str_list(val: Any) -> List[str]:
    if val is None:
        return []
    if isinstance(val, list):
        return [str(x) for x in val if str(x).strip()]
    if isinstance(val, str):
        return [val.strip()] if val.strip() else []
    return [str(val)]


def _mcp_invoke_tool(name: str, arguments: Dict[str, Any]) -> Tuple[int, str]:
    global _MCP_COMPACT_MODE
    buf = io.StringIO()
    try:
        ws_arg = _normalize_mcp_workspace_arg(arguments.get("workspace"))
        with _MCP_STDOUT_MUTEX:
            prev_compact = _MCP_COMPACT_MODE
            _MCP_COMPACT_MODE = True
            try:
                with contextlib.redirect_stdout(buf):
                    if name == "sop_activate":
                        raw_q = arguments.get("query")
                        q_str = "*" if raw_q is None or (isinstance(raw_q, str) and not raw_q.strip()) else str(raw_q).strip()
                        rc = cmd_activate(
                            ws_arg,
                            q_str,
                            str(arguments["unit"]) if arguments.get("unit") is not None else None,
                            str(arguments["today"]) if arguments.get("today") is not None else None,
                            _coerce_bool(arguments.get("all_trails"), False),
                            as_json=True,
                        )
                    elif name == "sop_smell":
                        limit_val, lim_err = _coerce_optional_int(arguments.get("limit"), "limit")
                        if lim_err:
                            _emit_json({"ok": False, "error": lim_err})
                            rc = 1
                        else:
                            rc = cmd_smell(
                                ws_arg,
                                str(arguments["today"]) if arguments.get("today") is not None else None,
                                str(arguments["target"]) if arguments.get("target") is not None else None,
                                limit_val,
                                as_json=True,
                            )
                    elif name == "sop_trail":
                        reqs = _coerce_str_list(arguments.get("req"))
                        rc = cmd_trail(
                            ws_arg,
                            str(arguments.get("symbol", "")),
                            str(arguments.get("target", "")),
                            str(arguments.get("note", "")),
                            str(arguments["date"]) if arguments.get("date") is not None else None,
                            str(arguments["until"]) if arguments.get("until") is not None else None,
                            reqs,
                            _coerce_bool(arguments.get("local"), False),
                            as_json=True,
                        )
                    elif name == "sop_backprop":
                        rc = cmd_backprop(
                            ws_arg,
                            str(arguments.get("unit", "")),
                            str(arguments.get("title", "")),
                            str(arguments.get("note", "")),
                            as_json=True,
                        )
                    elif name == "sop_validate_graph":
                        rc = cmd_validate_graph(ws_arg, as_json=True)
                    else:
                        _emit_json({"ok": False, "error": f"Unknown tool `{name}`."})
                        rc = 1
            finally:
                _MCP_COMPACT_MODE = prev_compact
    except Exception as exc:  # Never allow unexpected input shapes to terminate the long-lived MCP daemon
        err_json = json.dumps({"ok": False, "error": f"Internal tool error in `{name}`: {exc}"}, ensure_ascii=False, separators=(",", ":"))
        return 1, err_json
    return rc, buf.getvalue().strip()


def _extract_mcp_roots(params: Dict[str, Any], replace: bool = False) -> bool:
    raw_roots = params.get("roots")
    if not isinstance(raw_roots, list):
        return False
    parsed_roots: List[Path] = []
    for item in raw_roots:
        uri = item.get("uri") if isinstance(item, dict) else (item if isinstance(item, str) else None)
        if not isinstance(uri, str) or not uri.strip():
            continue
        u = uri.strip()
        if u.startswith("file://"):
            parsed = urllib.parse.urlparse(u)
            netloc = urllib.parse.unquote(parsed.netloc or "")
            path_s = urllib.parse.unquote(parsed.path or "")
            if re.match(r"^[A-Za-z]:$", netloc):
                # Tolerate non-standard Windows URIs like `file://C:/path` or `file://C:\path`
                path_s = netloc + path_s
            elif re.match(r"^/[A-Za-z]:[/\\]", path_s):
                # Standard RFC 8089 Windows URI `file:///C:/path`
                path_s = path_s[1:]
            elif netloc and netloc.lower() != "localhost":
                path_s = f"//{netloc}{path_s}"
            cand = Path(path_s).expanduser().resolve()
        else:
            cand = Path(u).expanduser().resolve()
        if cand.exists() and cand not in parsed_roots:
            parsed_roots.append(cand)
    if replace:
        _MCP_SESSION_ROOTS[:] = parsed_roots
    else:
        for cand in parsed_roots:
            if cand not in _MCP_SESSION_ROOTS:
                _MCP_SESSION_ROOTS.append(cand)
    return True


def _maybe_build_mcp_roots_request(req: Any) -> Optional[Dict[str, Any]]:
    """Build a server-initiated `roots/list` JSON-RPC request per MCP 2024-11-05 when client advertises `capabilities.roots`."""
    global _MCP_ROOTS_REQ_SEQ
    if not _MCP_CLIENT_SUPPORTS_ROOTS or not isinstance(req, dict) or req.get("jsonrpc") != "2.0":
        return None
    method = req.get("method")
    params = req.get("params") if isinstance(req.get("params"), dict) else {}
    should_query = False
    if method == "notifications/initialized" and not _MCP_SESSION_ROOTS:
        should_query = True
    elif method == "notifications/roots/list_changed" and not isinstance(params.get("roots"), list):
        should_query = True
    if not should_query:
        return None
    _MCP_ROOTS_REQ_SEQ += 1
    req_id = f"sop-roots-{_MCP_ROOTS_REQ_SEQ}"
    _MCP_PENDING_ROOTS_REQ_IDS.add(req_id)
    return {"jsonrpc": "2.0", "id": req_id, "method": "roots/list"}


def handle_mcp_request(req: Any) -> Optional[Dict[str, Any]]:
    """Process a single JSON-RPC 2.0 MCP request or client response; returns None for notifications/responses."""
    global _MCP_CLIENT_SUPPORTS_ROOTS
    if not isinstance(req, dict) or req.get("jsonrpc") != "2.0":
        req_id = req.get("id") if isinstance(req, dict) else None
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32600, "message": "Invalid JSON-RPC 2.0 request."}}

    # Client response to a server-initiated request (e.g. `roots/list`): never emit a reply to a response
    if "method" not in req and "id" in req and ("result" in req or "error" in req):
        resp_id = str(req.get("id"))
        if resp_id in _MCP_PENDING_ROOTS_REQ_IDS:
            _MCP_PENDING_ROOTS_REQ_IDS.discard(resp_id)
            res_obj = req.get("result")
            if isinstance(res_obj, dict):
                _extract_mcp_roots(res_obj, replace=True)
        return None

    req_id = req.get("id")
    method = req.get("method")
    if not isinstance(method, str):
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32600, "message": "Missing string `method`."}}
    params = req.get("params") if isinstance(req.get("params"), dict) else {}

    if method == "notifications/initialized" or method.startswith("notifications/") or "id" not in req:
        if method == "notifications/roots/list_changed":
            _extract_mcp_roots(params, replace=True)
        return None
    if method == "initialize":
        _reset_mcp_session_state()
        caps = params.get("capabilities") if isinstance(params.get("capabilities"), dict) else {}
        _MCP_CLIENT_SUPPORTS_ROOTS = isinstance(caps.get("roots"), dict)
        _extract_mcp_roots(params, replace=True)
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "sop-md", "version": CLI_VERSION},
                "instructions": MCP_SERVER_INSTRUCTIONS,
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOLS_SPEC}}
    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"resources": []}}
    if method == "prompts/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"prompts": []}}
    if method == "tools/call":
        tname = str(params.get("name", ""))
        raw_args = params.get("arguments")
        if raw_args is not None and not isinstance(raw_args, dict):
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": "`arguments` must be a JSON object."},
            }
        targs = raw_args if isinstance(raw_args, dict) else {}
        if tname not in {t["name"] for t in MCP_TOOLS_SPEC}:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": f"Unknown tool: {tname}"},
            }
        rc, out = _mcp_invoke_tool(tname, targs)
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "content": [{"type": "text", "text": out}],
                "isError": rc != 0,
            },
        }
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def _emit_mcp_frame(payload_obj: Any, use_content_length: bool) -> None:
    encoded = json.dumps(payload_obj, ensure_ascii=False).encode("utf-8")
    out_buf = sys.stdout.buffer
    if use_content_length:
        header = f"Content-Length: {len(encoded)}\r\n\r\n".encode("ascii")
        out_buf.write(header + encoded)
    else:
        out_buf.write(encoded + b"\n")
    out_buf.flush()


def cmd_mcp() -> int:
    """Run a zero-dependency JSON-RPC 2.0 stdio MCP server supporting both NDJSON and Content-Length framing."""
    stdin_buf = sys.stdin.buffer
    while True:
        raw_line = stdin_buf.readline()
        if not raw_line:
            break
        stripped = raw_line.strip()
        if not stripped:
            continue

        use_cl = False
        if stripped.lower().startswith(b"content-length:"):
            use_cl = True
            try:
                cl_len = int(stripped.split(b":", 1)[1].strip())
            except ValueError:
                _emit_mcp_frame({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Invalid Content-Length header."}}, True)
                continue
            if cl_len < 0 or cl_len > MAX_SOP_TEXT_BYTES:
                while True:
                    hline = stdin_buf.readline()
                    if not hline or not hline.strip():
                        break
                _emit_mcp_frame({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": f"Content-Length {cl_len} out of bounds."}}, True)
                if cl_len > MAX_SOP_TEXT_BYTES:
                    break
                continue
            # Consume remaining HTTP-style headers until blank line
            while True:
                hline = stdin_buf.readline()
                if not hline or not hline.strip():
                    break
            body_bytes = stdin_buf.read(cl_len)
            if not body_bytes:
                break
            raw_json_str = body_bytes.decode("utf-8", errors="replace")
        elif b":" in stripped and not stripped.startswith((b"{", b"[")) and stripped.lower().startswith((b"content-type:",)):
            # Optional leading Content-Type header before Content-Length
            continue
        else:
            raw_json_str = stripped.decode("utf-8", errors="replace")

        try:
            msg = json.loads(raw_json_str)
        except json.JSONDecodeError as exc:
            _emit_mcp_frame({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}}, use_cl)
            continue

        if isinstance(msg, list):
            if not msg:
                _emit_mcp_frame({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Empty JSON-RPC batch."}}, use_cl)
                continue
            batch_resps: List[Dict[str, Any]] = []
            batch_srv_reqs: List[Dict[str, Any]] = []
            for item in msg:
                r = handle_mcp_request(item)
                if r is not None:
                    batch_resps.append(r)
                srv_r = _maybe_build_mcp_roots_request(item)
                if srv_r is not None:
                    batch_srv_reqs.append(srv_r)
            if batch_resps:
                _emit_mcp_frame(batch_resps, use_cl)
            for srv_r in batch_srv_reqs:
                _emit_mcp_frame(srv_r, use_cl)
            continue

        resp = handle_mcp_request(msg)
        if resp is not None:
            _emit_mcp_frame(resp, use_cl)
        srv_req = _maybe_build_mcp_roots_request(msg)
        if srv_req is not None:
            _emit_mcp_frame(srv_req, use_cl)
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="sop_cli.py",
        description=f"Domain-agnostic workflow contract validator, routing log evaluator, hygiene scanner & stdio MCP bridge for SOP.md (v{CLI_VERSION}).",
    )
    parser.add_argument("--version", action="version", version=f"sop-md {CLI_VERSION}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate", help="Validate SOP.md / *.sop.md contracts and unit links.")
    p_val.add_argument("path", nargs="?", default=".")
    p_val.add_argument("--json", action="store_true", dest="as_json", help="Emit machine-readable JSON output.")

    p_vg = sub.add_parser("validate-graph", help="Validate a sop-workspace.yaml workflow graph (accepts file or directory).")
    p_vg.add_argument("workspace", nargs="?", default=".")
    p_vg.add_argument("--json", action="store_true", dest="as_json", help="Emit machine-readable JSON output.")

    p_act = sub.add_parser("activate", help="Intent-driven SOP activation, run.yaml resume & routing log summary.")
    p_act.add_argument("workspace", nargs="?", default=".")
    p_act.add_argument("--query", required=True)
    p_act.add_argument("--unit", default=None, help="Optional filter to narrow non-shared local unit nodes.")
    p_act.add_argument("--today", default=None, help="Optional YYYY-MM-DD reference date for trail decay.")
    p_act.add_argument("--all-trails", action="store_true", help="Print all active trail targets without top-10 cap.")
    p_act.add_argument("--json", action="store_true", dest="as_json", help="Emit machine-readable JSON output.")

    p_tr = sub.add_parser("trail", help="Safely append a canonical 1-line outcome (+/-/x/~/!) to trails.log.")
    p_tr.add_argument("trail_args", nargs="+", metavar="[workspace] <+|-|x|~|!> <target> <note>")
    p_tr.add_argument("--date", default=None, help="Optional YYYY-MM-DD date (default: today).")
    p_tr.add_argument("--until", default=None, help="Optional YYYY-MM-DD cooldown expiry for `~` entries.")
    p_tr.add_argument("--req", action="append", default=[], help="Optional precondition gate token (e.g. `quota_reset`, repeatable).")
    p_tr.add_argument("--local", action="store_true", help="Write to child directory trails.log instead of inherited hub trails.log.")
    p_tr.add_argument("--json", action="store_true", dest="as_json", help="Emit machine-readable JSON output.")

    p_sm = sub.add_parser("smell", help="Evaluate read-time half-life decayed routing logs across workspace + extends.")
    p_sm.add_argument("workspace", nargs="?", default=".")
    p_sm.add_argument("--today", default=None, help="Optional YYYY-MM-DD date (default: today).")
    p_sm.add_argument("--target", default=None, help="Optional case-insensitive target substring filter.")
    p_sm.add_argument("--limit", type=int, default=None, help="Optional cap on `[ACTIVE]` targets displayed.")
    p_sm.add_argument("--json", action="store_true", dest="as_json", help="Emit machine-readable JSON output.")

    p_imp = sub.add_parser("impact", help="Show all Master SOPs mounting a shared unit.")
    p_imp.add_argument("workspace")
    p_imp.add_argument("unit_ref")
    p_imp.add_argument("--json", action="store_true", dest="as_json", help="Emit machine-readable JSON output.")

    p_g = sub.add_parser("graph", help="Render the workspace Master -> Unit graph as a Mermaid flowchart.")
    p_g.add_argument("workspace", nargs="?", default=".")

    p_bp = sub.add_parser("backprop", help="Insert a verified Field Note bullet into a registered unit's `## Field Notes` section.")
    p_bp.add_argument("workspace")
    p_bp.add_argument("unit_ref")
    p_bp.add_argument("--title", required=True)
    p_bp.add_argument("--note", required=True)
    p_bp.add_argument("--json", action="store_true", dest="as_json", help="Emit machine-readable JSON output.")

    p_san = sub.add_parser("sanitize", help="Lightweight pre-commit scan for local paths, common token prefixes, or private emails.")
    p_san.add_argument("path", nargs="?", default=".")
    p_san.add_argument("--allow-domain", action="append", default=[])
    p_san.add_argument("--json", action="store_true", dest="as_json", help="Emit machine-readable JSON output.")

    p_init = sub.add_parser("init-run", help="Initialize a new run.yaml instance from a Master SOP.")
    p_init.add_argument("master_sop")
    p_init.add_argument("--name", required=True)

    sub.add_parser("mcp", help="Run zero-dependency JSON-RPC 2.0 stdio MCP server exposing SOP.md tools.")

    args = parser.parse_args(argv)
    if args.command == "validate":
        return cmd_validate(args.path, as_json=args.as_json)
    if args.command == "validate-graph":
        return cmd_validate_graph(args.workspace, as_json=args.as_json)
    if args.command == "activate":
        return cmd_activate(args.workspace, args.query, args.unit, args.today, args.all_trails, as_json=args.as_json)
    if args.command == "trail":
        targs = args.trail_args
        if len(targs) == 3 and targs[0] in VALID_TRAIL_SYMBOLS:
            ws_arg, sym, tgt, note = ".", targs[0], targs[1], targs[2]
        elif len(targs) == 4:
            ws_arg, sym, tgt, note = targs[0], targs[1], targs[2], targs[3]
        else:
            msg = 'Usage: sop_cli.py trail [workspace_or_dir] <+|-|x|~|!> <target> "<note>"'
            if args.as_json:
                _emit_json({"ok": False, "error": msg})
            else:
                print(f"[ERROR] {msg}")
            return 1
        return cmd_trail(ws_arg, sym, tgt, note, args.date, args.until, args.req, args.local, as_json=args.as_json)
    if args.command == "smell":
        return cmd_smell(args.workspace, args.today, args.target, args.limit, as_json=args.as_json)
    if args.command == "impact":
        return cmd_impact(args.workspace, args.unit_ref, as_json=args.as_json)
    if args.command == "graph":
        return cmd_graph(args.workspace)
    if args.command == "backprop":
        return cmd_backprop(args.workspace, args.unit_ref, args.title, args.note, as_json=args.as_json)
    if args.command == "sanitize":
        return cmd_sanitize(args.path, args.allow_domain, as_json=args.as_json)
    if args.command == "init-run":
        return cmd_init_run(args.master_sop, args.name)
    if args.command == "mcp":
        return cmd_mcp()
    return 1


if __name__ == "__main__":
    sys.exit(main())
