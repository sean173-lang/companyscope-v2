# Evaluated CompanyScope use cases

## Decision context

Target users are commercial lawyers and research/knowledge teams at medium-sized firms (50–250 employees). This target is a project assumption and must be validated with firms. The public dataset is an aggregate Companies House register series; it offers context, not evidence of user demand or product performance.

| Use case | User need | POC fit | Main value hypothesis | Key risk / acceptance test |
| --- | --- | --- | --- | --- |
| **1. Corporate intelligence and evidence-backed company research — recommended primary POC** | Identify the correct legal entity and produce a dated, source-linked profile with findings and uncertainty labels. | Strong: existing UK research flow, saved profiles, snapshots, findings, sources and reports. | A reviewer can inspect provenance and distinguish supported, conflicting, unverified and inferred statements in one workflow. | Entity mismatch or unsupported analysis. Lawyers compare output to a reference pack; source links and verification states must be reviewable. |
| **2. Corporate change detection and monitoring — secondary** | Detect meaningful changes to a saved company's status or public record and explain the evidence and timing. | Medium: persistent snapshots and comparison logic exist; monitoring cadence and change taxonomy need validation. | Prioritized changes could help users revisit profiles when source records move. | False alerts, missed changes, stale data and noisy events. Test against dated source snapshots and reviewer-labelled relevance. |
| **3. Evidence verification and conflicting information detection — secondary** | Surface when sources disagree, claims lack sufficient support, or a conclusion is inference. | Medium: explicit verification states and source relationships exist; evaluation quality needs evidence-labelled tests. | Clear uncertainty may improve reviewability and reduce unsupported assertions. | Model may overstate certainty or overlook contradictory evidence. Require claim-level references, seeded conflict cases and lawyer adjudication. |

## Recommendation

Start with **corporate intelligence and evidence-backed research**. It gives the other use cases a concrete foundation: a selected legal entity, captured sources, dated profile and reviewable findings. Add monitoring after profile quality and update cadence are accepted. Treat conflict detection as a quality capability throughout, then evaluate it against a labelled set before making an accuracy claim.

## POC boundaries and success criteria

The initial UK POC should demonstrate an authenticated researcher selecting an exact Companies House entity, submitting research, retrieving a saved report, opening evidence, and seeing explicit uncertainty states. It should not recommend legal action or replace professional review. Acceptance requires source attribution, reproducible saved output, workspace authorization checks, failure visibility and human review. Any quantitative quality thresholds should be agreed with the participating firm before evaluation; none are invented here.
