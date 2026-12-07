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
            p
            for p in (REPO_ROOT / "examples").rglob("*.md")
            if p.name == "SOP.md" or p.name.endswith(".sop.md")
        )
        self.assertGreaterEqual(len(files), 5)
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


if __name__ == "__main__":
    unittest.main()
