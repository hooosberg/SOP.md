"""Command-line interface (CLI) adapter for SOP.md."""

from __future__ import annotations

import argparse
from typing import List, Optional

from ..core.constants import CLI_VERSION, VALID_TRAIL_SYMBOLS, _emit_json
from ..core.engine import cmd_activate, cmd_backprop, cmd_graph, cmd_impact, cmd_init_run
from ..core.trails import cmd_smell, cmd_trail
from ..core.validator import cmd_sanitize, cmd_validate, cmd_validate_graph
from .mcp_server import cmd_mcp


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
