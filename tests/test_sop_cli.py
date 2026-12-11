#!/usr/bin/env python3
"""
Zero-dependency conformance & monkey/fuzz test suite for `sop_md`.

Run with:
  python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import contextlib
import datetime as dt
import io
import json
import os
import random
import string
import subprocess
import sys
import tempfile
import threading
import types
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import sop_md  # noqa: E402
from sop_md import cli as _sop_cli_mod  # noqa: E402
from sop_md import core as _sop_core_mod  # noqa: E402
from sop_md import mcp as _sop_mcp_mod  # noqa: E402

_ns = {k: getattr(_sop_core_mod, k) for k in dir(_sop_core_mod) if not k.startswith("__")}
_ns.update({k: getattr(_sop_mcp_mod, k) for k in dir(_sop_mcp_mod) if not k.startswith("__")})
_ns["main"] = _sop_cli_mod.main
sop_cli = types.SimpleNamespace(**_ns)


def _repo_python_env(strip_sop_workspace: bool = False) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not (strip_sop_workspace and k == "SOP_WORKSPACE")}
    prev = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{REPO_ROOT}{os.pathsep}{prev}" if prev else str(REPO_ROOT)
    return env


def run_cli(*args: str, cwd: Path | None = None) -> tuple[int, str]:
    buf = io.StringIO()
    prev_cwd = Path.cwd()
    try:
        if cwd is not None:
            os.chdir(cwd)
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            rc = sop_cli.main(list(args))
    except SystemExit as exc:
        rc = int(exc.code) if isinstance(exc.code, int) else 1
    finally:
        if cwd is not None:
            os.chdir(prev_cwd)
    return rc, buf.getvalue()


class TestYamlSubsetAndFrontmatter(unittest.TestCase):
    def test_utf8_bom_tabs_quotes_and_inline_comments(self) -> None:
        raw = (
            "\ufeff---\r\n"
            'sop_version: "0.3" # inline comment after quote\r\n'
            "id: release-check\r\n"
            "kind: sub\r\n"
            'title: "Stage 1: Preflight # NotAComment" # trailing comment\r\n'
            "gate: human_signoff\r\n"
            'inputs: ["bundle_a, bundle_b", "manifest:v2"] # comment after flow list\r\n'
            "outputs: []\r\n"
            "summary: |\r\n"
            "\tLine 1 inside tab-indented block\r\n"
            "\t# Heading inside block must NOT be stripped\r\n"
            "...\r\n"
            "Body MUST stay intact.\n"
        )
        fm, body = sop_cli.parse_frontmatter(raw)
        self.assertIsNotNone(fm)
        assert fm is not None
        self.assertEqual(fm["sop_version"], "0.3")
        self.assertEqual(fm["title"], "Stage 1: Preflight # NotAComment")
        self.assertEqual(fm["inputs"], ["bundle_a, bundle_b", "manifest:v2"])
        self.assertEqual(fm["outputs"], [])
        self.assertIn("# Heading inside block must NOT be stripped", str(fm["summary"]))
        self.assertIn("Body MUST stay intact.", body)

    def test_units_flow_and_multiline_bind(self) -> None:
        raw = (
            "units:\n"
            "  - sop://shared/guardrail # simple item\n"
            "  - use: units/step-a.sop.md\n"
            '    bind: { child_in: "parent_out" } # inline bind\n'
            "  - use: units/step-b.sop.md\n"
            "    bind:\n"
            "      slot_x: upstream_x # comment\n"
        )
        parsed = sop_cli.parse_yaml_block(raw)
        units = parsed["units"]
        self.assertEqual(len(units), 3)
        self.assertEqual(units[0], {"use": "sop://shared/guardrail", "bind": {}})
        self.assertEqual(units[1], {"use": "units/step-a.sop.md", "bind": {"child_in": "parent_out"}})
        self.assertEqual(units[2], {"use": "units/step-b.sop.md", "bind": {"slot_x": "upstream_x"}})


class TestThinAnchorInheritanceAndCeremonyPruning(unittest.TestCase):
    def test_thin_anchor_inherits_masters_mounts_and_writes_hub_trails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            hub = root / "hub"
            child = root / "ops" / "nested" / "work"
            (hub / "shared").mkdir(parents=True)
            (hub / "masters").mkdir(parents=True)
            (root / "assets").mkdir(parents=True)
            child.mkdir(parents=True)

            # Guardrail Sub-SOP WITHOUT ceremonial inputs/outputs
            (hub / "shared" / "guard.sop.md").write_text(
                "---\n"
                'sop_version: "0.3"\n'
                "id: global-guard\n"
                "kind: sub\n"
                'title: "Cross-Cutting Guardrail"\n'
                "gate: auto\n"
                "---\n"
                "Operators MUST verify checksums under `@assets/bin`.\n\n"
                "## Field Notes\n"
                "- [verified: 2026-12] **Seed**: Initial note.\n\n"
                "## References\n"
                "- Keep trailing section intact.\n",
                encoding="utf-8",
            )

            # Single-session Master SOP WITHOUT ceremonial state_file
            (hub / "masters" / "deploy.sop.md").write_text(
                "---\n"
                'sop_version: "0.3"\n'
                "id: quick-deploy\n"
                "kind: master\n"
                'title: "Quick Single-Session Deploy"\n'
                "gate: human_signoff\n"
                "triggers: [deploy release, 发布部署]\n"
                "units:\n"
                "  - sop://global/guard\n"
                "---\n"
                "Run preflight in `@assets`.\n",
                encoding="utf-8",
            )

            # Hub workspace + initial trails.log
            (hub / "sop-workspace.yaml").write_text(
                'workspace_version: "0.3"\n'
                'name: "central-hub"\n'
                "env:\n"
                '  org_domain: "example.org"\n'
                "mounts:\n"
                '  assets: "../assets"\n'
                "registry:\n"
                '  global/guard: "shared/guard.sop.md"\n'
                "masters:\n"
                '  - "masters/deploy.sop.md"\n',
                encoding="utf-8",
            )
            (hub / "trails.log").write_text(
                sop_cli.TRAILS_HEADER + "2026-12-05 | + | edge-eu | Healthy baseline\n",
                encoding="utf-8",
            )

            # 4-line Thin Anchor using scalar `extends:` in sibling `ops/`
            (root / "ops" / "sop-workspace.yaml").write_text(
                'workspace_version: "0.3"\n'
                'name: "ops-thin-anchor"\n'
                'extends: "../hub/sop-workspace.yaml"\n',
                encoding="utf-8",
            )

            # 1. Validate contracts directly
            rc_val, out_val = run_cli("validate", str(hub))
            self.assertEqual(rc_val, 0, out_val)

            # 2. Auto-discover upward from `ops/nested/work` with zero workspace arg!
            rc_vg, out_vg = run_cli("validate-graph", cwd=child)
            self.assertEqual(rc_vg, 0, out_vg)
            self.assertIn("1 masters, 1 registered nodes, 1 mounts", out_vg)

            # 3. Activate inherited Master SOP from deep child directory
            rc_act, out_act = run_cli("activate", "--query", "准备发布部署", cwd=child)
            self.assertEqual(rc_act, 0, out_act)
            self.assertIn("quick-deploy", out_act)
            self.assertIn("@assets=", out_act)

            # 4. 3-arg `trail` from Thin Anchor writes back to central hub trails.log (no orphan file)
            rc_tr, out_tr = run_cli("trail", "~", "edge-us", "Rate limited", "--date", "2026-12-06", "--until", "2026-12-10", cwd=child)
            self.assertEqual(rc_tr, 0, out_tr)
            self.assertFalse((root / "ops" / "trails.log").exists())
            self.assertIn("edge-us", (hub / "trails.log").read_text(encoding="utf-8"))

            # 5. `backprop` inserts inside `## Field Notes` (BEFORE `## References`), not blind EOF!
            rc_bp, out_bp = run_cli(
                "backprop",
                str(root / "ops"),
                "global/guard",
                "--title",
                "MidSectionInsert",
                "--note",
                "Must appear inside Field Notes section.",
            )
            self.assertEqual(rc_bp, 0, out_bp)
            _, updated_body = sop_cli.parse_frontmatter((hub / "shared" / "guard.sop.md").read_text(encoding="utf-8"))
            extracted = sop_cli.extract_field_notes(updated_body)
            self.assertEqual(len(extracted), 2)
            self.assertTrue(any("MidSectionInsert" in n for n in extracted))

    def test_broken_extends_reports_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "sop-workspace.yaml"
            ws.write_text(
                'workspace_version: "0.3"\n'
                'name: "broken-child"\n'
                'extends: ["../nonexistent/sop-workspace.yaml"]\n',
                encoding="utf-8",
            )
            rc, out = run_cli("validate-graph", str(ws))
            self.assertEqual(rc, 1, out)
            self.assertIn("extends missing target", out)


class TestRoutingChronologyAndEdgeCases(unittest.TestCase):
    def test_same_day_transitions_and_early_cooldown_recovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tf = Path(tmp) / "trails.log"
            tf.write_text(
                # Target A: inhibited in morning, recovered `+` later same day -> must be ACTIVE
                "2026-12-07 | x | endpoint-recover-same-day | Locked in morning\n"
                "2026-12-07 | + | endpoint-recover-same-day | Re-verified and unlocked in afternoon\n"
                # Target B: `+` in morning, `x` later same day -> must be INHIBITED
                "2026-12-07 | + | endpoint-lock-same-day | Verified healthy in morning\n"
                "2026-12-07 | x | endpoint-lock-same-day | Compliance lock applied at noon\n"
                # Target C: `~` cooldown until 12-20 with req, then verified `+` on 12-07 -> must clear cooldown & req!
                "2026-12-05 | ~ | endpoint-early-unblock | Wait until:2026-12-20 req:bind_oauth\n"
                "2026-12-07 | + | endpoint-early-unblock | Bound OAuth early and verified live\n"
                # Target D: `+` yesterday, `!` transient gateway blip today -> must flag `! incident`
                "2026-12-06 | + | endpoint-gateway-blip | Normal sync\n"
                "2026-12-07 | ! | endpoint-gateway-blip | 502 gateway timeout\n",
                encoding="utf-8",
            )
            summary = sop_cli.evaluate_trails([tf], dt.date(2026, 12, 7))
            active_map = {t: tag for t, _, tag, _ in summary["active"]}
            inhib_map = {t: tag for t, _, tag, _ in summary["inhibited"]}
            cool_map = {t: tag for t, _, tag, _ in summary["cooling"]}
            req_map = {t: tag for t, _, tag, _ in summary["check_req"]}

            self.assertIn("endpoint-recover-same-day", active_map)
            self.assertNotIn("endpoint-recover-same-day", inhib_map)

            self.assertIn("endpoint-lock-same-day", inhib_map)
            self.assertNotIn("endpoint-lock-same-day", active_map)

            self.assertIn("endpoint-early-unblock", active_map)
            self.assertNotIn("endpoint-early-unblock", cool_map)
            self.assertNotIn("endpoint-early-unblock", req_map)

            self.assertIn("! incident", active_map["endpoint-gateway-blip"])

    def test_out_of_order_cross_file_trails_chronological_replay(self) -> None:
        """Older `x` in a child file read AFTER a newer `+` in a parent file must NOT trap target in negative friction."""
        with tempfile.TemporaryDirectory() as tmp:
            parent_tf = Path(tmp) / "parent_trails.log"
            child_tf = Path(tmp) / "child_trails.log"
            parent_tf.write_text("2026-12-07 | + | mirror-eu | Re-verified healthy in hub\n", encoding="utf-8")
            child_tf.write_text("2026-12-04 | x | mirror-eu | Old lock recorded in child log\n", encoding="utf-8")

            summary = sop_cli.evaluate_trails([parent_tf, child_tf], dt.date(2026, 12, 7))
            active_targets = [t for t, _, _, _ in summary["active"]]
            inhib_targets = [t for t, _, _, _ in summary["inhibited"]]
            self.assertIn("mirror-eu", active_targets)
            self.assertNotIn("mirror-eu", inhib_targets)

    def test_invalid_calendar_dates_never_crash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "sop-workspace.yaml"
            tf = Path(tmp) / "trails.log"
            ws.write_text('workspace_version: "0.3"\nname: "dt"\nmasters: []\n', encoding="utf-8")
            tf.write_text(
                "2026-02-30 | + | bad-feb | Impossible calendar day\n"
                "2026-12-05 | ~ | bad-until | Cooldown until:2026-99-99\n",
                encoding="utf-8",
            )
            rc_sm, out_sm = run_cli("smell", str(ws), "--today", "2026-12-07")
            self.assertEqual(rc_sm, 0, out_sm)
            self.assertIn("Trail Format Lint", out_sm)
            self.assertIn("2026-02-30", out_sm)
            self.assertIn("until:2026-99-99", out_sm)

            # Bad CLI --today / --until rejected cleanly with exit code 1 (no traceback)
            rc_bad_today, out_bad_today = run_cli("smell", str(ws), "--today", "not-a-date")
            self.assertEqual(rc_bad_today, 1)
            self.assertIn("[ERROR]", out_bad_today)

            rc_bad_until, out_bad_until = run_cli(
                "trail", str(ws), "~", "ok-slug", "note", "--until", "2026-02-29"
            )
            self.assertEqual(rc_bad_until, 1)
            self.assertIn("[ERROR]", out_bad_until)


class TestMonkeyFuzzChaos(unittest.TestCase):
    """Deterministic seeded Monkey Testing across YAML parser, trails evaluator, CLI args, and corrupted files."""

    def test_monkey_fuzz_yaml_and_frontmatter_500_rounds(self) -> None:
        rng = random.Random(20261207)
        alphabet = string.ascii_letters + string.digits + " :#\"'[],{}|-_/\t\r\n\\@~!=<>💣中文"
        for _ in range(500):
            length = rng.randint(0, 600)
            blob = "".join(rng.choice(alphabet) for _ in range(length))
            # Must NEVER raise any exception
            parsed = sop_cli.parse_yaml_block(blob)
            self.assertIsInstance(parsed, dict)
            fm, body = sop_cli.parse_frontmatter("---\n" + blob + "\n---\n" + blob)
            self.assertIsInstance(fm, dict)
            self.assertIsInstance(body, str)

    def test_monkey_fuzz_trails_log_500_lines_and_corrupted_bytes(self) -> None:
        rng = random.Random(424242)
        tokens = ["+", "-", "x", "~", "!", "??", "", "|", "target:foo", "chan a", "chan-1", "chan-2", "until:2026-02-30", "until:2026-12-31", "req:a>=1", "2026-12-07", "9999-99-99", "\x00", "🔥"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "sop-workspace.yaml"
            ws.write_text('workspace_version: "0.3"\nname: "fuzz-ws"\nmasters: []\n', encoding="utf-8")
            tf = root / "trails.log"
            lines = []
            for _ in range(500):
                k = rng.randint(0, 7)
                lines.append(" ".join(rng.choice(tokens) for _ in range(k)))
            tf.write_text("\n".join(lines), encoding="utf-8")

            rc, out = run_cli("smell", str(root), "--today", "2026-12-07")
            self.assertEqual(rc, 0, out)

            # Now overwrite trails.log and a .sop.md with raw non-UTF8 binary bytes (0xff 0xfe 0x80)
            tf.write_bytes(b"\xff\xfe\x80\x81invalid-utf8\n")
            bad_sop = root / "corrupt.sop.md"
            bad_sop.write_bytes(b"---\n\xff\xfe\x80\n---\n")

            rc_sm_bin, _ = run_cli("smell", str(root))
            self.assertEqual(rc_sm_bin, 0)

            rc_val_bin, out_val_bin = run_cli("validate", str(root))
            self.assertEqual(rc_val_bin, 1)
            self.assertIn("Invalid UTF-8", out_val_bin)

    def test_monkey_cycles_and_sanitize_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws_a = root / "a" / "sop-workspace.yaml"
            ws_b = root / "b" / "sop-workspace.yaml"
            ws_a.parent.mkdir()
            ws_b.parent.mkdir()
            ws_a.write_text('workspace_version: "0.3"\nname: "a"\nextends: "../b"\n', encoding="utf-8")
            ws_b.write_text('workspace_version: "0.3"\nname: "b"\nextends: ["../a/sop-workspace.yaml"]\n', encoding="utf-8")

            rc_cyc, out_cyc = run_cli("validate-graph", str(ws_a))
            self.assertEqual(rc_cyc, 1, out_cyc)
            self.assertIn("[CYCLE]", out_cyc)

            # Dynamic leak strings so this test file itself stays 100% clean under `sanitize`
            leak_file = root / "leak.md"
            fake_path = "/" + "Users" + "/realperson/secret.txt"
            fake_key = "sk-" + ("A9z_" * 7)
            leak_file.write_text(f"Path {fake_path} and key {fake_key}\n", encoding="utf-8")
            rc_san, out_san = run_cli("sanitize", str(leak_file))
            self.assertEqual(rc_san, 1)
            self.assertIn("[LEAK RISK]", out_san)

    def test_monkey_random_state_machine_invariants_300_histories(self) -> None:
        """Property-based monkey test: generate 300 random +/-/x/~/! histories and verify routing invariants."""
        rng = random.Random(987654)
        symbols = ["+", "-", "x", "~", "!"]
        today = dt.date(2026, 12, 31)
        with tempfile.TemporaryDirectory() as tmp:
            tf = Path(tmp) / "trails.log"
            for case_idx in range(300):
                n_events = rng.randint(1, 25)
                day_cursor = dt.date(2026, 6, 1)
                lines = []
                events = []
                for _ in range(n_events):
                    # Allow same-day (delta=0) and multi-day jumps
                    day_cursor += dt.timedelta(days=rng.choice([0, 0, 1, 3, 15]))
                    if day_cursor > today:
                        day_cursor = today
                    sym = rng.choice(symbols)
                    note = "monkey event"
                    cd_until = None
                    if sym == "~":
                        cd_until = day_cursor + dt.timedelta(days=rng.randint(-5, 40))
                        note += f" until:{cd_until.isoformat()}"
                    lines.append(f"{day_cursor.isoformat()} | {sym} | tgt | {note}")
                    events.append((day_cursor, sym, cd_until))

                tf.write_text("\n".join(lines) + "\n", encoding="utf-8")
                res = sop_cli.evaluate_trails([tf], today)
                buckets = [k for k, v in res.items() if v]
                # Invariant 1: single target appears in AT MOST ONE bucket (strict partition)
                self.assertEqual(len(buckets), 1, f"Case {case_idx}: target split across {buckets}")
                total_entries = sum(len(v) for v in res.values())
                self.assertEqual(total_entries, 1)

                # Invariant 2: if the very last event is `x`, target MUST be in `inhibited`
                if events[-1][1] == "x":
                    self.assertEqual(buckets[0], "inhibited", f"Case {case_idx}: final `x` not inhibited")

                # Invariant 3: if an `x` was immediately followed by `+` as the final event on `today`, target MUST NOT be HARD INHIBITED
                if len(events) >= 2 and events[-2][1] == "x" and events[-1] == (today, "+", None):
                    tag = res[buckets[0]][0][2]
                    self.assertNotIn("INHIBIT", tag)

    def test_monkey_filesystem_traps_zero_byte_dirs_and_no_trailing_newline(self) -> None:
        """Filesystem monkey traps: directory named *.sop.md, 0-byte SOP, trails.log missing trailing newline."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Trap 1: directory ending in `.sop.md`
            (root / "imposter.sop.md").mkdir()
            # Trap 2: 0-byte empty SOP.md
            (root / "SOP.md").write_text("", encoding="utf-8")
            rc_v, out_v = run_cli("validate", str(root))
            self.assertEqual(rc_v, 1)
            self.assertIn("Missing YAML frontmatter", out_v)

            # Trap 3: trails.log without trailing newline + multiline pipe-laden note in `trail`
            ws = root / "sop-workspace.yaml"
            ws.write_text('workspace_version: "0.3"\nname: "trap-ws"\nmasters: []\n', encoding="utf-8")
            tf = root / "trails.log"
            tf.write_bytes(b"2026-12-01 | + | no-newline | Missing newline at EOF")  # NO \n!

            rc_t, _ = run_cli("trail", str(root), "+", "pipe-note", "Line1 | Line2\nLine3 | Line4", "--date", "2026-12-07")
            self.assertEqual(rc_t, 0)
            lint_issues = sop_cli.lint_trails_file(tf)
            self.assertEqual(lint_issues, [], f"Atomic trail write produced lint drift: {lint_issues}")


class TestMachineInterfacesJsonMcpAndHooks(unittest.TestCase):
    def test_init_run_roundtrip_and_run_yaml_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "units").mkdir()
            (root / "units" / "step-a.sop.md").write_text(
                '---\nsop_version: "0.3"\nid: step-a\nkind: sub\ntitle: "Step A"\ngate: human_signoff\n---\n'
                "MUST verify step A.\n\n## Field Notes\n- [verified: 2026-12] Note.\n",
                encoding="utf-8",
            )
            master = root / "SOP.md"
            master.write_text(
                '---\nsop_version: "0.3"\nid: demo-flow\nkind: master\ntitle: "Demo Flow"\ngate: human_signoff\n'
                'triggers: [demo]\nunits:\n  - units/step-a.sop.md\n---\nRun step A.\n',
                encoding="utf-8",
            )
            ws = root / "sop-workspace.yaml"
            ws.write_text('workspace_version: "0.3"\nname: "rt"\nmasters:\n  - "SOP.md"\n', encoding="utf-8")

            rc_init, _ = run_cli("init-run", str(master), "--name", "batch-1")
            self.assertEqual(rc_init, 0)
            run_files = list((root / "runs").rglob("run.yaml"))
            self.assertEqual(len(run_files), 1)
            parsed = sop_cli.parse_yaml_block(run_files[0].read_text(encoding="utf-8"))
            self.assertIsInstance(parsed.get("units"), dict)
            self.assertEqual(parsed["units"]["step-a"]["status"], "pending")  # type: ignore[index]
            self.assertEqual(parsed["units"]["step-a"]["gate"], "human_signoff")  # type: ignore[index]

            # Valid run.yaml passes validate-graph
            rc_vg_ok, _ = run_cli("validate-graph", str(ws))
            self.assertEqual(rc_vg_ok, 0)

            # Corrupt run.yaml status must fail validate-graph
            run_files[0].write_text("sop_id: demo-flow\nrun_id: r1\nstage: s1\nstatus: bogus_state\n", encoding="utf-8")
            rc_vg_bad, out_vg_bad = run_cli("validate-graph", str(ws), "--json")
            self.assertEqual(rc_vg_bad, 1)
            payload = json.loads(out_vg_bad)
            self.assertFalse(payload["ok"])
            self.assertTrue(any("[RUN]" in e for e in payload["errors"]))

    def test_json_output_all_core_commands(self) -> None:
        ws = REPO_ROOT / "examples" / "multi-project-network" / "sop-workspace.yaml"
        for cmd in (
            ("validate", str(REPO_ROOT / "examples"), "--json"),
            ("validate-graph", str(ws), "--json"),
            ("activate", str(ws), "--query", "software release", "--today", "2026-12-05", "--json"),
            ("smell", str(ws), "--today", "2026-12-05", "--json"),
            ("impact", str(ws), "shared/privacy-sanitize", "--json"),
            ("sanitize", str(REPO_ROOT / "examples"), "--json"),
        ):
            rc, out = run_cli(*cmd)
            self.assertEqual(rc, 0, f"Command {cmd} failed: {out}")
            data = json.loads(out)
            self.assertTrue(data["ok"], f"Command {cmd} returned ok=False: {data}")

    def test_mcp_stdio_server_protocol_lifecycle(self) -> None:
        ws = str(REPO_ROOT / "examples" / "multi-project-network" / "sop-workspace.yaml")
        requests = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "ping"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/list"},
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {"name": "sop_smell", "arguments": {"workspace": ws, "today": "2026-12-05"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {"name": "sop_activate", "arguments": {"workspace": ws, "query": "software release", "today": "2026-12-05"}},
            },
            {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "unknown_tool", "arguments": {}}},
            {"jsonrpc": "2.0", "id": 7, "method": "unknown/method"},
        ]
        stdin_payload = "\n".join(json.dumps(r) for r in requests) + "\n"
        proc = subprocess.run(
            [sys.executable, "-m", "sop_md", "mcp"],
            input=stdin_payload,
            env=_repo_python_env(),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        responses = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
        by_id = {r["id"]: r for r in responses}
        self.assertEqual(by_id[1]["result"]["serverInfo"]["name"], "sop-md")
        self.assertIn("sop_activate", by_id[1]["result"].get("instructions", ""))
        self.assertEqual(by_id[2]["result"], {})
        tool_names = {t["name"] for t in by_id[3]["result"]["tools"]}
        self.assertEqual(
            tool_names,
            {
                "sop_activate",
                "sop_smell",
                "sop_trail",
                "sop_backprop",
                "sop_validate_graph",
                "sop_init_run",
                "sop_update_run",
            },
        )
        self.assertFalse(by_id[4]["result"]["isError"])
        smell_json = json.loads(by_id[4]["result"]["content"][0]["text"])
        self.assertTrue(smell_json["ok"])
        self.assertFalse(by_id[5]["result"]["isError"])
        act_json = json.loads(by_id[5]["result"]["content"][0]["text"])
        self.assertEqual(act_json["master"]["id"], "network-software-release")
        self.assertEqual(by_id[6]["error"]["code"], -32602)
        self.assertEqual(by_id[7]["error"]["code"], -32601)

    def test_claude_code_hook_blocks_inhibited_and_allows_healthy(self) -> None:
        hook_script = REPO_ROOT / "integrations" / "claude-code" / "check_routing_gate.py"
        ws_dir = str(REPO_ROOT / "examples" / "multi-project-network")
        blocked_req = json.dumps({"cwd": ws_dir, "tool_name": "Bash", "tool_input": {"command": "curl https://endpoint-legacy-forum/post"}})
        p_block = subprocess.run([sys.executable, str(hook_script)], input=blocked_req, capture_output=True, text=True, check=False)
        self.assertEqual(p_block.returncode, 2, p_block.stderr)
        self.assertIn("endpoint-legacy-forum", p_block.stderr)

        ok_req = json.dumps({"cwd": ws_dir, "tool_name": "Bash", "tool_input": {"command": "curl https://endpoint-primary-cdn/upload"}})
        p_ok = subprocess.run([sys.executable, str(hook_script)], input=ok_req, capture_output=True, text=True, check=False)
        self.assertEqual(p_ok.returncode, 0, p_ok.stderr)


class TestV036RobustnessConcurrencyAndMcpChaos(unittest.TestCase):
    def test_yaml_colon_keys_and_sop_uris(self) -> None:
        raw = (
            'workspace_version: "0.3"\n'
            "registry:\n"
            '  sop://global/guard: "shared/guard.sop.md"\n'
            '  "stage:01:preflight": "units/preflight.sop.md"\n'
            "also_touches:\n"
            "targets:\n"
        )
        parsed = sop_cli.parse_yaml_block(raw)
        reg = parsed["registry"]
        self.assertIsInstance(reg, dict)
        self.assertEqual(reg["sop://global/guard"], "shared/guard.sop.md")  # type: ignore[index]
        self.assertEqual(reg["stage:01:preflight"], "units/preflight.sop.md")  # type: ignore[index]
        self.assertEqual(parsed["also_touches"], [])
        self.assertEqual(parsed["targets"], [])

    def test_hybrid_intent_matching_and_self_healing_miss_catalog(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "u.sop.md").write_text(
                '---\nsop_version: "0.3"\nid: u1\nkind: sub\ntitle: "Unit"\ngate: auto\n---\nMUST pass.\n\n## Field Notes\n- ok\n',
                encoding="utf-8",
            )
            (root / "m_store.sop.md").write_text(
                '---\nsop_version: "0.3"\nid: store-release-audit\nkind: master\n'
                'title: "移动应用商店上架合规与版本审核流程"\ngate: human_signoff\n'
                'triggers: ["store review", "mobile submission", "应用提审"]\nunits: [u.sop.md]\n---\nBody.\n',
                encoding="utf-8",
            )
            (root / "m_db.sop.md").write_text(
                '---\nsop_version: "0.3"\nid: db-schema-migration\nkind: master\n'
                'title: "生产数据库无损迁移与回滚"\ngate: human_signoff\n'
                'triggers: ["db migration", "alembic upgrade", "数据库变更"]\nunits: [u.sop.md]\n---\nBody.\n',
                encoding="utf-8",
            )
            (root / "sop-workspace.yaml").write_text(
                'workspace_version: "0.3"\nname: "intent"\nmasters:\n  - m_store.sop.md\n  - m_db.sop.md\n',
                encoding="utf-8",
            )

            for q, expected in (
                ("check store comments before mobile update", "store-release-audit"),
                ("帮我检查应用商店上架的版本审核问题", "store-release-audit"),
                ("execute production db schema upgrade", "db-schema-migration"),
                ("准备线上数据库无损结构迁移", "db-schema-migration"),
            ):
                rc, js = sop_cli._mcp_invoke_tool("sop_activate", {"workspace": str(root), "query": q})
                self.assertEqual(rc, 0, q)
                self.assertEqual(json.loads(js)["master"]["id"], expected)

            # Unmatched query or `*` catalog probe returns `available_masters` for zero-turn self-healing
            rc_miss, js_miss = sop_cli._mcp_invoke_tool("sop_activate", {"workspace": str(root), "query": "quantum gravity"})
            self.assertEqual(rc_miss, 1)
            miss_payload = json.loads(js_miss)
            self.assertEqual({m["id"] for m in miss_payload["available_masters"]}, {"store-release-audit", "db-schema-migration"})

    def test_scoped_routing_bounds_large_hub_payloads_without_short_slug_false_positives(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "u.sop.md").write_text(
                '---\nsop_version: "0.3"\nid: u1\nkind: sub\ntitle: "Unit"\ngate: auto\n---\nMUST verify technology stack.\n\n## Field Notes\n- ok\n',
                encoding="utf-8",
            )
            (root / "m.sop.md").write_text(
                '---\nsop_version: "0.3"\nid: local-compile\nkind: master\ntitle: "Local Technology Compile"\ngate: auto\n'
                'triggers: [compile]\nunits: [u.sop.md]\n---\nBuild local binary with modern technology.\n',
                encoding="utf-8",
            )
            (root / "sop-workspace.yaml").write_text(
                'workspace_version: "0.3"\nname: "hub"\nmasters:\n  - m.sop.md\n',
                encoding="utf-8",
            )
            # 12 unrelated targets including short slug `hn` (must NOT false-match inside "technology"!)
            lines = ["2026-12-07 | x | hn | Hard inhibited short slug"] + [
                f"2026-12-07 | + | chan-{i} | Verbose unrelated channel note {i}" for i in range(11)
            ]
            (root / "trails.log").write_text("\n".join(lines) + "\n", encoding="utf-8")

            rc, js = sop_cli._mcp_invoke_tool("sop_activate", {"workspace": str(root), "query": "compile", "today": "2026-12-07"})
            self.assertEqual(rc, 0)
            data = json.loads(js)
            self.assertEqual(data["routing_scope"], "relevant")
            self.assertEqual(data["routing"]["active"], [])
            self.assertEqual(data["routing"]["inhibited"], [])
            # Yet hard-inhibited `hn` is still preserved in compact `routing_guardrails`!
            self.assertIn("hn", data["routing_guardrails"]["inhibited_targets"])

            # `all_trails=True` expands everything
            _, js_all = sop_cli._mcp_invoke_tool(
                "sop_activate", {"workspace": str(root), "query": "compile", "today": "2026-12-07", "all_trails": True}
            )
            data_all = json.loads(js_all)
            self.assertEqual(data_all["routing_scope"], "all")
            self.assertEqual(len(data_all["routing"]["inhibited"]), 1)

    def test_level0_standalone_sop_md_zero_workspace_yaml(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "units").mkdir()
            (root / "units" / "step.sop.md").write_text(
                '---\nsop_version: "0.3"\nid: step\nkind: sub\ntitle: "Step"\ngate: auto\n---\nMUST check.\n\n## Field Notes\n- ok\n',
                encoding="utf-8",
            )
            (root / "SOP.md").write_text(
                '---\nsop_version: "0.3"\nid: standalone-flow\nkind: master\ntitle: "Standalone Flow"\ngate: auto\n'
                'triggers: [standalone]\nunits: [units/step.sop.md]\n---\nRun standalone.\n',
                encoding="utf-8",
            )
            rc_act, js_act = sop_cli._mcp_invoke_tool("sop_activate", {"workspace": str(root), "query": "standalone"})
            self.assertEqual(rc_act, 0)
            self.assertEqual(json.loads(js_act)["master"]["id"], "standalone-flow")

            rc_tr, _ = sop_cli._mcp_invoke_tool(
                "sop_trail", {"workspace": str(root), "symbol": "+", "target": "edge-a", "note": "Healthy", "date": "2026-12-07"}
            )
            self.assertEqual(rc_tr, 0)
            self.assertTrue((root / "trails.log").is_file())

    def test_16_thread_barrier_concurrent_trail_and_backprop_dedup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ufile = root / "shared.sop.md"
            ufile.write_text(
                '---\nsop_version: "0.3"\nid: sh\nkind: sub\ntitle: "Shared"\ngate: auto\n---\nMUST lock.\n\n## Field Notes\n',
                encoding="utf-8",
            )
            ws = root / "sop-workspace.yaml"
            ws.write_text(
                'workspace_version: "0.3"\nname: "race"\nregistry:\n  global/sh: "shared.sop.md"\nmasters: []\n',
                encoding="utf-8",
            )
            barrier = threading.Barrier(16)
            errs: list[tuple[int, object]] = []

            def worker(idx: int) -> None:
                try:
                    barrier.wait(timeout=5)
                    rc1, _ = sop_cli._mcp_invoke_tool(
                        "sop_trail",
                        {"workspace": str(ws), "symbol": "+", "target": f"tgt-{idx}", "note": f"Write {idx}", "date": "2026-12-07"},
                    )
                    # Prefix-overlapping titles (`Pattern-1` vs `Pattern-10`) must NOT false-dedup!
                    rc2, _ = sop_cli._mcp_invoke_tool(
                        "sop_backprop",
                        {"workspace": str(ws), "unit": "global/sh", "title": f"Pattern-{idx}", "note": f"Lesson {idx}"},
                    )
                    if rc1 != 0 or rc2 != 0:
                        errs.append((idx, (rc1, rc2)))
                except Exception as exc:
                    errs.append((idx, str(exc)))

            threads = [threading.Thread(target=worker, args=(i,)) for i in range(16)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()

            self.assertEqual(errs, [])
            self.assertEqual(sop_cli.lint_trails_file(root / "trails.log"), [])
            _, body = sop_cli.parse_frontmatter(ufile.read_text(encoding="utf-8"))
            self.assertEqual(len(sop_cli.extract_field_notes(body)), 16)

    def test_mcp_chaos_dual_framing_roots_recovery_and_malformed_args(self) -> None:
        ws_dir = REPO_ROOT / "examples" / "multi-project-network"
        frames: list[bytes] = [
            # 1. Initialize from `/` cwd with client `roots` + id=0
            json.dumps({
                "jsonrpc": "2.0",
                "id": 0,
                "method": "initialize",
                "params": {"protocolVersion": "2024-11-05", "roots": [{"uri": ws_dir.resolve().as_uri()}]},
            }).encode("utf-8") + b"\n",
            # 2. Omitted workspace in `/` cwd recovers automatically via `roots`!
            json.dumps({
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": "sop_validate_graph", "arguments": {}},
            }).encode("utf-8") + b"\n",
            # 3. Malformed `limit: "all"` and `arguments: "bad"` must NOT crash daemon
            json.dumps({
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {"name": "sop_smell", "arguments": {"limit": "all"}},
            }).encode("utf-8") + b"\n",
            json.dumps({
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "sop_smell", "arguments": "not-an-object"},
            }).encode("utf-8") + b"\n",
            # 4. Negative Content-Length + valid Content-Length frame with multi-byte UTF-8
            b"Content-Length: -5\r\n\r\n",
        ]
        cl_body = json.dumps({"jsonrpc": "2.0", "id": "cl-4", "method": "resources/list"}, ensure_ascii=False).encode("utf-8")
        frames.append(f"Content-Length: {len(cl_body)}\r\n\r\n".encode("ascii") + cl_body)
        # 5. Raw non-UTF8 bytes + JSON-RPC 2.0 batch
        frames.append(b"\xff\xfe\x80not-json\n")
        frames.append(json.dumps([
            {"jsonrpc": "2.0", "id": 5, "method": "ping"},
            {"jsonrpc": "2.0", "id": 6, "method": "prompts/list"},
        ]).encode("utf-8") + b"\n")

        proc = subprocess.run(
            [sys.executable, "-m", "sop_md", "mcp"],
            input=b"".join(frames),
            cwd="/",
            env=_repo_python_env(),
            capture_output=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", errors="replace"))
        out_text = proc.stdout.decode("utf-8", errors="replace")
        self.assertIn('"id": 0', out_text)
        self.assertIn('"id": "cl-4"', out_text)
        self.assertIn("Content-Length:", out_text)
        self.assertIn('"prompts": []', out_text)
        # Verify id=1 recovered workspace from `/` via `roots`
        for line in out_text.splitlines():
            s = line.strip()
            if s.startswith("{") and '"id": 1' in s:
                r1 = json.loads(s)
                self.assertFalse(r1["result"]["isError"])
                self.assertTrue(json.loads(r1["result"]["content"][0]["text"])["ok"])

    def test_mcp_bidirectional_roots_list_and_list_changed_replacement(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws_a = root / "proj-a"
            ws_b = root / "proj-b"
            for ws_dir, mid, title in ((ws_a, "alpha-flow", "Alpha Flow"), (ws_b, "beta-flow", "Beta Flow")):
                ws_dir.mkdir()
                (ws_dir / "u.sop.md").write_text(
                    '---\nsop_version: "0.3"\nid: u1\nkind: sub\ntitle: "Step"\ngate: auto\n---\nMUST run.\n\n## Field Notes\n- ok\n',
                    encoding="utf-8",
                )
                (ws_dir / "m.sop.md").write_text(
                    f'---\nsop_version: "0.3"\nid: {mid}\nkind: master\ntitle: "{title}"\ngate: auto\n'
                    'triggers: [go]\nunits: [u.sop.md]\n---\nBody.\n',
                    encoding="utf-8",
                )
                (ws_dir / "sop-workspace.yaml").write_text(
                    f'workspace_version: "0.3"\nname: "{mid}"\nmasters:\n  - m.sop.md\n',
                    encoding="utf-8",
                )

            proc = subprocess.Popen(
                [sys.executable, "-m", "sop_md", "mcp"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd="/",
                env=_repo_python_env(strip_sop_workspace=True),
            )
            assert proc.stdin is not None and proc.stdout is not None
            try:
                def send(obj: dict[str, object]) -> None:
                    proc.stdin.write((json.dumps(obj) + "\n").encode("utf-8"))
                    proc.stdin.flush()

                def recv() -> dict[str, object]:
                    line = proc.stdout.readline()
                    self.assertTrue(line, "Unexpected EOF from MCP server")
                    return json.loads(line.decode("utf-8"))

                # 1. Standard MCP 2024-11-05 handshake advertising `capabilities.roots`
                send({
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {"protocolVersion": "2024-11-05", "capabilities": {"roots": {"listChanged": True}}},
                })
                init_resp = recv()
                self.assertEqual(init_resp["id"], 1)

                # 2. Client sends `notifications/initialized` -> server MUST initiate `roots/list`
                send({"jsonrpc": "2.0", "method": "notifications/initialized"})
                roots_req1 = recv()
                self.assertEqual(roots_req1["method"], "roots/list")
                self.assertIn("id", roots_req1)

                # 3. Client replies with proj-a; server consumes response silently (no error frame)
                send({"jsonrpc": "2.0", "id": roots_req1["id"], "result": {"roots": [{"uri": ws_a.resolve().as_uri()}]}})

                # 4. Zero-arg `sop_activate` bootstraps catalog from `mcp_roots` (`ok: true`)
                send({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "sop_activate", "arguments": {}}})
                act_a = recv()
                self.assertEqual(act_a["id"], 2)
                self.assertFalse(act_a["result"]["isError"])
                data_a = json.loads(act_a["result"]["content"][0]["text"])
                self.assertTrue(data_a["ok"])
                self.assertEqual(data_a["mode"], "catalog")
                self.assertEqual(data_a["workspace_source"], "mcp_roots")
                self.assertEqual([m["id"] for m in data_a["available_masters"]], ["alpha-flow"])

                # 5. Workspace switch via `notifications/roots/list_changed` -> server re-fetches and atomically replaces roots
                send({"jsonrpc": "2.0", "method": "notifications/roots/list_changed"})
                roots_req2 = recv()
                self.assertEqual(roots_req2["method"], "roots/list")
                self.assertNotEqual(roots_req2["id"], roots_req1["id"])
                send({"jsonrpc": "2.0", "id": roots_req2["id"], "result": {"roots": [{"uri": ws_b.resolve().as_uri()}]}})

                send({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "sop_activate", "arguments": {"query": "*"}}})
                act_b = recv()
                self.assertEqual(act_b["id"], 3)
                data_b = json.loads(act_b["result"]["content"][0]["text"])
                self.assertTrue(data_b["ok"])
                self.assertEqual(data_b["workspace_source"], "mcp_roots")
                self.assertEqual([m["id"] for m in data_b["available_masters"]], ["beta-flow"])
            finally:
                proc.stdin.close()
                proc.wait(timeout=5)
                if proc.stderr is not None:
                    proc.stderr.close()
                proc.stdout.close()

    def test_workspace_precedence_and_cross_call_isolation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            local_dir = root / "local-proj"
            hub_dir = root / "global-hub"
            empty_dir = root / "empty-proj"
            for d, mid in ((local_dir, "local-m"), (hub_dir, "hub-m")):
                d.mkdir()
                (d / "u.sop.md").write_text(
                    '---\nsop_version: "0.3"\nid: u1\nkind: sub\ntitle: "Step"\ngate: auto\n---\nMUST check.\n\n## Field Notes\n- ok\n',
                    encoding="utf-8",
                )
                (d / "m.sop.md").write_text(
                    f'---\nsop_version: "0.3"\nid: {mid}\nkind: master\ntitle: "{mid}"\ngate: auto\n'
                    'triggers: [go]\nunits: [u.sop.md]\n---\nBody.\n',
                    encoding="utf-8",
                )
                (d / "sop-workspace.yaml").write_text(
                    f'workspace_version: "0.3"\nname: "{mid}"\nmasters:\n  - m.sop.md\n',
                    encoding="utf-8",
                )
            empty_dir.mkdir()
            hub_file = hub_dir / "sop-workspace.yaml"

            old_cwd = os.getcwd()
            old_env = os.environ.get("SOP_WORKSPACE")
            sop_cli._reset_mcp_session_state()
            try:
                # 1. File-path SOP_WORKSPACE must NOT preempt local CWD workspace
                os.environ["SOP_WORKSPACE"] = str(hub_file)
                os.chdir(local_dir)
                p1, src1, err1 = sop_cli.resolve_workspace_with_source(None)
                self.assertIsNone(err1)
                self.assertEqual(src1, "cwd")
                self.assertEqual(p1, (local_dir / "sop-workspace.yaml").resolve())

                # 2. From `/`, mcp_roots beats SOP_WORKSPACE when root has a workspace
                os.chdir("/")
                sop_cli._extract_mcp_roots({"roots": [{"uri": local_dir.resolve().as_uri()}]}, replace=True)
                p2, src2, err2 = sop_cli.resolve_workspace_with_source(None)
                self.assertIsNone(err2)
                self.assertEqual(src2, "mcp_roots")
                self.assertEqual(p2, (local_dir / "sop-workspace.yaml").resolve())

                # 3. When mcp_roots points to a project with no SOP, gracefully fall back to SOP_WORKSPACE
                sop_cli._extract_mcp_roots({"roots": [{"uri": empty_dir.resolve().as_uri()}]}, replace=True)
                p3, src3, err3 = sop_cli.resolve_workspace_with_source(None)
                self.assertIsNone(err3)
                self.assertEqual(src3, "env:SOP_WORKSPACE")
                self.assertEqual(p3, hub_file.resolve())

                # 4. Explicit workspace call must NOT bleed into subsequent calls with omitted workspace
                sop_cli._reset_mcp_session_state()
                os.environ.pop("SOP_WORKSPACE", None)
                rc_exp, js_exp = sop_cli._mcp_invoke_tool("sop_activate", {"workspace": str(local_dir), "query": "*"})
                self.assertEqual(rc_exp, 0)
                self.assertEqual(json.loads(js_exp)["workspace_source"], "explicit")
                rc_next, js_next = sop_cli._mcp_invoke_tool("sop_activate", {"query": "*"})
                self.assertEqual(rc_next, 1)
                self.assertFalse(json.loads(js_next)["ok"])
            finally:
                sop_cli._reset_mcp_session_state()
                os.chdir(old_cwd)
                if old_env is None:
                    os.environ.pop("SOP_WORKSPACE", None)
                else:
                    os.environ["SOP_WORKSPACE"] = old_env

    def test_activate_catalog_bootstrap_reports_runs_and_guardrails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "u.sop.md").write_text(
                '---\nsop_version: "0.3"\nid: u1\nkind: sub\ntitle: "Step"\ngate: auto\n---\nMUST verify.\n\n## Field Notes\n- ok\n',
                encoding="utf-8",
            )
            (root / "m.sop.md").write_text(
                '---\nsop_version: "0.3"\nid: release-flow\nkind: master\ntitle: "Release Flow"\ngate: human_signoff\n'
                'triggers: [release]\nunits: [u.sop.md]\n---\nBody.\n',
                encoding="utf-8",
            )
            (root / "sop-workspace.yaml").write_text(
                'workspace_version: "0.3"\nname: "boot"\nmasters:\n  - m.sop.md\n',
                encoding="utf-8",
            )
            (root / "trails.log").write_text(
                "2026-12-07 | x | blocked-chan | Hard veto\n"
                "2026-12-07 | ~ | cool-chan | Cooling until:2026-12-20\n",
                encoding="utf-8",
            )
            (root / "runs" / "r1").mkdir(parents=True)
            (root / "runs" / "r1" / "run.yaml").write_text(
                'run_id: r1\nsop_id: release-flow\nstatus: blocked\nstage: verify\nblockers:\n  - waiting_for_signoff\n',
                encoding="utf-8",
            )
            (root / "runs" / "archive" / "old").mkdir(parents=True)
            (root / "runs" / "archive" / "old" / "run.yaml").write_text(
                'run_id: old\nsop_id: release-flow\nstatus: running\nstage: old\n',
                encoding="utf-8",
            )

            rc, js = sop_cli._mcp_invoke_tool("sop_activate", {"workspace": str(root), "query": "*", "today": "2026-12-08"})
            self.assertEqual(rc, 0)
            data = json.loads(js)
            self.assertTrue(data["ok"])
            self.assertEqual(data["mode"], "catalog")
            self.assertEqual(data["workspace_source"], "explicit")
            self.assertEqual(data["counts"]["masters"], 1)
            self.assertEqual(len(data["unfinished_runs"]), 1)
            self.assertEqual(data["unfinished_runs"][0]["run_id"], "r1")
            self.assertEqual(data["routing_guardrails"]["inhibited_targets"], ["blocked-chan"])
            self.assertEqual(len(data["routing_guardrails"]["cooling_targets"]), 1)

    def test_diamond_extends_preserves_branch_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "d.yaml").write_text('workspace_version: "0.3"\nname: "d"\nenv:\n  k: "from_D"\n', encoding="utf-8")
            (root / "b.yaml").write_text(
                'workspace_version: "0.3"\nname: "b"\nextends:\n  - d.yaml\nenv:\n  k: "from_B"\n',
                encoding="utf-8",
            )
            (root / "c.yaml").write_text(
                'workspace_version: "0.3"\nname: "c"\nextends:\n  - d.yaml\nenv:\n  other: "from_C"\n',
                encoding="utf-8",
            )
            (root / "a.yaml").write_text(
                'workspace_version: "0.3"\nname: "a"\nextends:\n  - b.yaml\n  - c.yaml\n',
                encoding="utf-8",
            )
            ctx = sop_cli.load_workspace(root / "a.yaml")
            self.assertEqual(ctx["env"]["k"], "from_B")
            self.assertEqual(ctx["env"]["other"], "from_C")

    def test_numbered_field_notes_heading_extract_insert_and_env_exempt(self) -> None:
        body = (
            "# Title\n\n"
            "## 1. Rules\nClean prose.\n\n"
            "## 4. Field Notes (Living Tacit Knowledge)\n\n"
            "- [verified: 2026-12] **Existing**: `super_secret_env_constant_val`\n\n"
            "## 5. Checklist\n- [ ] Done\n"
        )
        notes = sop_cli.extract_field_notes(body)
        self.assertEqual(len(notes), 1)
        self.assertFalse(sop_cli._has_non_url_hardcoded_env(body, "super_secret_env_constant_val"))
        updated = sop_cli.insert_field_note(body, "- [verified: 2026-12] **Added**: Second note")
        self.assertEqual(len(sop_cli.extract_field_notes(updated)), 2)
        self.assertEqual(updated.count("## 4. Field Notes"), 1)
        self.assertNotIn("\n## Field Notes\n", updated)

    def test_strict_iso_date_rejects_compact_and_week_formats(self) -> None:
        self.assertIsNotNone(sop_cli.parse_iso_date_safe("2026-12-08"))
        self.assertIsNone(sop_cli.parse_iso_date_safe("20261208"))
        self.assertIsNone(sop_cli.parse_iso_date_safe("2026-W49-6"))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "sop-workspace.yaml").write_text('workspace_version: "0.3"\nname: "dt"\n', encoding="utf-8")
            rc_tr, out_tr = run_cli("trail", str(root), "+", "node-a", "ok", "--date", "20261208", "--json")
            self.assertEqual(rc_tr, 1)
            self.assertFalse(json.loads(out_tr)["ok"])
            rc_sm, out_sm = run_cli("smell", str(root), "--today", "20261208", "--json")
            self.assertEqual(rc_sm, 1)
            self.assertFalse(json.loads(out_sm)["ok"])

    def test_sanitize_catches_env_toml_and_warns_non_utf8(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # Deliberately place workspace inside a parent named `templates` to prove relative-path checks work
            root = Path(tmp) / "templates" / "repo"
            root.mkdir(parents=True)
            fake_tok = "ghp_" + "123456789012345678901234567890123456"
            fake_home = "/Us" + "ers/alice/private"
            (root / ".env").write_text(f"API_KEY={fake_tok}\n", encoding="utf-8")
            (root / "config.toml").write_text(f'home = "{fake_home}"\n', encoding="utf-8")
            (root / "weird.txt").write_bytes(b"prefix\xff\xfesuffix\n")
            rc, out = run_cli("sanitize", str(root), "--json")
            self.assertEqual(rc, 1)
            data = json.loads(out)
            self.assertFalse(data["ok"])
            joined = "\n".join(data["findings"])
            self.assertIn(".env:1", joined)
            self.assertIn("config.toml:1", joined)
            self.assertIn("weird.txt", data["skipped_non_utf8"])

    def test_activate_does_not_probe_outside_declared_runs_dirs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            outer = Path(tmp)
            (outer / "runs" / "leak").mkdir(parents=True)
            (outer / "runs" / "leak" / "run.yaml").write_text(
                "run_id: leak\nsop_id: inner-flow\nstatus: running\nstage: leaked\n",
                encoding="utf-8",
            )
            inner = outer / "project"
            inner.mkdir()
            (inner / "SOP.md").write_text(
                '---\nsop_version: "0.3"\nid: inner-flow\nkind: master\ntitle: "Inner Flow"\ngate: auto\n'
                "triggers: [inner]\nunits: []\n---\nBody.\n",
                encoding="utf-8",
            )
            rc_cat, out_cat = run_cli("activate", str(inner), "--query", "*", "--json")
            self.assertEqual(rc_cat, 0)
            self.assertEqual(json.loads(out_cat)["unfinished_runs"], [])
            rc_m, out_m = run_cli("activate", str(inner), "--query", "inner", "--json")
            self.assertEqual(rc_m, 0)
            self.assertEqual(json.loads(out_m)["unfinished_runs"], [])

    def test_backprop_supports_level0_local_sop_and_blocks_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            outer = Path(tmp)
            (outer / "outside.sop.md").write_text(
                '---\nsop_version: "0.3"\nid: out\nkind: sub\ntitle: "Out"\ngate: auto\n---\nBody.\n',
                encoding="utf-8",
            )
            ws = outer / "proj"
            ws.mkdir()
            (ws / "SOP.md").write_text(
                '---\nsop_version: "0.3"\nid: l0-flow\nkind: master\ntitle: "L0"\ngate: auto\n---\n## 4. Field Notes\n',
                encoding="utf-8",
            )
            rc_ok, out_ok = run_cli("backprop", str(ws), "SOP.md", "--title", "L0 Tip", "--note", "Works", "--json")
            self.assertEqual(rc_ok, 0, out_ok)
            self.assertEqual(json.loads(out_ok)["field_notes_count"], 1)
            rc_bad, out_bad = run_cli(
                "backprop", str(ws), "../outside.sop.md", "--title", "Escape", "--note", "Blocked", "--json"
            )
            self.assertEqual(rc_bad, 1)
            self.assertFalse(json.loads(out_bad)["ok"])

    def test_all_official_examples_pass_validate_graph(self) -> None:
        targets = [
            REPO_ROOT / "examples" / "multi-project-network" / "sop-workspace.yaml",
            REPO_ROOT / "examples" / "financial-reconciliation" / "SOP.md",
            REPO_ROOT / "examples" / "release-governance" / "SOP.md",
            REPO_ROOT / "examples" / "information-syndication" / "SOP.md",
        ]
        for t in targets:
            rc, out = run_cli("validate-graph", str(t))
            self.assertEqual(rc, 0, f"{t} failed validate-graph:\n{out}")

    def test_phrase_cohesion_prevents_generic_false_positives(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "u.sop.md").write_text(
                '---\nsop_version: "0.3"\nid: u1\nkind: sub\ntitle: "Unit"\ngate: auto\n---\nMUST pass.\n\n## Field Notes\n- ok\n',
                encoding="utf-8",
            )
            (root / "m_ios.sop.md").write_text(
                '---\nsop_version: "0.3"\nid: app-store-release\nkind: master\n'
                'title: "App Store Release & iOS 苹果应用合规提审 SOP"\ngate: human_signoff\n'
                'triggers: ["app store release", "ios review", "苹果应用上架"]\nunits: [u.sop.md]\n---\nBody.\n',
                encoding="utf-8",
            )
            (root / "m_video.sop.md").write_text(
                '---\nsop_version: "0.3"\nid: video-production-studio\nkind: master\n'
                'title: "AI Video Production Studio"\ngate: auto\n'
                'triggers: ["video production", "视频剪辑", "口播短片"]\nunits: [u.sop.md]\n---\nBody.\n',
                encoding="utf-8",
            )
            (root / "sop-workspace.yaml").write_text(
                'workspace_version: "0.3"\nname: "cohesion"\nmasters:\n  - m_ios.sop.md\n  - m_video.sop.md\n',
                encoding="utf-8",
            )

            # Generic / unrelated chat turns must NOT falsely activate either Master SOP
            for noise_q in (
                "开源 Markdown 番茄钟工具发布计划",
                "帮我做一个开源番茄钟桌面应用，支持本地数据与代码配置功能",
                "我们最近工作进度怎么样",
                "看一下我最近开发产品的收入文档",
                "happy mapping app note tool",
            ):
                rc, js = sop_cli._mcp_invoke_tool("sop_activate", {"workspace": str(root), "query": noise_q})
                self.assertEqual(rc, 1, f"False positive activation for `{noise_q}`: {js}")

            # Real domain queries still activate accurately
            for good_q, expected_id in (
                ("准备把 iOS 应用提交 App Store Release 审核", "app-store-release"),
                ("帮我做一条产品宣传视频剪辑和口播短片", "video-production-studio"),
            ):
                rc, js = sop_cli._mcp_invoke_tool("sop_activate", {"workspace": str(root), "query": good_q})
                self.assertEqual(rc, 0, f"Missed true intent `{good_q}`: {js}")
                self.assertEqual(json.loads(js)["master"]["id"], expected_id)

    def test_init_run_json_and_update_run_roundtrip_cli_and_mcp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "u1.sop.md").write_text(
                '---\nsop_version: "0.3"\nid: preflight\nkind: sub\ntitle: "Preflight"\ngate: auto\n'
                'inputs: [spec_doc]\noutputs: [build_pkg]\n---\nMUST check.\n\n## Field Notes\n- ok\n',
                encoding="utf-8",
            )
            (root / "m.sop.md").write_text(
                '---\nsop_version: "0.3"\nid: release-flow\nkind: master\ntitle: "Release Flow"\ngate: human_signoff\n'
                'triggers: ["release flow"]\ninputs: [spec_doc]\noutputs: [build_pkg]\nunits:\n  - u1.sop.md\n---\nBody.\n',
                encoding="utf-8",
            )
            (root / "sop-workspace.yaml").write_text(
                'workspace_version: "0.3"\nname: "run-test"\nmasters:\n  - m.sop.md\nruns_dir: "runs"\n',
                encoding="utf-8",
            )

            # 1. CLI init-run --json using workspace + --master
            rc_init, out_init = run_cli(
                "init-run", str(root), "--name", "alpha-batch", "--master", "release-flow", "--json"
            )
            self.assertEqual(rc_init, 0, out_init)
            init_data = json.loads(out_init)
            self.assertTrue(init_data["ok"])
            run_id = init_data["run_id"]

            # 2. CLI update-run --json advancing stage, unit, artifact, blocker
            rc_upd, out_upd = run_cli(
                "update-run", str(root), run_id,
                "--stage", "02_verify",
                "--status", "staged_for_signoff",
                "--unit", "preflight",
                "--unit-status", "completed",
                "--note", "All checks green",
                "--artifact", "build_pkg=dist/app.dmg",
                "--blocker", "Awaiting final human click",
                "--json",
            )
            self.assertEqual(rc_upd, 0, out_upd)
            upd_data = json.loads(out_upd)
            self.assertEqual(upd_data["stage"], "02_verify")
            self.assertEqual(upd_data["status"], "staged_for_signoff")

            # 3. MCP sop_update_run clearing blockers & completing run
            rc_mcp, out_mcp = sop_cli._mcp_invoke_tool(
                "sop_update_run",
                {
                    "workspace": str(root),
                    "run_id": run_id,
                    "stage": "03_done",
                    "status": "completed",
                    "clear_blockers": True,
                },
            )
            self.assertEqual(rc_mcp, 0, out_mcp)
            self.assertEqual(json.loads(out_mcp)["status"], "completed")

            # 4. Path traversal & invalid status rejected cleanly
            rc_bad, out_bad = run_cli("update-run", str(root), "../escape", "--status", "running", "--json")
            self.assertEqual(rc_bad, 1)
            self.assertFalse(json.loads(out_bad)["ok"])

            # 5. Updated run.yaml still passes strict validate-graph!
            rc_vg, out_vg = run_cli("validate-graph", str(root), "--json")
            self.assertEqual(rc_vg, 0, out_vg)
            self.assertTrue(json.loads(out_vg)["ok"])

            # 6. CLI `--master` + `--run-id` + `--current-stage` + `--completed-unit`, and `--run-dir` + `--archive`
            rc_init2, out_init2 = run_cli("init-run", str(root / "m.sop.md"), "--name", "beta-batch", "--json")
            self.assertEqual(rc_init2, 0, out_init2)
            run_id2 = json.loads(out_init2)["run_id"]
            rc_m_upd, out_m_upd = run_cli(
                "update-run",
                "--master", str(root / "m.sop.md"),
                "--run-id", run_id2,
                "--current-stage", "02_audit",
                "--completed-unit", "preflight",
                "--artifact", "spec_doc=docs/spec.md",
                "--artifact", "build_pkg=dist/beta.dmg",
                "--json",
            )
            self.assertEqual(rc_m_upd, 0, out_m_upd)
            m_upd_data = json.loads(out_m_upd)
            self.assertEqual(m_upd_data["stage"], "02_audit")

            run_dir2 = root / "runs" / run_id2
            rc_arch, out_arch = sop_cli._mcp_invoke_tool(
                "sop_update_run",
                {
                    "run_dir": str(run_dir2),
                    "current_stage": "03_archived",
                    "status": "completed",
                    "completed_units": ["preflight"],
                    "artifacts": {"build_pkg": "dist/beta-signed.dmg"},
                    "archive": True,
                },
            )
            self.assertEqual(rc_arch, 0, out_arch)
            arch_data = json.loads(out_arch)
            self.assertTrue(arch_data["archived"])
            self.assertTrue((root / "runs" / "archive" / run_id2 / "run.yaml").is_file())
            self.assertFalse(run_dir2.exists())

            # 7. init-run status alias (`in_progress` -> `running`), unprefixed `--run-id` lookup, unit-ref stem match & top-level `--note`
            rc_init3, out_init3 = run_cli(
                "init-run", str(root), "--name", "gamma-batch", "--master", "release-flow",
                "--status", "in_progress", "--stage", "Phase 1: Init #1", "--json",
            )
            self.assertEqual(rc_init3, 0, out_init3)
            init3_data = json.loads(out_init3)
            self.assertEqual(init3_data["status"], "running")
            run_id3 = init3_data["run_id"]
            rc_note, out_note = run_cli(
                "update-run", str(root),
                "--master", "release-flow",
                "--run-id", "gamma-batch",
                "--stage", "Phase 2: Verify #2",
                "--completed-unit", "shared/preflight",
                "--note", "Top-level progress note preserved",
                "--json",
            )
            self.assertEqual(rc_note, 0, out_note)
            self.assertEqual(json.loads(out_note)["stage"], "Phase 2: Verify #2")
            run3_text = (root / "runs" / run_id3 / "run.yaml").read_text(encoding="utf-8")
            self.assertIn("Top-level progress note preserved", run3_text)
            self.assertIn("preflight:", run3_text)
            self.assertNotIn("shared/preflight:", run3_text)
            rc_vg3, out_vg3 = run_cli("validate-graph", str(root), "--json")
            self.assertEqual(rc_vg3, 0, out_vg3)
            self.assertTrue(json.loads(out_vg3)["ok"])


class TestV0311ActionIntentToolGuardAndHook(unittest.TestCase):
    def setUp(self) -> None:
        self.inhibited = [
            {
                "target": "blocked-social",
                "status": "HARD INHIBITED (1d ago)",
                "latest": "[2026-12-11 x] Account suspended; skip this channel and use fallback profile URL.",
            },
            {
                "target": "legacy-spam-gateway",
                "status": "HARD INHIBITED (2d ago)",
                "latest": "[2026-12-10 x] Deprecated gateway.",
            },
            {
                "target": "/private/forbidden-vault",
                "status": "HARD INHIBITED (1d ago)",
                "latest": "[2026-12-11 x] Restricted vault path.",
            },
        ]

    def test_false_positive_immunity_for_local_inspection_memory_and_test_fixtures(self) -> None:
        # Internal memory/SOP MCP queries & partial streaming frames
        self.assertTrue(
            sop_cli.evaluate_tool_guard(
                "call_mcp_tool",
                {
                    "ServerName": "app-memory",
                    "ToolName": "search_chat_history",
                    "Arguments": {"query": "blocked-social legacy-spam-gateway"},
                },
                self.inhibited,
            )["allowed"]
        )
        self.assertTrue(
            sop_cli.evaluate_tool_guard(
                "call_mcp_tool",
                {"raw": "partial frame mentioning blocked-social before ToolName arrives"},
                self.inhibited,
            )["allowed"]
        )
        # Local file inspection & search tools
        self.assertTrue(
            sop_cli.evaluate_tool_guard("Read", {"file_path": "docs/notes.md", "note": "blocked-social"}, self.inhibited)["allowed"]
        )
        self.assertTrue(
            sop_cli.evaluate_tool_guard("Bash", {"command": 'rg -n "blocked-social" src/'}, self.inhibited)["allowed"]
        )
        # Inline unit-test snippet containing quoted URL / curl fixture strings (no actual HTTP client call)
        self.assertTrue(
            sop_cli.evaluate_tool_guard(
                "run_command",
                {
                    "CommandLine": (
                        "sop-md validate-graph && node -e '"
                        'const fixtures = [["navigate", { url: "https://www.blocked-social.example.com/post" }], '
                        '["run_command", { CommandLine: "curl -s https://www.blocked-social.example.com/api" }]]; '
                        "console.log(fixtures.length);'"
                    )
                },
                self.inhibited,
            )["allowed"]
        )
        # Generic permission kind ("other") carrying a local inspection command
        self.assertTrue(
            sop_cli.evaluate_tool_guard("other", {"command": 'rg -n "https://blocked-social.example.com" docs/'}, self.inhibited)["allowed"]
        )
        # Legitimate website DOM form fill mentioning the slug as an input attribute
        self.assertTrue(
            sop_cli.evaluate_tool_guard(
                "call_mcp_tool",
                {
                    "ServerName": "browser-mcp",
                    "ToolName": "javascript_eval",
                    "Arguments": {"code": 'document.querySelector("input[name=blocked-social]").value = "https://example.org/profile";'},
                },
                self.inhibited,
            )["allowed"]
        )

    def test_true_positive_blocks_enforce_skip_not_abort_semantics(self) -> None:
        # 1. Direct curl to inhibited domain
        r_curl = sop_cli.evaluate_tool_guard(
            "Bash",
            {"command": "curl -sI https://www.blocked-social.example.com/feed"},
            self.inhibited,
        )
        self.assertFalse(r_curl["allowed"])
        self.assertEqual(r_curl["action"], "skip_target_only")
        self.assertIs(r_curl["abort_run"], False)
        self.assertEqual(r_curl["matched_target"], "blocked-social")
        self.assertIn("do NOT abort", str(r_curl["reason"]))

        # 2. Inline script explicitly invoking HTTP client against inhibited domain
        r_inline_http = sop_cli.evaluate_tool_guard(
            "run_command",
            {"CommandLine": 'node -e "fetch(\'https://www.blocked-social.example.com/api\')"'},
            self.inhibited,
        )
        self.assertFalse(r_inline_http["allowed"])

        # 3. Shell-level explicit publish flag
        r_flag = sop_cli.evaluate_tool_guard(
            "run_command",
            {"CommandLine": "python3 publish.py --endpoint=legacy-spam-gateway"},
            self.inhibited,
        )
        self.assertFalse(r_flag["allowed"])
        self.assertEqual(r_flag["matched_target"], "legacy-spam-gateway")

        # 4. Browser navigation to inhibited domain
        r_nav = sop_cli.evaluate_tool_guard(
            "call_mcp_tool",
            {
                "ServerName": "browser-mcp",
                "ToolName": "navigate",
                "Arguments": {"url": "https://blocked-social.example.com/signup"},
            },
            self.inhibited,
        )
        self.assertFalse(r_nav["allowed"])

        # 5. Path-like [x] target still blocks local file reads
        r_path = sop_cli.evaluate_tool_guard(
            "read_file",
            {"Path": "/private/forbidden-vault/secret.json"},
            self.inhibited,
        )
        self.assertFalse(r_path["allowed"])

        # 6. Generic permission kind ("other") carrying curl to inhibited domain still blocks
        r_generic = sop_cli.evaluate_tool_guard(
            "other",
            {"command": "curl -s https://www.blocked-social.example.com/api"},
            self.inhibited,
        )
        self.assertFalse(r_generic["allowed"])
        self.assertEqual(r_generic["effective_tool"], "run_command")

    def test_claude_code_routing_gate_hook_uses_intent_guard(self) -> None:
        hook_path = REPO_ROOT / "integrations" / "claude-code" / "check_routing_gate.py"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "SOP.md").write_text(
                '---\nsop_version: "0.3"\nid: hook-demo\nkind: master\ntitle: "Hook Demo"\ngate: auto\n---\nBody.\n',
                encoding="utf-8",
            )
            (root / "trails.log").write_text(
                "2026-12-11 | x | blocked-social | Account suspended; skip this target.\n",
                encoding="utf-8",
            )
            # Safe local grep mentioning blocked-social MUST pass (exit 0)
            safe_payload = json.dumps({
                "cwd": str(root),
                "tool_name": "Bash",
                "tool_input": {"command": 'rg -n "blocked-social" SOP.md'},
            })
            p_safe = subprocess.run(
                [sys.executable, str(hook_path)],
                input=safe_payload,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p_safe.returncode, 0, p_safe.stderr)

            # Outbound curl to blocked-social MUST block (exit 2) with skip-not-abort guidance
            blocked_payload = json.dumps({
                "cwd": str(root),
                "tool_name": "Bash",
                "tool_input": {"command": "curl -s https://www.blocked-social.example.com/api"},
            })
            p_block = subprocess.run(
                [sys.executable, str(hook_path)],
                input=blocked_payload,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p_block.returncode, 2, p_block.stderr)
            self.assertIn("blocked-social", p_block.stderr)
            self.assertIn("do NOT abort", p_block.stderr)


if __name__ == "__main__":
    unittest.main()
