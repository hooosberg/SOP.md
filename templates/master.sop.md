---
sop_version: "0.2"
id: master-flow-template
kind: master
title: "[Template] Master Information-Flow Procedure"
summary: Concise description of trigger, information flow, and final deliverable.
gate: human_signoff
state_file: runs/{run_id}/run.yaml
inputs:
  - raw_input_artifact
outputs:
  - verified_final_deliverable
units:
  - units/example-unit.sop.md
last_verified: "2026-12-05"
---

# [Master Procedure Title]

## 1. Objective & Information Boundary

- **Trigger**: [Condition or upstream event initiating this flow]
- **Initial Inputs**: `raw_input_artifact`
- **Final Deliverables**: `verified_final_deliverable`

## 2. Information-Flow Topology (`run.yaml -> stage`)

1. `01_prepare`: Validate `inputs` and execute `units/example-unit.sop.md`.
2. `02_signoff`: Pause at `human_signoff` gate with verification summary.
3. `03_commit`: Record final receipt/output in `run.yaml` and close run.

## 3. Unit Coupling Matrix

| Stage | Sub-SOP | Required `inputs` | Produced `outputs` | Gate |
| :--- | :--- | :--- | :--- | :--- |
| `01_prepare` | `units/example-unit.sop.md` | `raw_input_artifact` | `verified_final_deliverable` | `human_signoff` |
