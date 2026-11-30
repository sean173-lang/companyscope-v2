# Round 2 submission readiness

## Rubric source and scope

The original Ironhack Round 2 brief/rubric and a separate Round 2 instructor-feedback file were not present in the repository. A connected Google Drive search for the Ironhack Round 2 rubric, CompanyScope instructor feedback and AI bootcamp deliverables returned no matching files. The checklist below therefore maps every deliverable explicitly named in the Round 2 project instructions and feedback retained in this workspace. It does not claim a line-by-line comparison with an unavailable original rubric. If the instructor's rubric contains different wording or additional mandatory items, that source is needed to confirm exact alignment.

The assessment is proportionate to the bootcamp consulting package. It does not impose external customer interviews, professional legal opinions, production certification, or a live commercial deployment as submission prerequisites.

## Requirement-by-requirement checklist

| Requirement recorded in project brief / feedback | Status | Repository evidence and remaining action |
| --- | --- | --- |
| KEEP decision and refined use case: legal industry, preliminary corporate diligence, medium UK commercial firms with 50–250 employees; Germany future | **Complete** | [`feedback/round1_decision.md`](../feedback/round1_decision.md); [`mvp/use_case_definition.md`](../mvp/use_case_definition.md). Segment is explicitly a hypothesis. |
| Existing n8n POC documented: workflow, authorization boundary, evidence and limitations | **Complete** | [`mvp/poc_mvp_documentation.md`](../mvp/poc_mvp_documentation.md); [`n8n/workflow_documentation.md`](../n8n/workflow_documentation.md); [`n8n/workflow.json`](../n8n/workflow.json), if supplied in the submission checkout. Use the existing saved records in any demo. |
| Working MVP documented: user workflow, capabilities, evidence, human review and limitations | **Complete** | [`mvp/poc_mvp_documentation.md`](../mvp/poc_mvp_documentation.md); [`README.md`](../README.md). |
| Demonstrate the POC/MVP in the final presentation | **Prepared, pending manual verification** | Editable ten-slide deck and speaker notes are in [`presentation/CompanyScope_Round2_Executive_Presentation.pptx`](../presentation/CompanyScope_Round2_Executive_Presentation.pptx). Manually open the app and deck, confirm the saved-profile demo path, and insert genuine screenshots if desired. No new research run is required. |
| Demo recording | **Pending manual measurement or recording** | No recording exists. Record the approved 90-second demo only if the submission asks for a recording. Use [`presentation/round2_demo_sequence.md`](../presentation/round2_demo_sequence.md). |
| Matched manual versus AI-assisted benchmark and performance dashboard | **Pending manual measurement or recording** | The stopwatch method, matching scope, checklists and blank results template are in [`benchmark/`](../benchmark/). Dashboard package is [`dashboard/companyscope_round2_performance.twbx`](../dashboard/companyscope_round2_performance.twbx). Run the manual and assisted case, record elapsed time, human review, factual/evidence checks and limitations. No values are prefilled. |
| CompanyScope performance Tableau dashboard | **Prepared, pending manual verification** | Six-view packaged workbook, datasets and metrics documentation are in [`dashboard/`](../dashboard/README.md). Open the `.twbx` in Tableau and record the rendering check in [`dashboard/round2_dashboard_validation.md`](../dashboard/round2_dashboard_validation.md). |
| LangSmith traces, evaluation cases, token consumption, latency and attributable costs | **Prepared, pending manual verification** | Genuine retained trace IDs and known usage are indexed in [`langsmith/`](../langsmith/README.md). Token costs are calculated estimates, not invoice totals. No LangSmith UI screenshots/export were retained; verify the trace IDs in the connected project if the presentation requires UI evidence. |
| 12-month and 36-month ROI | **Complete** | Conservative, base and optimistic editable assumptions and calculations: [`cost_estimation/round2_roi_scenarios.md`](../cost_estimation/round2_roi_scenarios.md) and [`dashboard/round2_roi_scenarios.csv`](../dashboard/round2_roi_scenarios.csv). Savings, workload, labor rate, setup and recurring costs are assumptions pending measured inputs/quotes. |
| Risk assessment | **Complete** | Risk register with likelihood, impact, mitigation and residual ratings: [`compliance/round2_risk_register.md`](../compliance/round2_risk_register.md). |
| EU AI Act assessment and technical documentation outline | **Prepared, pending manual verification** | Preliminary applicability/risk screen and outline: [`compliance/eu_ai_act_assessment.md`](../compliance/eu_ai_act_assessment.md). Confirm the intended pilot context and check linked official sources before external submission; no professional legal opinion is required for the capstone. |
| GDPR assessment, data flows and preliminary DPIA screening | **Prepared, pending manual verification** | Preliminary assessment: [`compliance/gdpr_data_protection_assessment.md`](../compliance/gdpr_data_protection_assessment.md). Actual controller/processor roles, provider contracts, data locations and retention remain assumptions to verify if a pilot is proposed. |
| Strategic deployment and commercialization plan | **Complete** | Gated POC → supervised pilot → limited deployment, KPIs, market hypothesis and Germany discovery: [`mvp/round2_strategy.md`](../mvp/round2_strategy.md). No pilot or customer commitment is claimed. |
| Executive-friendly README and repository map | **Complete** | [`README.md`](../README.md). |
| Final executive presentation: 10-minute story, Q&A, speaker notes, live demo sequence, editable placeholders | **Prepared, rendered and visually checked** | [`presentation/CompanyScope_Round2_Executive_Presentation.pptx`](../presentation/CompanyScope_Round2_Executive_Presentation.pptx) was rendered through Keynote; all ten slides were inspected. Speaker notes were checked in the editable package. Benchmark, screenshot and final visual-finish slots remain intentionally unfilled. Also see [`presentation/round2_demo_sequence.md`](../presentation/round2_demo_sequence.md). |
| Editable 12/36-month ROI workbook | **Prepared, formula-validated; spreadsheet-app rendering pending** | [`cost_estimation/companyscope_round2_roi_model.xlsx`](../cost_estimation/companyscope_round2_roi_model.xlsx) includes editable assumptions, linked 12/36-month formulas and blank measured-value fields. Formula outputs match the scenario CSV and Markdown; the local Numbers automation bridge did not export a render, so open the workbook once in a spreadsheet app. |
| Preserve Round 1 submission | **Complete** | Round 1 PPTX, PDF and Tableau workbooks were not edited by this completion work. |

## Manual tasks still required

1. Open the ROI `.xlsx` in Excel, Numbers or LibreOffice Calc and confirm the three sheets and formulas display as expected. The installed Numbers automation did not produce a render in this environment.
2. Open the Round 2 `.twbx` in Tableau and complete the visual checks listed in its validation report.
3. Complete the matched manual and CompanyScope research measurement in [`benchmark/`](../benchmark/), including independent human review; enter only actual observations.
4. Sign in to the configured LangSmith project and verify the existing trace IDs. This environment has no LangSmith credential configured, so input/output retention and trace details could not be rechecked during this pass. Capture genuine trace evidence only if needed for the submission.
5. Record the demo if required by the submission instructions. Replace screenshot placeholders only with actual accepted-app captures. The optional final visual makeover remains after the core submission package is accepted.
6. If a different original Ironhack brief exists outside the available repository/Drive sources, compare it against this checklist before submission.

## Offline checks completed

- ROI CSV calculations were recalculated from their inputs and compared with the documented 12/36-month scenarios.
- Round 2 presentation package structure, slide and notes counts, internal relationships, content placeholders and speaker-note coverage were checked offline.
- Local Markdown paths within the Round 2 deliverables were checked for missing targets.
- The repository evaluation harness was rerun with the Python 3.11 virtual environment: frozen historical result 4/9, current original fixture 8/9, expanded synthetic checks 36/36; zero provider/AI calls and no semantic entailment score.
- Official EU materials were checked for the consolidated AI Act amendment/timeline and UK adequacy decision references; the documents remain preliminary assessments, not legal determinations.
- No application code, database, provider integration or Round 1 deliverable was changed. No Companies House, Tavily, OpenAI, LangSmith or database calls were made.
