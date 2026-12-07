#!/usr/bin/env python3
"""Architecture boundary & documentation link integrity tests for `sop_md`."""

from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import List

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import sop_md  # noqa: E402
from sop_md.core.workspace import resolve_workspace_with_source  # noqa: E402


class TestMicrokernelArchitectureBoundaries(unittest.TestCase):
    def test_core_modules_never_import_cli_or_mcp_host_layers(self) -> None:
        core_dir = REPO_ROOT / "sop_md" / "core"
        core_files = sorted(core_dir.glob("*.py"))
        self.assertGreaterEqual(len(core_files), 6)

        forbidden_mods = {"sop_md.cli", "sop_md.mcp", "cli", "mcp"}
        forbidden_tokens = ("jsonrpc", "MCP_TOOLS_SPEC", "Content-Length", "handle_mcp_request")
        for py_file in core_files:
            src = py_file.read_text(encoding="utf-8")
            tree = ast.parse(src, filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn(
                            alias.name,
                            forbidden_mods,
                            f"{py_file.name} must not import host interface module `{alias.name}`",
                        )
                elif isinstance(node, ast.ImportFrom):
                    mod = node.module or ""
                    self.assertNotIn(
                        mod,
                        forbidden_mods,
                        f"{py_file.name} must not import from host interface module `{mod}`",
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

    def test_python_module_entrypoint_and_minimal_layout(self) -> None:
        self.assertFalse((REPO_ROOT / "scripts").exists(), "Legacy `scripts/` duplicate directory should stay removed")
        self.assertTrue((REPO_ROOT / "sop_md" / "core").is_dir())
        self.assertTrue((REPO_ROOT / "sop_md" / "cli.py").is_file())
        self.assertTrue((REPO_ROOT / "sop_md" / "mcp.py").is_file())
        p_mod = subprocess.run(
            [sys.executable, "-m", "sop_md", "--version"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(p_mod.returncode, 0, p_mod.stderr)
        self.assertEqual(p_mod.stdout.strip(), f"sop-md {sop_md.__version__}")

    def test_markdown_relative_links_have_zero_broken_targets(self) -> None:
        md_files = (
            [REPO_ROOT / "README.md", REPO_ROOT / "SPEC.md", REPO_ROOT / "llms.txt"]
            + sorted((REPO_ROOT / "docs").glob("*.md"))
            + sorted((REPO_ROOT / "skills").rglob("*.md"))
            + sorted((REPO_ROOT / "integrations").rglob("*.md"))
        )
        link_re = re.compile(r"\]\((\.\.?/[^)#\s]+)")
        broken: List[str] = []
        for md in md_files:
            text = md.read_text(encoding="utf-8")
            for match in link_re.finditer(text):
                rel_target = match.group(1)
                resolved = (md.parent / rel_target).resolve()
                if not resolved.exists():
                    broken.append(f"{md.relative_to(REPO_ROOT)} -> {rel_target}")
        self.assertEqual(broken, [], f"Broken relative Markdown links detected: {broken}")

        # PyPI renders README.md verbatim: disallow relative ./ links and raw $...$ LaTeX math
        readme_text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIsNone(
            re.search(r"\]\(\./", readme_text),
            "README.md must use absolute GitHub URLs instead of `./` relative links so PyPI links never 404",
        )
        self.assertIsNone(
            re.search(r"\$[^$\n]+\\cdot[^$\n]+\$", readme_text),
            "README.md must avoid raw LaTeX math expressions that render literally on PyPI",
        )

    def test_cross_file_version_and_manifest_consistency(self) -> None:
        ver = sop_md.__version__
        pyproj = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
        m_py = re.search(r'^version\s*=\s*"([^"]+)"', pyproj, re.MULTILINE)
        self.assertIsNotNone(m_py)
        self.assertEqual(m_py.group(1), ver)  # type: ignore[union-attr]

        srv = json.loads((REPO_ROOT / "server.json").read_text(encoding="utf-8"))
        self.assertEqual(srv["version"], ver)
        self.assertEqual(srv["packages"][0]["version"], ver)

        cff = (REPO_ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertRegex(
            cff,
            re.compile(rf"^version:\s*{re.escape(ver)}\s*$", re.MULTILINE),
            "CITATION.cff version drift",
        )

        llms = (REPO_ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertIn(f"(v{ver})", llms)
        self.assertIn(f"hooosberg/SOP.md@v{ver}", llms)

        spec = (REPO_ROOT / "SPEC.md").read_text(encoding="utf-8")
        self.assertIn(f"**Version**: `{ver}`", spec)

        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"hooosberg/SOP.md@v{ver}", readme)

        zh = (REPO_ROOT / "docs" / "README.zh-CN.md").read_text(encoding="utf-8")
        self.assertIn(f"hooosberg/SOP.md@v{ver}", zh)

        self.assertTrue((REPO_ROOT / "templates" / "trails.log").is_file())
        self.assertTrue((REPO_ROOT / "MANIFEST.in").is_file())

    def test_no_legacy_sop_cli_command_references(self) -> None:
        check_files = (
            [REPO_ROOT / "README.md", REPO_ROOT / "SPEC.md", REPO_ROOT / "llms.txt"]
            + sorted((REPO_ROOT / "sop_md").rglob("*.py"))
            + sorted((REPO_ROOT / "skills").rglob("*.md"))
            + sorted((REPO_ROOT / "integrations").rglob("*"))
        )
        hits: List[str] = []
        for fp in check_files:
            if not fp.is_file():
                continue
            txt = fp.read_text(encoding="utf-8", errors="ignore")
            if "sop_cli.py" in txt:
                hits.append(str(fp.relative_to(REPO_ROOT)))
        self.assertEqual(hits, [], f"Legacy `sop_cli.py` references still present in: {hits}")


if __name__ == "__main__":
    unittest.main()
