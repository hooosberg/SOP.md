#!/usr/bin/env python3
"""
JSON Schema Draft 2020-12 conformance suite for SOP.md examples and templates.

Runs automatically in CI with `jsonschema` + `pyyaml` installed (enforced when
`SOP_REQUIRE_JSONSCHEMA=1`). Skips gracefully in zero-dependency local runs.

Licensed under the MIT License.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import jsonschema
    import yaml
except ImportError:
    jsonschema = None  # type: ignore[assignment]
    yaml = None  # type: ignore[assignment]

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = REPO_ROOT / "schema"


def _extract_frontmatter_yaml(path: Path) -> str:
    text = path.read_text(encoding="utf-8-sig")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise AssertionError(f"Missing frontmatter opener in {path}")
    for idx in range(1, len(lines)):
        if lines[idx].strip() in ("---", "..."):
            return "\n".join(lines[1:idx])
    raise AssertionError(f"Missing frontmatter closer in {path}")


class TestJsonSchemaConformance(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if jsonschema is None or yaml is None:
            if os.environ.get("SOP_REQUIRE_JSONSCHEMA") == "1":
                raise RuntimeError("SOP_REQUIRE_JSONSCHEMA=1 but jsonschema/pyyaml are not installed.")
            raise unittest.SkipTest("Optional CI dependencies `jsonschema` / `pyyaml` not installed locally.")

    def _load_validator(self, schema_name: str):
        schema = json.loads((SCHEMA_DIR / schema_name).read_text(encoding="utf-8"))
        jsonschema.Draft202012Validator.check_schema(schema)
        return jsonschema.Draft202012Validator(schema)

    def test_all_example_and_template_workspaces_conform(self) -> None:
        validator = self._load_validator("sop-workspace.schema.json")
        files = sorted(
            list((REPO_ROOT / "examples").rglob("sop-workspace.yaml"))
            + [REPO_ROOT / "templates" / "sop-workspace.yaml"]
        )
        self.assertGreaterEqual(len(files), 2)
        for fp in files:
            doc = yaml.safe_load(fp.read_text(encoding="utf-8"))
            validator.validate(doc)

    def test_all_example_sop_frontmatter_conforms(self) -> None:
        validator = self._load_validator("sop-frontmatter.schema.json")
        files = sorted(
            [
                p
                for p in (REPO_ROOT / "examples").rglob("*.md")
                if p.name == "SOP.md" or p.name.endswith(".sop.md")
            ]
            + [REPO_ROOT / "templates" / "master.sop.md", REPO_ROOT / "templates" / "sub.sop.md"]
        )
        self.assertGreaterEqual(len(files), 7)
        for fp in files:
            doc = yaml.safe_load(_extract_frontmatter_yaml(fp))
            validator.validate(doc)

    def test_all_example_and_template_runs_conform(self) -> None:
        validator = self._load_validator("sop-run.schema.json")
        files = sorted(
            list((REPO_ROOT / "examples").rglob("run.yaml"))
            + [REPO_ROOT / "templates" / "run.yaml"]
        )
        self.assertGreaterEqual(len(files), 3)
        for fp in files:
            doc = yaml.safe_load(fp.read_text(encoding="utf-8"))
            validator.validate(doc)

    def test_init_run_output_conforms_to_run_schema(self) -> None:
        if str(REPO_ROOT) not in sys.path:
            sys.path.insert(0, str(REPO_ROOT))
        from sop_md.core.engine import cmd_init_run

        validator = self._load_validator("sop-run.schema.json")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "u.sop.md").write_text(
                '---\nsop_version: "0.3"\nid: shared-step\nkind: sub\ntitle: "Step"\ngate: checkpoint\n---\nBody.\n',
                encoding="utf-8",
            )
            master = root / "SOP.md"
            master.write_text(
                '---\nsop_version: "0.3"\nid: minimal-flow\nkind: master\ntitle: "Minimal"\ngate: auto\n'
                "units:\n  - u.sop.md\n  - u.sop.md\n---\nBody.\n",
                encoding="utf-8",
            )
            rc = cmd_init_run(str(master), "smoke")
            self.assertEqual(rc, 0)
            run_files = list((root / "runs").rglob("run.yaml"))
            self.assertEqual(len(run_files), 1)
            doc = yaml.safe_load(run_files[0].read_text(encoding="utf-8"))
            validator.validate(doc)
            self.assertEqual(doc["artifacts"], {})
            self.assertEqual(set(doc["units"].keys()), {"shared-step", "shared-step__2"})


if __name__ == "__main__":
    unittest.main()
