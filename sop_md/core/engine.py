"""Intent-driven SOP activation, scoped routing guardrails, impact/graph analysis, backprop, and run init."""

from __future__ import annotations

import datetime as dt
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from .constants import (
    ACTIVATE_DEFAULT_ACTIVE_TRAIL_LIMIT,
    ACTIVE_RUN_STATUSES,
    CLI_VERSION,
    FIELD_NOTES_HEADING_RE,
    RUNS_ARCHIVE_DIRNAME,
    _INTENT_STOPWORDS,
    _atomic_modify_file,
    _emit_json,
    parse_iso_date_safe,
    safe_read_text,
)
from .parser import extract_field_notes, normalize_unit_entry, parse_frontmatter, parse_yaml_block
from .trails import check_compaction_hints, evaluate_trails, lint_trails_file, print_trails_summary, serialize_trails_summary
from .workspace import find_nearest_workspace, load_workspace, resolve_unit_ref, resolve_workspace_arg, resolve_workspace_with_source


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
        cat_runs_dirs: List[Path] = list(ctx.get("runs_dirs", [runs_dir]))  # type: ignore[arg-type]
        if runs_dir not in cat_runs_dirs:
            cat_runs_dirs.append(runs_dir)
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

    # Check declared workspace + inherited parent runs_dirs without guessing parent directories
    candidate_runs_dirs: List[Path] = list(ctx.get("runs_dirs", [runs_dir]))  # type: ignore[arg-type]
    if runs_dir not in candidate_runs_dirs:
        candidate_runs_dirs.append(runs_dir)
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
            if FIELD_NOTES_HEADING_RE.match(ln):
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
    ws_dir: Path = ctx["ws_dir"]  # type: ignore[assignment]
    is_registered = False
    norm_ref = unit_ref if unit_ref.startswith("sop://") else f"sop://{unit_ref}"
    upath = registry.get(norm_ref)
    if upath and upath.is_file():
        is_registered = True
    elif not unit_ref.startswith("sop://"):
        # Level-0 / local unit fallback (strictly confined inside workspace directory)
        cand = (ws_dir / unit_ref).resolve()
        try:
            cand.relative_to(ws_dir.resolve())
            within_ws = True
        except ValueError:
            within_ws = False
        if within_ws and cand.is_file() and (cand.name == "SOP.md" or cand.name.endswith(".sop.md")):
            upath = cand
            norm_ref = str(cand.relative_to(ws_dir.resolve()))
    if not upath or not upath.is_file():
        avail = sorted(registry.keys())
        hint = f" Available units: {avail}" if avail else " Pass a registered `sop://...` ref or a local `SOP.md` / `*.sop.md` path."
        return fail(f"Unit not found: `{unit_ref}`.{hint}")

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
    return cmd_impact(str(ws_path), norm_ref) if is_registered else 0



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
    ]
    seen_art: Set[str] = set()
    ordered_arts: List[str] = []
    for art in list(inputs) + list(outputs):
        a = str(art)
        if a not in seen_art:
            seen_art.add(a)
            ordered_arts.append(a)
    if ordered_arts:
        lines.append("artifacts:")
        for a in ordered_arts:
            lines.append(f"  {a}: null")
    else:
        lines.append("artifacts: {}")

    lines.append("")
    if units:
        lines.append("units:")
        seen_uids: Dict[str, int] = {}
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
            seen_uids[uid] = seen_uids.get(uid, 0) + 1
            unique_uid = uid if seen_uids[uid] == 1 else f"{uid}__{seen_uids[uid]}"
            lines.append(f"  {unique_uid}:")
            lines.append("    status: pending")
            lines.append(f"    gate: {ugate}")
            lines.append('    notes: ""')
    else:
        lines.append("units: {}")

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

