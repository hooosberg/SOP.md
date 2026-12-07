# Contributing to `SOP.md`

Thank you for helping refine `SOP.md` as a domain-agnostic open specification for stateful information flows, loosely coupled procedures, and local tacit knowledge.

## Ways to Contribute

1. **Specification Feedback & RFCs**: Open an issue or pull request proposing clarifications to [`SPEC.md`](../SPEC.md), [`schema/sop-frontmatter.schema.json`](../schema/sop-frontmatter.schema.json), or [`schema/sop-workspace.schema.json`](../schema/sop-workspace.schema.json). Keep changes minimal and domain-agnostic.
2. **Cross-Domain Reference Blueprints (`examples/`)**: Contribute generic, framework-level SOP blueprints from underrepresented domains (e.g., legal review, banking compliance, clinical ops, hardware QA, research reproducibility).
3. **Core Kernel & Bridge Tooling (`sop_md/`, `skills/`, `integrations/`)**: Improve [`sop_md/`](../sop_md/) (`core/` kernel must remain zero-dependency Python 3.8+ stdlib with zero host-protocol coupling) or [`skills/sop-runner/SKILL.md`](../skills/sop-runner/SKILL.md).
4. **Translations & Documentation**: Improve clarity across [`README.md`](../README.md), [`docs/README.zh-CN.md`](./README.zh-CN.md), and [`llms.txt`](../llms.txt).

---

## Mandatory Pre-PR Checklist

Before submitting any pull request, every contribution **MUST** pass both checks locally:

```bash
# 1. Verify frontmatter contracts, unit links, gates, and RFC 2119 invariants
python3 -m sop_md validate .

# 2. Verify zero leaked local paths, secrets, profile IDs, or private emails
python3 -m sop_md sanitize .
```

### Privacy & Sanitization Rules
- **No proprietary playbooks or personal data**: Examples in `examples/` MUST be generic, anonymized blueprints.
- **No real paths, credentials, or private emails**: Use synthetic placeholders (e.g., `/Users/<username>/...`, `reviewer@example.com`).
- **Respect Governance Boundaries**: Any irreversible financial, production, legal, or external side-effect unit MUST declare `gate: human_signoff` and comply with [`SAFETY_AND_COMPLIANCE.md`](./SAFETY_AND_COMPLIANCE.md).

---

## Licensing of Contributions

By submitting a pull request to this repository, you agree that your contributions are licensed under the repository's **[MIT License](../LICENSE)** (covering the specification, schemas, templates, examples, reference CLI, tests, agent skills, and CI/hook integrations).
