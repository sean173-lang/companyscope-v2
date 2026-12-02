# Round 2 submission package

This index reflects the instructor's clarification after the Round 1 **KEEP** decision. The original n8n POC and Round 1 materials are preserved. No separate POC recording is required. The package is a bootcamp consulting submission, not a validated deployment or legal opinion.

| Requirement | Deliverable |
| --- | --- |
| Use case | [`mvp/use_case_definition.md`](../mvp/use_case_definition.md) |
| Original n8n POC | [`n8n/workflow.json`](../n8n/workflow.json), [`n8n/workflow_documentation.md`](../n8n/workflow_documentation.md) |
| POC documentation | [`mvp/poc_documentation.md`](../mvp/poc_documentation.md) |
| Working MVP documentation and setup | [`mvp/mvp_documentation.md`](../mvp/mvp_documentation.md) |
| ROI and risk | [`cost_estimation/roi_risk_assessment.md`](../cost_estimation/roi_risk_assessment.md), plus editable [`ROI workbook`](../cost_estimation/companyscope_round2_roi_model.xlsx) |
| EU AI Act | [`compliance/eu_ai_act_compliance.md`](../compliance/eu_ai_act_compliance.md) |
| GDPR | [`compliance/gdpr_documentation.md`](../compliance/gdpr_documentation.md) |
| Strategy | [`mvp/strategic_plan.md`](../mvp/strategic_plan.md) |
| Presentation and live sequence | [`CompanyScope Round 2 PPTX`](../presentation/CompanyScope_Round2_Executive_Presentation.pptx), [`three-minute demo sequence`](../presentation/round2_demo_sequence.md) |
| Required MVP demo recording | **Manual task pending**; follow [`recording script`](../presentation/mvp_demo_recording_script.md) |
| LangSmith evidence | [`langsmith/`](../langsmith/README.md): genuine retained trace metadata and calculated, not billed, token-cost estimates |
| Performance dashboard | [`dashboard/README.md`](../dashboard/README.md): Tableau-ready saved-run, deterministic evaluation and assumption datasets; manual-vs-AI benchmark remains blank |
| Readiness | [`docs/round2_submission_readiness.md`](round2_submission_readiness.md) |
| Round 1 materials | Original Round 1 deck/PDF, Tableau workbook, n8n workflow and decision materials remain in place. |

## Architecture alignment

The original n8n POC sends a one-use opaque authorization capability to a FastAPI execution route. The browser MVP calls the direct authenticated FastAPI research stream. They share the backend research service but are separate execution paths; n8n does not orchestrate normal app research, and there is no LangGraph implementation. See the MVP documentation and readiness checklist for this disclosed alignment gap.

## Measurement boundary

Saved live research examples and retained traces are genuine but limited. Synthetic deterministic evaluation is not human-labelled semantic accuracy. ROI/time-savings inputs remain assumptions; there is no completed manual-versus-MVP measurement. The actual MVP recording and live walkthrough are the remaining manual tasks.
