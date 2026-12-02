# EU AI Act compliance — preliminary applicability and classification

**Assessment date:** 30 November 2026 · **Purpose:** bootcamp screening for the described CompanyScope use case, not legal advice, a conformity assessment or a binding classification decision. Reassess against the final intended purpose, provider/deployer contracts and current law before EU/German use.

## System and intended purpose assessed

CompanyScope uses a third-party general-purpose model inside a research product to summarize and organize company-register and public-web evidence for preliminary corporate due diligence. The output includes source-linked company findings and an interactive question-answer function. It is intended to assist a human lawyer, not to make or execute legal, credit, employment, lending, insurance or access-to-service decisions. The product currently has no validated output accuracy threshold and requires human review.

## Preliminary classification

**Working view for the narrow use case: not identified as an Annex III high-risk use solely because it is used in a legal practice.** The assessed purpose is company-level preliminary research. The listed high-risk fields include specified areas such as employment, essential services/creditworthiness of natural persons, law enforcement and migration; corporate due diligence is not itself a named category in those examples. The conclusion is conditional on keeping the product from profiling natural persons or materially influencing decisions in a listed high-risk area. If it evaluates identifiable directors/owners as individuals, creates person-level risk scores, or is repurposed for creditworthiness, hiring or access decisions, reassess immediately. The Regulation treats profiling of natural persons in Annex III contexts specially, and a human reviewer or disclaimer alone does not determine classification. [AI Act, Article 6 and Annex III](https://eur-lex.europa.eu/eli/reg/2024/1689/2026-07-27/eng)

**Roles remain unresolved.** A law firm using the system under its authority is likely a deployer. If the CompanyScope operator places the integrated AI system on the market under its own name, it may be a provider under the Act's definition. OpenAI is the model provider; exact operator roles depend on actual agreements, branding, distribution and intended-purpose statements. Obtain a role assessment before German use.

## UK versus EU/Germany

- **UK-only use:** the EU AI Act does not automatically apply merely because the product is a UK AI service. Check whether any provider places the system on the EU market, any deployer is established/located in the Union, or another territorial link exists.
- **German/EU firm or use:** the Act covers EU deployers and can also cover third-country providers/deployers when AI output is used in the Union. A UK-hosted CompanyScope run used by a German law firm therefore needs an EU AI Act applicability review before the service is offered. [AI Act, Article 2](https://eur-lex.europa.eu/eli/reg/2024/1689/2026-07-27/eng)
- **Current application timing:** as of this assessment date, general AI Act provisions are in application; AI-literacy obligations began 2 February 2025; transparency duties for covered systems apply from 2 August 2026; the Commission's current timeline states Annex III high-risk system rules apply from 2 December 2027 after the 2026 amendment. Validate the consolidated text and transition provisions before launch. [European Commission: AI Act timeline and enforcement](https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai), [AI literacy](https://digital-strategy.ec.europa.eu/en/policies/ai-talent-skills-and-literacy)

## Obligations relevant to this use case

1. **AI literacy:** take proportionate measures so staff operating and using the system understand its abilities, limitations, source coverage and review responsibilities. Keep brief training/acknowledgment evidence. [European Commission Article 4 overview](https://digital-strategy.ec.europa.eu/en/policies/ai-talent-skills-and-literacy)
2. **Transparency for direct AI interaction:** identify Ask CompanyScope as AI where the user would not otherwise clearly understand it. Keep AI-generated report/answer and human-review disclosures visible. Review Article 50 obligations and exceptions for the actual interface and audience. [AI Act, Article 50](https://eur-lex.europa.eu/eli/reg/2024/1689/2026-07-27/eng)
3. **Prohibited practices:** do not introduce prohibited manipulation, exploitation, social scoring, or other practices. The present public-company research purpose does not appear designed for these uses, but document and enforce the use boundary.
4. **High-risk contingency:** if intended purpose or actual use moves into a listed high-risk category, assess provider/deployer duties, quality management, risk management, data governance, technical documentation, logging, instructions, human oversight, accuracy/robustness/cybersecurity, conformity assessment, registration and post-market monitoring before that use. Do not rely on the current preliminary non-high-risk view.
5. **General-purpose model supply chain:** confirm which provider supplies the model and any applicable downstream information, instructions, restrictions and contractual responsibilities. Do not assume the model provider's obligations discharge CompanyScope's duties.

## Technical documentation outline for the bootcamp file

Keep a concise versioned record containing: system name/version and owner; intended purpose and excluded uses; provider/deployer role analysis; model/provider and data-source inventory; user groups and operating context; data flow and retention summary; retrieval/context boundaries; human-review and override steps; source/evidence and uncertainty behavior; evaluation methodology/results separated into deterministic, human-labelled and live measures; known failure modes and incident path; security/access controls; AI-literacy material; user transparency language; changes/review date; and, if classification changes, the high-risk conformity/technical file checklist.

## Open questions before Germany or any EU pilot

- Is CompanyScope the AI-system provider, an integrator, or a distributor under the actual commercial model?
- Will outputs assess identifiable natural persons, influence legal decisions about them, or be used in another Annex III setting?
- Which EU legal entity is the deployer, who is the importer/authorized representative if relevant, and where are output and trace data used?
- Which Article 50 disclosures and machine-readable marking provisions apply to each report/answer type?
- What model/provider and downstream contractual duties apply, and what evidence must be handed to firm deployers?

## Official sources

- [Regulation (EU) 2024/1689, consolidated EUR-Lex text to 27 July 2026](https://eur-lex.europa.eu/eli/reg/2024/1689/2026-07-27/eng)
- [Regulation (EU) 2026/1744, Digital Omnibus on AI](https://eur-lex.europa.eu/eli/reg/2026/1744/oj/eng)
- [European Commission: AI Act regulatory framework and application timeline](https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai)
- [European Commission: AI literacy](https://digital-strategy.ec.europa.eu/en/policies/ai-talent-skills-and-literacy)

This is a screening memo for the bootcamp consulting package. It does not establish legal compliance or replace jurisdiction-specific counsel.
