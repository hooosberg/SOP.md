# Governance, Safety & Integrity Charter (`SOP.md`)

`SOP.md` is a domain-agnostic specification for structuring **human-governed information flows and local operational procedures** across finance, engineering, administration, and general operations.

All compliant `SOP.md` workflows, bridges, and runtimes **MUST** uphold four foundational guardrails:

1. **Mandatory Human Sign-Off on Irreversible Actions (`human_signoff`)**: Whenever a procedure involves financial settlement, production system mutation, legal commitment, destructive deletion, or external publication, AI execution **MUST** halt at a verified `staged` state until an authorized human signs off.
2. **Zero Embedded Secrets**: `.sop.md` and `run.yaml` files **MUST NEVER** store passwords, private keys, bearer tokens, session cookies, or unredacted personal/customer PII. Environment references MUST use abstract logical aliases only.
3. **Zero Control or Compliance Bypass**: Compliant SOPs **MUST NEVER** instruct an agent to circumvent authentication gates, audit trails, access controls, rate limits, or anti-abuse challenges. When blocked by a permission or verification boundary, the unit **MUST** halt cleanly and escalate to a human operator.
4. **Clean-Room Procedural Documentation**: Publicly shared Sub-SOP templates document abstract data contracts, invariants, and operator checklists—never proprietary third-party source code or confidential organizational records.
