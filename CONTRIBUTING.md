# Contributing to `SOP.md`

Thank you for helping refine `SOP.md` as a domain-agnostic open specification for stateful information flows, loosely coupled procedures, and local tacit knowledge.

## Ways to Contribute

1. **Specification Feedback & RFCs**: Open an issue or pull request proposing clarifications to [`SPEC.md`](./SPEC.md), [`schema/sop-frontmatter.schema.json`](./schema/sop-frontmatter.schema.json), or [`schema/sop-workspace.schema.json`](./schema/sop-workspace.schema.json). Keep changes minimal and domain-agnostic.
2. **Cross-Domain Reference Blueprints (`examples/`)**: Contribute generic, framework-level SOP blueprints from underrepresented domains (e.g., legal review, banking compliance, clinical ops, hardware QA, research reproducibility).
3. **Validator & Bridge Tooling (`scripts/`, `skills/`)**: Improve `scripts/sop_cli.py` (must remain pure Python 3.8+ standard library with zero external dependencies) or `skills/sop-runner/SKILL.md`.
4. **Translations & Documentation**: Improve clarity across `README.md`, `README.zh-CN.md`, and `llms.txt`.

---

## Mandatory Pre-PR Checklist

Before submitting any pull request, every contribution **MUST** pass both checks locally:

```bash
# 1. Verify frontmatter contracts, unit links, gates, and RFC 2119 invariants
python3 scripts/sop_cli.py validate .

# 2. Verify zero leaked local paths, secrets, profile IDs, or private emails
python3 scripts/sop_cli.py sanitize .
```

### Privacy & Sanitization Rules
- **No proprietary playbooks or personal data**: Examples in `examples/` MUST be generic, anonymized blueprints.
- **No real paths, credentials, or private emails**: Use synthetic placeholders (e.g., `/Users/<username>/...`, `reviewer@example.com`).
- **Respect Governance Boundaries**: Any irreversible financial, production, legal, or external side-effect unit MUST declare `gate: human_signoff` and comply with [`SAFETY_AND_COMPLIANCE.md`](./SAFETY_AND_COMPLIANCE.md).

---

## Licensing of Contributions

By submitting a pull request to this repository, you agree that your contributions are licensed under the repository's dual-license structure:
- Specification, schema, templates, documentation, and examples: **[CC BY 4.0](./LICENSE-SPEC)**
- Scripts, agent skills, and CI integration tooling (`scripts/`, `skills/`, `action.yml`): **[Apache License 2.0](./LICENSE-CODE)**
