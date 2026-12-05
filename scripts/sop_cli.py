#!/usr/bin/env python3
"""
sop_cli.py — Domain-agnostic validator & sanitizer for the SOP.md specification (v0.1).

Requires ONLY Python 3.8+ standard library (zero external dependencies).

Commands:
  python3 scripts/sop_cli.py validate <path>
  python3 scripts/sop_cli.py sanitize <path>
  python3 scripts/sop_cli.py init-run <SOP.md> --name <slug>

Licensed under the Apache License 2.0.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple


RFC2119_PATTERN = re.compile(r"\b(MUST|MUST NOT|REQUIRED|SHALL|SHALL NOT|SHOULD|SHOULD NOT|MAY|NEVER)\b")
ID_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
VALID_GATES = {"auto", "checkpoint", "human_signoff"}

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

    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :])
    data: Dict[str, object] = {}
    current_list_key: Optional[str] = None
    multiline_key: Optional[str] = None
    multiline_buf: List[str] = []

    def flush_multiline() -> None:
        nonlocal multiline_key, multiline_buf
        if multiline_key is not None:
            data[multiline_key] = " ".join(s.strip() for s in multiline_buf if s.strip())
            multiline_key = None
            multiline_buf = []

    for raw in fm_lines:
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if multiline_key is not None:
            if indent >= 2:
                multiline_buf.append(stripped)
                continue
            flush_multiline()

        if indent >= 2 and stripped.startswith("- ") and current_list_key:
            val = stripped[2:].strip().strip("\"'").split("#", 1)[0].strip()
            lst = data.setdefault(current_list_key, [])
            if isinstance(lst, list):
                lst.append(val)
            continue

        if indent == 0 and ":" in stripped:
            current_list_key = None
            key, rest = stripped.split(":", 1)
            key, rest = key.strip(), rest.strip()
            if rest in ("", "|", ">", ">-", "|-"):
                if rest in (">", ">-", "|", "|-"):
                    multiline_key = key
                    multiline_buf = []
                else:
                    current_list_key = key
                    data[key] = []
            elif rest.startswith("[") and rest.endswith("]"):
                inner = rest[1:-1].strip()
                items = [x.strip().strip("\"'") for x in inner.split(",") if x.strip()] if inner else []
                data[key] = items
            else:
                if not (rest.startswith('"') or rest.startswith("'")):
                    rest = rest.split("#", 1)[0].strip()
                data[key] = rest.strip("\"'")

    flush_multiline()
    return data, body


def collect_sop_files(target: Path) -> List[Path]:
    if target.is_file():
        return [target]
    candidates: List[Path] = []
    for fp in sorted(target.rglob("*.md")):
        if "templates" in fp.parts:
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

    for sop_path in sop_files:
        rel = sop_path.relative_to(target if target.is_dir() else target.parent)
        fm, body = parse_frontmatter(sop_path.read_text(encoding="utf-8"))

        if fm is None:
            errors.append(f"{rel}: Missing YAML frontmatter (`--- ... ---`).")
            continue

        for req in ("sop_version", "id", "kind", "title", "gate"):
            if not fm.get(req):
                errors.append(f"{rel}: Missing required contract field `{req}`.")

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
                for u_rel in units:
                    if not (sop_path.parent / str(u_rel)).resolve().exists():
                        errors.append(f"{rel}: Broken Sub-SOP reference -> `{u_rel}`")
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


def cmd_sanitize(target_str: str, allow_domains: List[str]) -> int:
    target = Path(target_str).resolve()
    if not target.exists():
        print(f"[ERROR] Path not found: {target}")
        return 1

    allowed = set(SAFE_EMAIL_DOMAINS) | {d.lower() for d in allow_domains}
    text_exts = {".md", ".yaml", ".yml", ".json", ".cff", ".txt", ".py", ".sh", ".csv"}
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
    run_file = master_path.parent / "runs" / run_id / "run.yaml"
    if run_file.exists():
        print(f"[ERROR] Run state file already exists: {run_file}")
        return 1

    inputs = fm.get("inputs") if isinstance(fm.get("inputs"), list) else []
    outputs = fm.get("outputs") if isinstance(fm.get("outputs"), list) else []
    units = fm.get("units") if isinstance(fm.get("units"), list) else []
    now_iso = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    artifact_keys = list(dict.fromkeys([*inputs, *outputs]))
    art_lines = [f"  {k}: null" for k in artifact_keys] if artifact_keys else ["  {}"]

    unit_lines: List[str] = []
    for u in units:
        u_path = (master_path.parent / str(u)).resolve()
        u_gate = "auto"
        if u_path.exists():
            u_fm, _ = parse_frontmatter(u_path.read_text(encoding="utf-8"))
            if u_fm and u_fm.get("gate"):
                u_gate = str(u_fm["gate"])
        u_id = Path(str(u)).name.replace(".sop.md", "")
        unit_lines.append(f"  {u_id}:\n    status: pending\n    gate: {u_gate}\n    notes: \"\"")
    units_yaml = "\n".join(unit_lines) if unit_lines else "  {}"

    run_file.parent.mkdir(parents=True, exist_ok=True)
    run_file.write_text(
        f"# Shared State Bus (SOP.md v0.1)\n"
        f"sop_id: {fm.get('id', 'master')}\n"
        f"run_id: {run_id}\n"
        f"stage: 01_init\n"
        f"status: running\n"
        f'created_at: "{now_iso}"\n'
        f'updated_at: "{now_iso}"\n\n'
        f"artifacts:\n" + "\n".join(art_lines) + "\n\n"
        f"units:\n{units_yaml}\n\n"
        f"blockers: []\n",
        encoding="utf-8",
    )
    print(f"Initialized shared state bus: {run_file}")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="SOP.md Universal Information-Flow CLI (v0.1)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_val = sub.add_parser("validate", help="Validate SOP.md and *.sop.md contracts")
    p_val.add_argument("path", help="File or directory to validate")

    p_san = sub.add_parser("sanitize", help="Scan files for leaked local paths, secrets, or emails")
    p_san.add_argument("path", help="File or directory to scan")
    p_san.add_argument("--allow-domain", action="append", default=[], help="Allowed email domain")

    p_init = sub.add_parser("init-run", help="Initialize a stateful runs/<id>/run.yaml state bus")
    p_init.add_argument("master_sop", help="Path to Master SOP file")
    p_init.add_argument("--name", required=True, help="Short slug for this run")

    args = parser.parse_args(argv)
    if args.cmd == "validate":
        return cmd_validate(args.path)
    if args.cmd == "sanitize":
        return cmd_sanitize(args.path, args.allow_domain)
    if args.cmd == "init-run":
        return cmd_init_run(args.master_sop, args.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
