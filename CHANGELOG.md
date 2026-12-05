# Changelog

All notable changes to the `SOP.md` specification and reference tooling will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-05

### Added
- **Core Specification (`SPEC.md`)**: Domain-agnostic information-flow model separating `MCP` (interfaces), `SKILL.md` (atomic capabilities), and `SOP.md` (stateful information flow, loose coupling, governance gates, and local tacit knowledge).
- **JSON Schema (`schema/sop-frontmatter.schema.json`)**: Draft 2020-12 schema validating `master` and `sub` frontmatter contracts (`inputs`, `outputs`, `gate`, `state_file`, `units`).
- **Drop-In Agent Bridge (`skills/sop-runner/SKILL.md`)**: `agentskills.io`-compatible skill enabling existing AI coding and desktop agents to execute, resume, and co-evolve `SOP.md` workflows.
- **Reusable Templates (`templates/`)**: Starter templates for `master.sop.md`, `sub.sop.md`, and `run.yaml`.
- **Cross-Domain Reference Examples (`examples/`)**:
  - `financial-reconciliation/` (Finance & Accounting)
  - `release-governance/` (Software Engineering)
  - `information-syndication/` (Cross-System Operations)
- **Zero-Dependency CLI (`scripts/sop_cli.py`)**: Pure Python 3 standard library `validate`, `sanitize`, and `init-run` commands.
- **Governance, Discovery & Citation Metadata**: `SAFETY_AND_COMPLIANCE.md`, `llms.txt`, `CITATION.cff`, `CONTRIBUTING.md`, GitHub Actions CI (`.github/workflows/validate.yml`), and dual licensing (`CC BY 4.0` + `Apache-2.0`).
