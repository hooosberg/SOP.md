#!/usr/bin/env python3
"""Architecture boundary tests enforcing strict core -> adapter separation in `sop_md`."""

from __future__ import annotations

import ast
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import sop_md  # noqa: E402
from sop_md.core.workspace import resolve_workspace_with_source  # noqa: E402


class TestMicrokernelArchitectureBoundaries(unittest.TestCase):
    def test_core_modules_never_import_adapters_or_mcp_protocol(self) -> None:
        core_dir = REPO_ROOT / "sop_md" / "core"
        core_files = sorted(core_dir.glob("*.py"))
        self.assertGreaterEqual(len(core_files), 6)

        forbidden_tokens = ("jsonrpc", "MCP_TOOLS_SPEC", "Content-Length", "handle_mcp_request")
        for py_file in core_files:
            src = py_file.read_text(encoding="utf-8")
            tree = ast.parse(src, filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertFalse(
                            alias.name.startswith("sop_md.adapters"),
                            f"{py_file.name} must not import adapter module `{alias.name}`",
                        )
                elif isinstance(node, ast.ImportFrom):
                    mod = node.module or ""
                    self.assertFalse(
                        mod.startswith("sop_md.adapters") or mod.startswith("adapters"),
                        f"{py_file.name} must not import from adapter module `{mod}`",
                    )
            for tok in forbidden_tokens:
                self.assertNotIn(tok, src, f"Core module {py_file.name} must remain host-protocol agnostic (found `{tok}`)")

    def test_pure_fallback_roots_parameter_works_without_global_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws_dir = Path(tmp) / "standalone"
            ws_dir.mkdir()
            (ws_dir / "SOP.md").write_text(
                '---\nsop_version: "0.3"\nid: pure-flow\nkind: master\ntitle: "Pure Flow"\ngate: auto\n---\nBody.\n',
                encoding="utf-8",
            )
            old_cwd = os.getcwd()
            old_env = os.environ.get("SOP_WORKSPACE")
            try:
                os.chdir("/")
                os.environ.pop("SOP_WORKSPACE", None)
                ws_path, ws_source, ws_err = resolve_workspace_with_source(
                    None,
                    fallback_roots=[ws_dir],
                    fallback_source="custom_host",
                )
                self.assertIsNone(ws_err)
                self.assertEqual(ws_source, "custom_host")
                self.assertEqual(ws_path, (ws_dir / "SOP.md").resolve())
            finally:
                os.chdir(old_cwd)
                if old_env is not None:
                    os.environ["SOP_WORKSPACE"] = old_env

    def test_package_module_and_legacy_script_entrypoints_match(self) -> None:
        p_mod = subprocess.run(
            [sys.executable, "-m", "sop_md", "--version"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        p_shim = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "sop_cli.py"), "--version"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(p_mod.returncode, 0, p_mod.stderr)
        self.assertEqual(p_shim.returncode, 0, p_shim.stderr)
        expected = f"sop-md {sop_md.__version__}"
        self.assertEqual(p_mod.stdout.strip(), expected)
        self.assertEqual(p_shim.stdout.strip(), expected)


if __name__ == "__main__":
    unittest.main()
