# GDPR documentation — preliminary data-protection assessment

**Assessment date:** 30 November 2026 · **Status:** bootcamp data-flow and DPIA screening, not legal advice or an approved processing record. Confirm actual hosting regions, vendor contracts, retention configuration and customer roles before a pilot.

## Likely personal data and data subjects

Company profiles can include named directors/officers and reported persons with significant control, plus their public roles, appointment/cessation dates and registry references. User account identifiers, workspace membership, research requests, questions and operational logs may also be personal data. The product's registry capture is designed to omit residential addresses and dates of birth; do not add them to a client research context. Public availability does not remove data protection duties.

## Data flow and role hypothesis

| Stage | Data and purpose | Current design/evidence | Preliminary role/decision |
| --- | --- | --- | --- |
| User and workspace access | Authentication identifier, selected workspace, company selection, research authorization | Supabase identity and authenticated backend/workspace context; company data is workspace-scoped | The law firm likely controls matter research; CompanyScope likely processes workspace research on its instructions. Each party may separately control its own account, billing, security and service administration data. Confirm by purpose. |
| Registry retrieval | Company number; official company and governance/filing/risk observations | Companies House for UK registry data; captured fields are versioned with source/coverage metadata | Registry is an authoritative public source for its records; controller must still determine lawful purpose, minimization and transparency. |
| Public web search | Selected company identity/search terms; retrieved evidence excerpt | Tavily called server-side; raw excerpts are used transiently for research and are not retained in report persistence according to workflow docs | Assess Tavily's role/terms and whether query data is personal or confidential in the actual request. Avoid matter/client names in queries. |
| AI analysis | Bounded registry facts and web excerpts; generated report/findings | One OpenAI request in main research path; Responses call uses `store=false`; actual provider retention/region is contract-dependent and must be verified | Confirm processor/controller roles, DPA, retention, training use, subprocessor chain, data region and transfer basis. Do not infer from `store=false` alone that no provider logs exist. |
| Persistence | Company profile, snapshots, governance, filings, charges, reports, findings/source metadata and provider usage | PostgreSQL/Supabase with workspace IDs and RLS; raw web excerpt and quote text are not stored; Q&A conversation is currently held in frontend session state rather than persistent history | CompanyScope/Supabase relationship and operating model need written controller/processor/subprocessor terms and technical verification. Establish a retention and deletion schedule. |
| Optional orchestration | One-time research capability; workflow execution metadata | n8n receives an opaque short-lived capability, not the Supabase JWT or provider secrets; previous retention test found payloads can remain until hard-pruning | If enabled, document hosting/control, execution retention, access, deletion and commercial terms; disable or sanitize stored execution payloads for the pilot. |
| Observability | Trace ID/status, timing, usage and limited run metadata | Saved trace evidence includes no raw excerpts; one record uses hashed company name. Verify deployed instrumentation/configuration on every path, including Ask. | Treat trace metadata as potentially linkable business data; set access and retention and review regional processing. |

The table reflects repository documentation and saved evidence, not a live inspection of vendor accounts or production settings. A browser session may also hold report/question text in memory; browser and server logs require separate review.

## Lawful basis and transparency

For a law firm's matter research, **legitimate interests may be a candidate basis**, but it is a controller decision and requires a documented purpose, necessity and balancing assessment (LIA). Contract or legal obligation may apply to some separate processing depending on the specific service relationship and professional duties. Do not treat “public register” or “the AI needs it” as a lawful basis. CompanyScope's own security, account and billing purposes need their own basis and notice. [ICO legitimate interests guidance](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/lawful-basis/a-guide-to-lawful-basis/legitimate-interests), [GDPR Articles 5–6](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/)

Give affected individuals appropriate information about controller, purpose, categories, source, lawful basis, recipients, transfers, retention and rights. Where data was obtained from a public register or other source rather than directly from the person, assess the applicable indirect-collection notice requirements and any lawful exception. Provide user-facing transparency about AI-generated analysis and human review.

## Data minimization, security and retention

- Keep registry capture limited to due-diligence-relevant company and role information; do not collect residential addresses, full dates of birth, personal identifiers, or extra sensitive details unless a documented lawful purpose makes a field necessary.
- Avoid placing privileged matter content, client names, or special-category/criminal-offence data in public provider requests. Use public company identifiers and minimize free-text prompts.
- Preserve workspace authorization/RLS, restricted runtime role, encrypted transport, backend-only provider credentials, safe error logging and sanitized provider usage. Verify controls in isolated tests before pilot data.
- The repository describes persistent historical reports/snapshots but does not establish a complete customer-facing retention schedule or verified vendor deletion schedule. Set retention periods by record category, legal-hold exceptions, backup lifecycle and deletion/export process before a pilot; do not state “deleted” until verified across PostgreSQL, logs, n8n and subprocessors.
- Keep source link and captured/retrieved dates for accuracy; establish correction/annotation procedures when a registry source is corrected or a data subject challenges a derived statement.

## Data-subject rights and operational handling

Prepare a route to receive, authenticate, log and answer access, rectification, erasure, restriction, objection and portability requests, and complaints, within applicable statutory limits. Evaluate rights and exemptions case by case, including legal-claims recordkeeping; do not assume public-source personal data is exempt. Correct the source record with the registry where needed, and separately assess correction/annotation/deletion of CompanyScope copies and derived statements. [ICO rights guidance](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/individual-rights/), [European Commission overview of GDPR rights](https://commission.europa.eu/law/law-topic/data-protection/information-individuals_en)

## Providers, processors and international transfers

Create a subprocessor inventory for Supabase/hosting, OpenAI, Tavily, LangSmith (if enabled), n8n and any infrastructure/logging provider. Confirm each vendor's role, Article 28-equivalent terms, breach assistance, deletion, onward processors, data location, support access and whether prompts/traces are used to train models. A processor arrangement requires appropriate binding terms and authorization for subprocessors. [ICO controller/processor guidance](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/controllers-and-processors/controllers-and-processors/what-are-controllers-and-processors/), [processor contracts](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/accountability-and-governance/contracts-and-liabilities-between-controllers-and-processors-multi/)

**UK GDPR:** map any restricted transfer to a separate recipient outside the UK; use a current adequacy regulation or appropriate safeguards such as the UK IDTA/Addendum, with a transfer risk assessment where required. Verify the actual endpoints and onward transfers. [ICO international transfers guide](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/international-transfers/a-brief-guide-to-international-transfers/)

**EU GDPR:** it applies to processing in the context of an EU establishment, and can apply to a non-EU controller/processor when processing relates to offering services to or monitoring people in the Union. A German law firm's use and data processing must be assessed on the actual facts. The EU renewed the UK adequacy decision for relevant transfers on 19 December 2025; verify its current scope/validity and any exception before relying on it. It does not resolve transfers from the UK to OpenAI or other third countries. [GDPR Article 3](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/), [Commission Implementing Decision (EU) 2025/2574](https://eur-lex.europa.eu/eli/dec_impl/2025/2574/oj/eng)

## Preliminary DPIA screening

The system uses innovative AI, combines information from more than one source, and can summarize facts about identifiable directors/PSC. The current bootcamp evidence does not show large-scale monitoring, special-category data use, solely automated significant decisions or profiling of individuals. On that limited record, an automatic DPIA trigger is not established. However, the combination of AI/new technology with matching/combining public records and potential person-level evaluation makes a **documented DPIA screening essential before a supervised pilot; completing a proportionate DPIA is prudent**. A DPIA becomes mandatory if the actual processing is likely to result in high risk under applicable law. Re-screen if user base, volume, data categories, person-level analysis or decision impact expands. [ICO: when a DPIA is required and risk indicators](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/accountability-and-governance/data-protection-impact-assessments-dpias/when-do-we-need-to-do-a-dpia/)

### DPIA screening record (bootcamp)

| Question | Preliminary answer |
| --- | --- |
| Purpose | Preliminary public-source corporate due diligence and reviewer preparation. |
| Necessity/proportionality | Plausible for the test workflow; not yet validated against a manual baseline. Minimize personal data and use only relevant fields. |
| People/data | Company officers and reported controllers; workspace users; public records and user questions. No residential address/date of birth intended. |
| Scale/monitoring | No evidence of large-scale or continuous person monitoring in the saved run evidence; pilot scale not yet set. |
| Automated effects/profiling | Not intended to make decisions or score natural persons. Monitor for foreseeable repurposing and prevent person-level risk scores. |
| Main harms | Incorrect attribution, stale or unsupported adverse inference, privacy exposure, unfair reputational harm, over-reliance, cross-workspace disclosure. |
| Controls | Exact company identity, source references, coverage/freshness, uncertainty, minimized context, access controls and qualified human review. |
| Decision | Screening only. Controller must document whether the pilot's actual volume/context meets the high-risk threshold; complete full DPIA if it does, and consider completing one before pilot regardless. |

## Open items before pilot

1. Name the controller(s), processor(s), subprocessor chain and responsible privacy contact.
2. Complete the LIA and indirect-source privacy notice assessment; publish user/data-subject contact and rights route.
3. Verify provider DPAs, training/retention settings, regions, subprocessors and transfer instruments from current contracts—not marketing pages alone.
4. Agree a retention/deletion schedule covering database snapshots, reports, backups, logs, n8n and trace records.
5. Complete the DPIA screen with the actual pilot scale and decide/document whether a full DPIA is required.

This assessment is a practical design aid for the capstone. It is not a legal determination or a substitute for the controllers' own assessment.
