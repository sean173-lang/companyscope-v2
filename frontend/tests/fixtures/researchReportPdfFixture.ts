import type { CompanyProfile } from '../../src/lib/company'

type FixtureOptions = { large?: boolean; incomplete?: boolean; longName?: boolean }

export function makeResearchReportPdfFixture(options: FixtureOptions = {}): CompanyProfile {
  const large = options.large === true
  const incomplete = options.incomplete === true
  const longName = options.longName === true
  const companyName = longName
    ? 'International Holdings and Corporate Services Group of the North Atlantic Limited'
    : 'Example Corporate Holdings Limited'
  const officerCount = large ? 64 : incomplete ? 0 : 3
  const filingCount = large ? 130 : incomplete ? 0 : 5
  const sourceCount = large ? 32 : incomplete ? 0 : 3
  const findingCount = large ? 42 : incomplete ? 0 : 2
  const sources = Array.from({ length: sourceCount }, (_, index) => ({
    id: `source-${index + 1}`,
    research_run_id: 'run-1',
    canonical_url: index === sourceCount - 1 ? 'https://private.example/document?X-Amz-Signature=temporary-secret' : `https://example.org/research/${index + 1}`,
    title: `Corporate evidence source ${index + 1}`,
    publisher: index % 2 ? 'Example Registry' : 'Example News',
    source_type: index % 2 ? 'official_registry' : 'web_search',
    retrieved_at: '2026-11-28T14:29:30Z',
    published_at: '2026-11-25T00:00:00Z',
    content_sha256: null,
    availability_status: index % 7 === 0 ? 'unchecked' as const : index % 11 === 0 ? 'unavailable' as const : 'accessible_at_retrieval' as const,
  }))
  const officers = Array.from({ length: officerCount }, (_, index) => ({
    name: `Officer ${String(index + 1).padStart(2, '0')} Example`,
    role: index % 3 === 0 ? 'director' : index % 3 === 1 ? 'secretary' : 'company-director',
    status: index > 48 ? 'former' : 'current',
    appointed_on: `20${String(10 + (index % 15)).padStart(2, '0')}-03-12`,
    resigned_on: index > 48 ? '2024-06-15' : null,
    official_identifier: `officer-${index + 1}`,
  }))
  const filings = Array.from({ length: filingCount }, (_, index) => ({
    date: `202${5 - Math.floor(index / 18)}-${String((index % 12) + 1).padStart(2, '0')}-15`,
    type: index % 5 === 0 ? 'AA' : 'CS01',
    category: index % 5 === 0 ? 'accounts' : 'confirmation-statement',
    description: index % 5 === 0 ? 'accounts-with-accounts-type-full' : 'confirmation-statement-with-updates',
    transaction_id: `TX${String(index + 1).padStart(6, '0')}`,
    description_values: { made_up_date: '2025-03-31', accounts_type: 'full' },
    annotations: index % 13 === 0 ? [{ annotation: 'Late filing penalty notice recorded.' }] : [],
  }))
  const findings = Array.from({ length: findingCount }, (_, index) => ({
    id: `finding-${index + 1}`,
    research_run_id: 'run-1',
    claim: `Saved finding ${index + 1}: review the recorded corporate information against its cited source.`,
    category: index % 2 ? 'governance' : 'filing',
    verification_state: index % 3 === 0 ? 'supported' as const : index % 3 === 1 ? 'unverified' as const : 'inference' as const,
    confidence: null,
    reasoning: 'This is a representative offline test fixture. It does not assert facts about a real company.',
    evidence_quality: { semantic_support: 'not_assessed' },
    evidence: sources.length ? [{ source_id: sources[index % sources.length].id, locator: `Saved evidence reference ${index + 1}` }] : [],
  }))
  const snapshot = incomplete ? [] : [{
    id: 'snapshot-4',
    version: 4,
    captured_at: '2026-11-28T14:29:45Z',
    data: {
      registry_profile: { data: {
        registered_office_address: { address_line_1: '10 Example Street', locality: 'London', postal_code: 'EC1A 1AA', country: 'United Kingdom' },
        sic_codes: ['62020', '70229'],
        governance: {
          officers: { status: large ? 'incomplete' : 'complete', items: officers, retrieval: { total_count: officerCount + (large ? 12 : 0), retrieved_at: '2026-11-28T14:20:00Z' } },
          significant_control: { status: incomplete ? 'unavailable' : 'complete', items: incomplete ? [] : [
            { name: 'Example Ventures Limited', entity_type: 'corporate-entity-person-with-significant-control', status: 'current', natures_of_control: ['ownership-of-shares-25-to-50-percent'], notified_on: '2022-05-04' },
            { name: 'PSC details have not been confirmed', entity_type: 'persons-with-significant-control-statement', statement: true, statement_type: 'psc-details-not-confirmed', status: 'current' },
          ] },
        },
        filings: { status: large ? 'incomplete' : incomplete ? 'unavailable' : 'complete', items: filings, retrieval: { item_count: filingCount, total_count: filingCount + (large ? 25 : 0), retrieved_at: '2026-11-28T14:25:00Z' } },
        accounts: { overdue: false, next_due: '2027-08-26', last_accounts: { made_up_to: '2026-02-28' } },
        confirmation_statement: { overdue: false, next_due: '2027-07-02', last_made_up_to: '2026-06-18' },
        risk: {
          charges: { status: 'complete', items: incomplete ? [] : Array.from({ length: large ? 18 : 2 }, (_, index) => ({ charge_number: index + 1, status: index ? 'satisfied' : 'outstanding', created_on: '2021-02-02', satisfied_on: index ? '2024-06-12' : null, classification: 'Fixed and floating charge', corporate_entities_entitled: [{ name: `Example Lender ${index + 1} Limited` }] })), retrieval: { total_count: large ? 18 : 2 } },
          insolvency: { status: incomplete ? 'unavailable' : 'confirmed_empty', items: [] },
        },
      } },
      intelligence: {
        intelligence_schema_version: 2,
        executive_summary: { origin: incomplete ? 'unavailable' : 'AI interpretation', text: incomplete ? '' : 'The saved profile captures corporate identity, current governance records, recent filing activity, and evidence requiring qualified review.', evidence: [] },
        analysis_mode: incomplete ? 'registry_only_fallback' : 'single_model_analysis',
        due_diligence_observations: [],
        corporate_developments: [],
        unresolved_questions: [],
      },
    },
  }]
  return {
    id: 'company-1',
    name: companyName,
    jurisdiction: 'GB',
    register_id: '01234567',
    legal_form: 'private-limited-company',
    status: 'active',
    incorporation_date: '2001-02-03',
    last_researched_at: '2026-11-28T14:29:45Z',
    latest_snapshot_version: snapshot[0]?.version ?? null,
    latest_snapshot_at: snapshot[0]?.captured_at ?? null,
    registered_address: snapshot.length ? { address_line_1: '10 Example Street', locality: 'London', postal_code: 'EC1A 1AA', country: 'United Kingdom' } : null,
    snapshots: snapshot,
    research_runs: [{ id: 'run-1', status: incomplete ? 'failed' : 'completed', trigger: 'direct_application', started_at: '2026-11-28T14:00:00Z', finished_at: '2026-11-28T14:29:45Z', error_code: null }],
    sources,
    findings,
    reports: incomplete ? [] : [{ id: 'report-1', research_run_id: 'run-1', report_type: 'corporate', title: 'Corporate research report', version: 4, body: 'Preliminary AI-generated summary\n\nThe saved profile captures corporate identity, governance records and filing activity. Findings require qualified human verification before legal reliance.', generated_at: '2026-11-28T14:29:45Z' }],
    changes: [],
  }
}
