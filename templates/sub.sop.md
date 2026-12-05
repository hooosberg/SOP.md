---
sop_version: "0.2"
id: example-unit
kind: sub
title: "[Template] Modular Procedural Unit"
inputs:
  - raw_input_artifact
outputs:
  - verified_final_deliverable
gate: human_signoff
status: active
last_verified: "2026-12-05"
---

# [Unit Title]

## 1. Data Contract (`Inputs` -> `Outputs`)

- **Input (`raw_input_artifact`)**: Expected schema, file type, or precondition.
- **Output (`verified_final_deliverable`)**: Guaranteed structure and location written to `run.yaml`.

## 2. Invariants & Constraints

- Execution **MUST** halt immediately and record a blocker in `run.yaml` if required inputs fail schema or integrity checks.
- Irreversible state transitions **MUST NOT** occur prior to satisfying the declared `gate`.

## 3. Procedure

1. Load `raw_input_artifact` from the path resolved in `run.yaml`.
2. Apply domain transformation rules and validate against Section 2 invariants.
3. Stage `verified_final_deliverable` and record verification metrics.

## 4. Field Notes (Living Tacit Knowledge)

- **[Domain Edge Case]**: Record non-obvious boundary conditions, rounding rules, or operational pitfalls discovered during real-world execution.

## 5. Verification & Revision Log

- [ ] Output schema and control totals verified.
- [ ] Gate condition satisfied (`run.yaml` updated).

| Date | Revision | Field Lesson Recorded |
| :--- | :--- | :--- |
| 2026-12-05 | v0.2 | Initial unit contract established. |
