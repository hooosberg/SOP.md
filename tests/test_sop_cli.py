#!/usr/bin/env python3
"""
Zero-dependency conformance & monkey/fuzz test suite for `scripts/sop_cli.py`.

Run with:
  python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import contextlib
import datetime as dt
import importlib.util
import io
import json
import os
import random
import string
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CLI_PATH = REPO_ROOT / "scripts" / "sop_cli.py"

spec = importlib.util.spec_from_file_location("sop_cli", CLI_PATH)
assert spec and spec.loader
sop_cli = importlib.util.module_from_spec(spec)
sys.modules["sop_cli"] = sop_cli
spec.loader.exec_module(sop_cli)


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
            [sys.executable, str(CLI_PATH), "mcp"],
            input=stdin_payload,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        responses = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
        by_id = {r["id"]: r for r in responses}
        self.assertEqual(by_id[1]["result"]["serverInfo"]["name"], "sop-md")
        self.assertEqual(by_id[2]["result"], {})
        tool_names = {t["name"] for t in by_id[3]["result"]["tools"]}
        self.assertEqual(tool_names, {"sop_activate", "sop_smell", "sop_trail", "sop_validate_graph"})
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


if __name__ == "__main__":
    unittest.main()
