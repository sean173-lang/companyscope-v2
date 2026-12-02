# Round 2 Business Value Benchmark — Method and Limitations

## Purpose

Compare the time and review effort for one small, preliminary UK corporate due diligence task using (1) manual Companies House research and (2) CompanyScope. This is a bootcamp capstone exercise, not an academic study, legal opinion, production acceptance test, or customer-demand validation.

## Company and fixed scope

- **Company:** Greggs PLC, Companies House number **00502851**.
- **Prior-work check:** the retained saved research reports initially reviewed for the benchmark were Tesco PLC reports. A later user-inspected LangSmith trace corroborates a Greggs PLC run identity, but it does not provide a retained report or independently tie its duration to the benchmark stopwatch result; see the corroboration note below. Before describing this as a new-company test, check the relevant CompanyScope workspace for any prior Greggs profile/run.
- **Manual source starting point:** [official Companies House company profile](https://find-and-update.company-information.service.gov.uk/company/00502851). Official links for filing history, officers, PSC, charges and insolvency are in the [manual checklist](round2_manual_checklist.md).
- **Matching scope:** identity/status; registered office/incorporation date; officers and reported significant control; up to three relevant filings in the preceding 12 months; charge counts/status and up to three recent charge entries; insolvency page state; evidence links and limitations.
- Do not expand either method's scope after reviewing the other method's results.

## Practical timing plan (30–45 minutes)

| Activity | Target time |
| --- | ---: |
| Confirm company identity, workspace history, date window, and blank measurement sheet | 3–5 min |
| Manual research using the official-source checklist | 10–13 min |
| CompanyScope research and matched-tab review | 10–13 min |
| Human evidence/accuracy review and recording results | 7–10 min |
| **Total** | **30–41 min** |

Use the full allocated time if pages or product results are slow. Record actual elapsed time; do not replace it with a target duration. The method budget is a planning aid, not a result.

## Stopwatch and reviewer procedure

1. Before starting either method, open the measurement CSV and enter the benchmark date and researcher/reviewer codes. Do not fill measured fields in advance.
2. If two team members are available, assign one method to each and have them work independently against the same checklist. A third person, or the two researchers together after both stopwatches finish, checks facts against the official pages. If only one person is available, do manual first and CompanyScope second, record this fixed order, and treat recall/order effects as a limitation.
3. For each method, start the stopwatch when the researcher begins the first task. Stop after the required fields and source links have been captured, including time spent waiting for the application/providers. Record start, stop and elapsed minutes in that method's six CSV task rows.
4. Review both sets of notes against Companies House. Count factual opportunities under the shared checklist, then mark each correct, incorrect/entity-mismatched, or unsupported. A plausible but uncited/unverifiable claim is not counted as correct. Use the same fact set for both methods.
5. For each factual item that needs a source, count whether the method supplied a link that opens the relevant official record and supports that item. Do not count a general company homepage as a valid citation for a director or charge record.
6. Start a second stopwatch for human review of each method's output. Stop when the reviewer has finished checking and recording required corrections/qualifications. Record this as review effort, separate from research duration.
7. Record confirmed-empty, unavailable, and not-checked states distinctly. A failure to load is unavailable, not evidence that the register is empty. Preserve relevant limitations.
8. Leave fields blank when not measured or not applicable; do not enter zero unless zero was actually observed. Retain notes sufficient to reproduce the timing and scoring.

## Measures

- **Research duration:** elapsed wall-clock minutes per method, including normal interaction and provider wait for CompanyScope.
- **Factual accuracy:** `correct_facts / fact_opportunities × 100`. The reviewer defines the opportunities from the shared scope; unsupported and wrong-entity claims are not correct. Keep raw counts alongside the percentage. If no opportunities were checked, leave the percentage blank.
- **Evidence coverage:** `factual_items_with_valid_official_link / factual_items_requiring_a_source × 100`. Link presence alone is insufficient; the reviewer checks destination identity and relevance. If the denominator is zero, leave the percentage blank.
- **Human review effort:** stopwatch minutes for source checking, correction and qualification after research. Record correction counts/notes separately where possible.
- **Limitations:** note missing fields, unavailable pages, incomplete register coverage, prior workspace research, order effects and any divergence from the protocol.

## Recorded benchmark result (2 December 2026)

The founder reports manual research of **30 minutes**, automated CompanyScope research of **24 seconds**, **3 minutes** of human review, and a **3.4-minute** combined assisted workflow. This yields **26.6 minutes saved** and an **88.67%** reduction for this task, calculated as 26.6 ÷ 30. The founder also reports that their review found no incorrect or missing information. No fact-opportunity denominator, independent adjudication, evidence-coverage score, or separate manual review duration was recorded, so no factual-accuracy percentage is reported.

This is one company/task (`n=1`) and a user-reported measurement. The founder may be more familiar with the product or workflow than a typical user, creating familiarity/order bias. The results are not independently validated. They do not establish universal accuracy, typical time savings, guaranteed savings, customer acceptance, or performance across law firms. Do not present the review observation as proof of factual correctness.

## Existing evidence to reuse and interpretation boundary

The repository contains a deterministic synthetic corporate research evaluation, saved Tesco runs, and now a user-inspected Greggs LangSmith trace. Trace `329cf833-c718-4b95-8ada-f13379daab7a` records a successful GB `companyscope.round1.corporate_research` run with a 19.194724-second backend duration and seven findings (five labelled supported, two unverified). Its company-name SHA-256 matches lowercase `greggs plc`, corroborating the company identity. The trace's backend duration is distinct from the founder-reported 24-second end-to-end timing. The exact connection between that trace and the timed benchmark execution has not been independently established, so it does not corroborate the benchmark's duration. Two original trace screenshots are preserved under [`../langsmith/screenshots/`](../langsmith/screenshots/). The trace shows no token or cost metadata. Its supported labels are not an accuracy score. The founder-reported benchmark timings are recorded in [`round2_greggs_20261202_results.csv`](round2_greggs_20261202_results.csv). Existing provider usage records include null cost values; do not infer actual spend from trace duration or finding counts.

## How results may be used later

- **Performance dashboard:** show the user-reported durations and derived time reduction prominently with `n=1 company/task`; leave unmeasured quality and evidence-coverage measures blank. Do not present this as a population estimate.
- **ROI model:** use the measured time difference as one scenario input; label €50/hour and 100 checks/month as assumptions and distinguish potential gross labor value from net ROI.
- **Final presentation:** label the timings as founder-reported, show `n=1`, explain the unvalidated quality observation, and do not convert scenario gross value into guaranteed or net savings.
