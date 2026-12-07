# Changelog

All notable changes to the `SOP.md` specification and reference tooling will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
Detailed sanitized field-testing & fuzz-verification reports for each release are tracked in [`ITERATION_LOG.md`](./ITERATION_LOG.md).

## [0.3.3] - 2026-12-07

### Added
- **Zero-Dependency Conformance & Monkey Fuzz Suite (`tests/test_sop_cli.py`)**: Added 11 stdlib `unittest` suites covering 500-round YAML/frontmatter fuzzing, 500-line malformed/binary `trails.log` fuzzing, 300-sequence randomized routing state-machine invariants, and filesystem traps, wired into GitHub Actions CI and PyPI pre-publish gates.
- **Sanitized Iterative Engineering Log (`ITERATION_LOG.md`)**: Decoupled per-release empirical testing reports from the core `README.md` / `README.zh-CN.md` conceptual overview.
- **Upward Workspace Auto-Discovery & Filtering**: Workspace commands now accept directory paths or default to `.` (walking upward to locate `sop-workspace.yaml`), `trail` accepts both 3-arg and 4-arg forms (plus `--local`), and `smell` adds `--target` and `--limit` filters.

### Fixed & Changed
- **Thin Anchor Inheritance (`extends:`)**: `load_workspace()` now propagates inherited parent `masters`, accepts scalar or list `extends:` values, flags missing `extends:` targets in `validate-graph`, and defaults Thin Anchor `trail` writes to the inherited hub `trails.log`; updated `schema/sop-workspace.schema.json` to allow `anyOf: [masters, extends]`.
- **Routing Chronology & Post-Veto Recovery (`evaluate_trails`)**: Tracked `(date, sequence)` ordering so same-day transitions (`x -> +`, `+ -> x`, `~ -> +`) evaluate deterministically, cleared residual `-2.5` negative score debt and superseded cooldown/precondition gates when a newer verified `+` supersedes `x`/`~`, surfaced latest `!` incidents explicitly, and guarded calendar parsing against invalid dates.
- **Ceremony Pruning & Performance**: Removed the full-directory `ws_dir.rglob("*")` scan from `activate`, capped default `activate` active-trail display to top 10 (`--all-trails` for full list), made `inputs`/`outputs` optional on guardrail `kind: sub` contracts and `state_file` optional on single-session `kind: master` contracts, fixed `backprop` to insert inside `## Field Notes`, and exempted URLs from `[ENV-SSOT]` warnings.

## [0.3.2] - 2026-12-07

### Changed
- **Always-Latest Scholarly DOI (`Concept DOI`)**: Updated all repository badges, `CITATION.cff`, `SPEC.md`, `llms.txt`, and BibTeX snippets from the version-pinned `v0.2.1` DOI (`10.5281/zenodo.24857582`) to the CERN Zenodo Concept DOI (`10.5281/zenodo.24857581`), which always resolves to the latest release (`v0.3.2` archived at `10.5281/zenodo.24921413`).
- **Permanent Source Archival (Software Heritage / UNESCO-INRIA)**: Registered `hooosberg/SOP.md` in Software Heritage (`v0.3.2` snapshot `swh:1:snp:c36b0d6d6e777f5fba71aa15f3fa6249809844ec`), added the SWH badge across `README.md` and `README.zh-CN.md`, and recorded the SWHID in `CITATION.cff`.
- **Official Ecosystem Distribution (PyPI & GitHub Marketplace)**: Published the zero-dependency `sop-md` CLI package to PyPI (`https://pypi.org/project/sop-md/`, installable via `uvx sop-md` / `pip install sop-md`) via OIDC Trusted Publishing (`.github/workflows/publish-pypi.yml`), and published `SOP.md Validator & Sanitizer` (`action.yml`) to the GitHub Marketplace (`AI Assisted` & `Code quality`).

## [0.3.1] - 2026-12-05

### Added
- **Atomic `trails.log` Writes & Precondition Gates**: Upgraded `sop_cli.py trail` to single-write `O_APPEND` with newline guard, target-slug normalization, pipe sanitization, `--until YYYY-MM-DD`, and repeatable `--req <cond>` precondition gates with `[TRAIL-LINT]` validation.
- **Zero-Dependency Packaging & Comparison Matrix**: Added `pyproject.toml` (`uvx --from git+https://github.com/hooosberg/SOP.md sop-md ...`), GitHub Action `action.yml`, and architectural comparison tables clarifying how `SOP.md` complements `MCP`, `SKILL.md`, `AGENTS.md`, `run_workflow`, `gh-aw`, and `agent-sop`.

## [0.3.0] - 2026-12-05

### Added
- **Stigmergic Trail Layer (`trails.log` + Read-Time Half-Life Evaporation)**:
  - Introduces an append-only 5-symbol pheromone trail format (`+` positive trail, `-` mild friction, `x` hard inhibit / Negative Procedural Memory, `~` refractory cooldown `until:YYYY-MM-DD`, `!` zero-penalty transient incident) inspired by slime-mold (*Physarum*) flow networks and ant-colony stigmergy.
  - Eliminates manual float tuning and multi-file YAML churn while keeping static station `.sop.md` contracts untouched.
- **Lazy Workspace Inheritance (`extends:`)**:
  - `sop-workspace.yaml` now supports inheriting parent hubs (`env`, `mounts`, `registry`, and `trails.log`) via relative paths with cycle protection and local child overrides.
- **CLI Stigmergy Commands (`scripts/sop_cli.py`)**:
  - Added `trail` (1-line append-only footprint logger) and `smell` (live decayed routing report across Active / Cooldown / Inhibited / Regrown Grass states); integrated live trail smelling directly into `activate` and `.log` coverage into `sanitize`.
- **Archival DOI**:
  - Registered CERN Zenodo DOI (`10.5281/zenodo.24857582`).

## [0.2.0] - 2026-12-05

### Added
- **Core Specification (`SPEC.md`)**: Plain-text, domain-agnostic standard for stateful information flows, loosely coupled `master`/`sub` contracts (`inputs` -> `gate` -> `outputs`), and multi-project **Procedural Memory Graphs**.
- **Workspace Memory Graph Index (`sop-workspace.yaml` + `schema/sop-workspace.schema.json`)**:
  - `env:` Single Source of Truth for non-secret runtime constants to eliminate cross-file drift.
  - `mounts:` Logical `@alias/...` mounting to decouple physical folder layout from workflow topology.
  - `registry:` Clean namespace registry enabling many-to-many shared Sub-SOP units (`sop://<key>`).
- **Frontmatter Contract Schema (`schema/sop-frontmatter.schema.json`)**: Draft 2020-12 schema validating `master` (`triggers`, `units`, optional `bind:` slot mapping) and `sub` contracts.
- **Episodic Auto-Resume & Memory Consolidation**: Structured `runs/*/run.yaml` auto-resume during intent activation, plus `[verified: YYYY-MM]` tagging and `<= 12` entry consolidation cap for `Field Notes`.
- **Zero-Dependency CLI (`scripts/sop_cli.py`)**: Pure Python 3 standard library `validate`, `validate-graph` (DAG cycle check, `bind` dataflow verification, `env-ssot` anti-drift lint), `activate`, `impact`, `graph`, `backprop`, `sanitize`, and `init-run`.
- **Drop-In Agent Bridge (`skills/sop-runner/SKILL.md`)**: `agentskills.io`-compatible skill supporting sparse activation, auto-resume, and `Field Notes` backpropagation.
- **Cross-Domain Reference Blueprints (`examples/`)**: `multi-project-network/`, `financial-reconciliation/`, `release-governance/`, and `information-syndication/`.
- **Governance, Discovery & CI**: `SAFETY_AND_COMPLIANCE.md`, `llms.txt`, `CITATION.cff`, `CONTRIBUTING.md`, GitHub Actions CI, and dual licensing (`CC BY 4.0` + `Apache-2.0`).
