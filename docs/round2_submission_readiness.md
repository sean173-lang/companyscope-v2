# Round 2 submission readiness — clarified requirements

This checklist follows the instructor's latest clarification after the Round 1 **KEEP** decision. The original n8n POC remains unchanged; a separate POC recording or POC improvement is not required. This is a bootcamp consulting package, not a fully validated deployment.

| Mandatory deliverable | Status | Repository location / outstanding action |
| --- | --- | --- |
| Use case definition | **Complete** | [`mvp/use_case_definition.md`](../mvp/use_case_definition.md) |
| Original Round 1 n8n POC | **Complete; preserved** | [`n8n/workflow.json`](../n8n/workflow.json), [`n8n/workflow_documentation.md`](../n8n/workflow_documentation.md). No modifications required. |
| Short POC documentation | **Complete** | [`mvp/poc_documentation.md`](../mvp/poc_documentation.md) |
| Working MVP | **Complete; architecture approved by instructor** | React/FastAPI application in `frontend/` and `backend/`. It researches through a direct browser-to-FastAPI route connected to the research engine. Tejal confirmed this architecture is acceptable when it demonstrates the required functionality and connects to the research engine. The n8n POC remains a separate path to the same backend service; no LangGraph implementation is used. |
| MVP documentation: accurate install/config/run instructions | **Complete** | [`mvp/mvp_documentation.md`](../mvp/mvp_documentation.md) |
| MVP demo recording (2–5 minutes) | **Pending manual recording** | Script and capture checklist: [`presentation/mvp_demo_recording_script.md`](../presentation/mvp_demo_recording_script.md). Record an actual application walkthrough; no recording has been fabricated. |
| Manual-versus-CompanyScope business-value benchmark | **Complete; user-reported, n=1** | Greggs PLC, 2 Dec 2026: 30 minutes manual, 24 seconds automated, 3 minutes review, 3.4 minutes combined, 26.6 minutes saved (88.67%). See [`benchmark/round2_business_value_methodology.md`](../benchmark/round2_business_value_methodology.md) and [`results data`](../benchmark/round2_greggs_20261202_results.csv). Quality was not independently validated; no accuracy percentage is reported. |
| ROI and risk assessment | **Complete; Excel display visually verified** | Consolidated [`cost_estimation/roi_risk_assessment.md`](../cost_estimation/roi_risk_assessment.md) and editable [`Excel model`](../cost_estimation/companyscope_round2_roi_model.xlsx). The user confirmed the displayed 12-/36-month costs, gross values and net ROI; changing an assumption to verify interactive recalculation remains unconfirmed. €26,600 potential annual gross value assumes €50/hour and 100 checks/month. |
| EU AI Act compliance assessment | **Complete as preliminary bootcamp assessment** | [`compliance/eu_ai_act_compliance.md`](../compliance/eu_ai_act_compliance.md). Not legal advice, certification or a final deployment classification. |
| GDPR documentation | **Complete as preliminary assessment** | [`compliance/gdpr_documentation.md`](../compliance/gdpr_documentation.md). Actual roles, contracts, retention and regions remain to be confirmed for any pilot. |
| Strategic plan | **Complete** | [`mvp/strategic_plan.md`](../mvp/strategic_plan.md), supported by [`mvp/round2_strategy.md`](../mvp/round2_strategy.md). |
| Presentation PDF or PPTX | **Prepared; recording/demo still manual** | Editable [`presentation/CompanyScope_Round2_Executive_Presentation.pptx`](../presentation/CompanyScope_Round2_Executive_Presentation.pptx) highlights the measured user-reported n=1 time difference and separates gross value from illustrative net ROI. Speaker notes retain limitations and the three-minute live MVP demo allocation. Open and rehearse before submission. |
| Tableau business-value dashboard and data | **Complete; final workbook visually verified by user** | The user confirmed the approved [`dashboard/companyscope_round2_performance.twbx`](../dashboard/companyscope_round2_performance.twbx) opens successfully in Tableau Desktop and approved it for submission. It contains seven filtered charts and the 28-row dataset at [`companyscope_performance_dashboard_data.csv`](../dashboard/companyscope_performance_dashboard_data.csv). Minor text wrapping may occur at reduced dashboard sizes; see [`dashboard/round2_dashboard_validation.md`](../dashboard/round2_dashboard_validation.md). Rebuild instructions are in [`dashboard/round2_tableau_desktop_build_instructions.md`](../dashboard/round2_tableau_desktop_build_instructions.md). |
| LangSmith execution evidence | **Trace verified; attribution limitation disclosed** | User-inspected Greggs trace `329cf833-c718-4b95-8ada-f13379daab7a`, screenshots and sanitized metadata are in [`langsmith/`](../langsmith/). Identity hash matches lowercase `greggs plc`; the 19.194724-second backend duration is distinct from the user-reported 24-second end-to-end timing, and exact run linkage is unverified. No token usage or cost is claimed. |
| All original Round 1 materials | **Complete; preserved** | Original deck/PDF, Tableau workbook, n8n workflow and decision materials remain in their Round 1 locations. |

## Instructor architecture approval

Tejal confirmed: “As long as the MVP demonstrates the required functionality and connects to the research engine, using React and FastAPI instead of n8n for the MVP workflow is absolutely fine.” The app's direct `POST /api/v1/research/stream` route is therefore accepted; there is no outstanding architecture-compliance blocker. The original n8n POC remains a separate, unchanged one-use path to the same backend research service. No LangGraph flow is present.

## Minimum remaining manual work

1. Sign in, open an existing saved company profile and record the 2–5 minute walkthrough using [`presentation/mvp_demo_recording_script.md`](../presentation/mvp_demo_recording_script.md).
2. Open/rehearse the updated PPTX; use the existing saved profile for the three-minute live demonstration. No separate n8n POC recording is needed.
No customer interview, professional legal opinion, production certification, fabricated benchmark result or separate POC demonstration is required by this clarified package.
