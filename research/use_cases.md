# Round 1 — Evaluated use cases

## Evaluation method

The assessments below are product-team judgments for POC planning. They are not customer research results. Value and feasibility use High/Medium/Low labels. Risk is residual product risk if implemented as scoped. Validate the assumptions through target-user interviews and a labelled test set.

## Use cases

| Use case | User and job | Value | Feasibility | Risk | POC priority |
| --- | --- | --- | --- | --- | --- |
| Corporate intelligence and evidence-backed company research | Lawyer, knowledge lawyer, or risk professional needs a concise, reviewable picture of one target company from permitted public sources. | High | Medium–High | Medium | **1 — Primary POC** |
| Corporate change detection and monitoring | Lawyer or relationship/risk team needs to know when selected public company facts or filings change. | High | Medium | Medium–High | 2 — Extend after reliable profiles and snapshots |
| Evidence verification and conflicting information detection | Reviewer needs to see whether report claims are supported and where sources disagree. | High | Medium | High | 3 — Build into the POC as a human-review control; expand as a separately evaluated workflow |

### 1. Corporate intelligence and evidence-backed company research — primary POC

**User outcome:** A lawyer researches one company and receives a dated profile and concise report with source-linked claims, explicit unknowns, and a review trail.

**Why this is the primary POC:** It is the central product vision, gives a bounded input/output workflow, and creates the evidence objects needed by monitoring and verification later. Public company sources offer a practical way to test the workflow without client data. The POC can be evaluated for source completeness and reviewer usefulness without making an unsupported promise about legal outcomes or time saved.

**Initial scope:** UK public corporate records for one company per run; source provenance and freshness; human-readable summary; claim statuses `supported`, `conflicting`, `unverified`, and `inference`; reviewer correction. Do not include client onboarding, KYC, private client documents, automated legal advice, or an unreviewed risk score.

**Evaluation measures:** (a) source coverage against a human-prepared checklist, (b) proportion of factual claims with a resolvable citation, (c) citation support rate in human review, (d) unsupported-claim count, (e) time-to-review measured in a user study, and (f) reviewer correction/acceptance rate. Establish a baseline through the study; no baseline or product result is claimed here.

**Data fit:** The committed Ministry of Justice firm-year dataset supports legal-sector EDA and dashboard development but is not a company-profile source. Use permitted Companies House/OpenRegister records for this POC after source terms and retrieval are verified.

### 2. Corporate change detection and monitoring

**User outcome:** A user tracks selected companies and receives source-linked, dated changes with a brief explanation of what changed.

**Why second:** The feature depends on reliable entity identity, source history, and snapshot versioning. CompanyScope already has a versioned persistence foundation, but a single observation cannot prove monitoring quality. It should follow the research-profile POC and use replayable public source snapshots.

**Evaluation measures:** event precision and recall against a human-labelled change set; duplicate-alert rate; source lag; time from source publication to detection; and reviewer dismissal rate. These require a historical labelled set and are not populated by the Round 1 legal-aid extract.

**Risks:** noisy changes, delayed source publication, entity-matching errors, and users treating an unobserved change as proof that nothing changed. Show last checked time and source scope; label no-change results as “no change detected in checked sources.”

### 3. Evidence verification and conflicting information detection

**User outcome:** A lawyer checks whether a report statement is supported and can review conflicting source values without the system hiding disagreement.

**Why third:** It is a core trust requirement and belongs in the primary POC at a basic level, while automated semantic verification needs a carefully labelled evaluation set before users rely on it as a separate feature.

**Evaluation measures:** claim-level citation support precision/recall; conflict detection precision/recall; unresolved rate; reviewer agreement; and false assurance rate. The last measure counts claims the system marks supported when reviewers judge otherwise; it must be reported separately because a false assurance is high impact.

**Risks:** semantic mismatch between source and paraphrase, ambiguous dates/entities, incomplete sources, and false confidence. Preserve exact source quotations only where permitted, keep source identifiers and timestamps, and use `unverified` where evidence is insufficient.

## Stakeholders and metric plan

- **Lawyer/reviewer:** citation support rate, unsupported claims, review time, unresolved claims.
- **Knowledge or research lead:** source coverage, repeatability, freshness, coverage by jurisdiction/source.
- **Practice or risk leader:** false assurance rate, review escalations, monitoring precision.
- **Product owner:** run success/failure, latency, provider use/cost where accurately reported.

The included legal-aid dataset provides seven descriptive sector metrics in `data/processed/legal_aid_stakeholder_metrics.csv`. They describe the public dataset's historical records and should not be presented as POC performance or commercial impact.
