# Round 2 submission package

This index reflects the instructor's clarification after the Round 1 **KEEP** decision. The original n8n POC and Round 1 materials are preserved. No separate POC recording is required. The package is a bootcamp consulting submission, not a validated deployment or legal opinion.

| Requirement | Deliverable |
| --- | --- |
| Use case | [`mvp/use_case_definition.md`](../mvp/use_case_definition.md) |
| Original n8n POC | [`n8n/workflow.json`](../n8n/workflow.json), [`n8n/workflow_documentation.md`](../n8n/workflow_documentation.md) |
| POC documentation | [`mvp/poc_documentation.md`](../mvp/poc_documentation.md) |
| Working MVP documentation and setup | [`mvp/mvp_documentation.md`](../mvp/mvp_documentation.md) |
| Benchmark, ROI and risk | [`Greggs benchmark method/results`](../benchmark/round2_business_value_methodology.md), [`consolidated ROI/risk`](../cost_estimation/roi_risk_assessment.md), and editable [`ROI workbook`](../cost_estimation/companyscope_round2_roi_model.xlsx) |
| EU AI Act | [`compliance/eu_ai_act_compliance.md`](../compliance/eu_ai_act_compliance.md) |
| GDPR | [`compliance/gdpr_documentation.md`](../compliance/gdpr_documentation.md) |
| Strategy | [`mvp/strategic_plan.md`](../mvp/strategic_plan.md) |
| Presentation and live sequence | [`CompanyScope Round 2 PPTX`](../presentation/CompanyScope_Round2_Executive_Presentation.pptx), [`three-minute demo sequence`](../presentation/round2_demo_sequence.md) |
| Required MVP demo recording | **Manual task pending**; follow [`recording script`](../presentation/mvp_demo_recording_script.md) |
| LangSmith evidence | [`langsmith/`](../langsmith/README.md): retained trace metadata, two original Greggs screenshots, and calculated/not-billed token estimates for prior Tesco runs; no Greggs token or cost claim |
| Performance dashboard | [`dashboard/README.md`](../dashboard/README.md): updated Tableau workbook, seven-view dataset, user-reported Greggs benchmark, separately reported LangSmith backend duration, and deterministic/ROI evidence |
| Readiness | [`docs/round2_submission_readiness.md`](round2_submission_readiness.md) |
| Round 1 materials | Original Round 1 deck/PDF, Tableau workbook, n8n workflow and decision materials remain in place. |

## Architecture alignment

The original n8n POC sends a one-use opaque authorization capability to a FastAPI execution route. The browser MVP calls the direct authenticated FastAPI research stream. They share the backend research service but are separate execution paths; n8n does not orchestrate normal app research, and there is no LangGraph implementation. See the MVP documentation and readiness checklist for this disclosed alignment gap.

## Measurement boundary

The founder-reported Greggs result is one company/task (n=1), is not independently validated and may be affected by familiarity bias. A LangSmith trace independently corroborates company identity and records a 19.194724-second backend duration, but the exact link to the 24-second timed end-to-end benchmark is unverified. Neither trace finding dispositions nor the user's no-issues observation establish accuracy. The €50/hour and 100 checks/month ROI inputs are assumptions; gross labor value is distinct from cost-adjusted net ROI. Synthetic deterministic evaluation is not semantic accuracy. The actual MVP recording, live walkthrough and Tableau visual check remain manual tasks.
