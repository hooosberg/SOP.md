#!/usr/bin/env python3
"""
Backward-compatible entry point for SOP.md CLI & stdio MCP server.

Core protocol logic lives in `sop_md/core/`; external host adapters (CLI & MCP)
live in `sop_md/adapters/`. Keeping this thin shim preserves direct invocation via
`python3 scripts/sop_cli.py ...`, GitHub Actions (`action.yml`), and existing tests.

Licensed under the MIT License.
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[1])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from sop_md.adapters.cli import main  # noqa: E402
from sop_md.adapters.mcp_server import (  # noqa: E402, F401
    MCP_SERVER_INSTRUCTIONS,
    MCP_TOOLS_SPEC,
    _MCP_CLIENT_SUPPORTS_ROOTS,
    _MCP_PENDING_ROOTS_REQ_IDS,
    _MCP_ROOTS_REQ_SEQ,
    _MCP_SESSION_ROOTS,
    _MCP_STDOUT_MUTEX,
    _coerce_bool,
    _coerce_optional_int,
    _coerce_str_list,
    _emit_mcp_frame,
    _extract_mcp_roots,
    _maybe_build_mcp_roots_request,
    _mcp_invoke_tool,
    _normalize_mcp_workspace_arg,
    _reset_mcp_session_state,
    cmd_mcp,
    handle_mcp_request,
)
from sop_md.core import (  # noqa: E402, F401
    ACTIVATE_DEFAULT_ACTIVE_TRAIL_LIMIT,
    ACTIVE_RUN_STATUSES,
    CLI_VERSION,
    EMAIL_PATTERN,
    ID_PATTERN,
    LOCAL_PATH_PATTERNS,
    MAX_SOP_TEXT_BYTES,
    RFC2119_PATTERN,
    RUNS_ARCHIVE_DIRNAME,
    RUNS_STALE_HINT_THRESHOLD,
    SAFE_EMAIL_DOMAINS,
    SECRET_PATTERNS,
    SKIP_WALK_DIRS,
    TRAILS_HEADER,
    TRAILS_SOFT_CAP_LINES,
    TRAIL_DATE_PREFIX,
    TRAIL_REQ_PATTERN,
    VALID_GATES,
    VALID_RUN_STATUSES,
    VALID_RUN_UNIT_STATUSES,
    VALID_TRAIL_SYMBOLS,
    VALID_VERSIONS,
    _FALLBACK_ROOTS,
    _FILE_WRITE_MUTEX,
    _INTENT_STOPWORDS,
    _atomic_modify_file,
    _collect_unfinished_runs,
    _emit_json,
    _extract_intent_features,
    _find_nearest_standalone_sop,
    _find_sop_in_candidate,
    _has_non_url_hardcoded_env,
    _iter_safe_files,
    _safe_append_trail_line,
    _scope_trails_for_activation,
    _target_matches_pattern,
    _validate_run_file,
    check_compaction_hints,
    clear_fallback_roots,
    cmd_activate,
    cmd_backprop,
    cmd_graph,
    cmd_impact,
    cmd_init_run,
    cmd_sanitize,
    cmd_smell,
    cmd_trail,
    cmd_validate,
    cmd_validate_graph,
    collect_sop_files,
    compact_json_mode,
    evaluate_trails,
    extract_field_notes,
    find_nearest_workspace,
    get_fallback_roots,
    insert_field_note,
    is_compact_json_mode,
    lint_trails_file,
    load_workspace,
    normalize_unit_entry,
    parse_frontmatter,
    parse_iso_date_safe,
    parse_yaml_block,
    print_trails_summary,
    resolve_unit_ref,
    resolve_workspace_arg,
    resolve_workspace_with_source,
    safe_read_text,
    score_master_intent,
    serialize_trails_summary,
    set_compact_json_mode,
    set_fallback_roots,
    split_flow_items,
    split_yaml_key_value,
    strip_yaml_inline_comment,
    unquote_yaml_scalar,
)

if __name__ == "__main__":
    sys.exit(main())
