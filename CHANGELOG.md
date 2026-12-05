# Changelog

All notable changes to the `SOP.md` specification and reference tooling will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2026-12-05

### Added
- **Procedural Memory Graph Index (`sop-workspace.yaml` + `schema/sop-workspace.schema.json`)**:
  - `env:` Single Source of Truth for non-secret runtime constants to eliminate cross-file drift.
  - `mounts:` Logical `@alias/...` mounting to decouple physical folder layout from workflow topology.
  - `registry:` Clean colon-free namespace registry enabling many-to-many shared Sub-SOP units (`sop://<key>`).
- **Optional Slot Binding (`bind:`)**: Master SOPs can map domain-native upstream artifact names into shared Sub-SOP input slots while remaining 100% backward-compatible with `v0.1` plain-string unit lists.
- **Episodic Auto-Resume & Memory Consolidation**:
  - Automatic loading of unfinished `runs/*/run.yaml` blockers during sparse intent activation.
  - `[verified: YYYY-MM]` tagging and `<= 12` entry soft-cap decay guidance for `Field Notes` backpropagation.
- **Upgraded Zero-Dependency CLI (`scripts/sop_cli.py`)**: Added `validate-graph` (DAG cycle check, `bind` dataflow verification, `env-ssot` anti-drift lint), `activate`, `impact`, `graph` (Mermaid renderer), and `backprop`.
- **Cross-Domain Multi-Project Example (`examples/multi-project-network/`)**: Demonstrates software release, financial close, and public syndication sharing 4 registered nodes via `sop-workspace.yaml`.
- **Template & Skill Updates**: Added `templates/sop-workspace.yaml` and updated `skills/sop-runner/SKILL.md` for sparse-activation-first execution.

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
