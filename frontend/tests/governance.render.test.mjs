import assert from 'node:assert/strict'
import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import test from 'node:test'
import { createServer } from 'vite'

const vite = await createServer({
  configFile: 'vite.config.ts',
  appType: 'custom',
  server: { middlewareMode: true, ws: false },
})
const { FilingsTab, GovernanceTab, ProfilePanel, RiskTab } = await vite.ssrLoadModule('/src/components/CompanyProfileTabs.tsx')
const { DossierSeal } = await vite.ssrLoadModule('/src/components/DossierSeal.tsx')

test.after(async () => vite.close())

test('company profile renders governance records, former officers, PSC limitations and official links', () => {
  const profile = {
    id: 'company-1', name: 'Synthetic Example Limited', jurisdiction: 'GB', register_id: '01234567',
    legal_form: 'ltd', status: 'active', incorporation_date: '2001-02-03', last_researched_at: '2026-11-28T12:00:00Z',
    latest_snapshot_version: 3, latest_snapshot_at: '2026-11-28T12:00:00Z', registered_address: null,
    snapshots: [{
      id: 'snapshot-3', version: 3, captured_at: '2026-11-28T12:00:00Z', data: {
        snapshot_schema_version: 3,
        registry_profile: { data: { governance: {
          officers: { status: 'complete', items: [
            { name: 'Alex Example', role: 'director', appointed_on: '2024-01-02', status: 'current' },
            { name: 'Morgan Example', role: 'director', appointed_on: '2020-01-02', resigned_on: '2023-12-31', status: 'former' },
          ], retrieval: { retrieved_at: '2026-11-28T12:00:00Z', item_count: 2 } },
          significant_control: { status: 'complete', items: [
            { name: 'Synthetic Holdings Limited', entity_type: 'corporate-entity-person-with-significant-control', natures_of_control: ['ownership-of-shares-75-to-100-percent'], notified_on: '2024-02-01', status: 'current' },
            { name: 'No individual or entity with significant control has been identified', entity_type: 'persons-with-significant-control-statement', statement: true, statement_type: 'no-individual-or-entity-with-significant-control', notified_on: '2024-02-01', status: 'current' },
          ], retrieval: { retrieved_at: '2026-11-28T12:00:00Z', item_count: 1 } },
        } } },
      },
    }],
    research_runs: [], sources: [], findings: [], reports: [], changes: [],
  }
  const markup = renderToStaticMarkup(React.createElement(GovernanceTab, { profile, snapshot: profile.snapshots[0] }))

  for (const text of [
    'Governance intelligence', 'Alex Example', '2024-01-02', 'Former',
    'Reported significant control',
    'Synthetic Holdings Limited', 'Owns 75% to 100% of shares',
    'Companies House statements', 'No individual or entity with significant control has been identified',
    'not a complete ownership register', 'Companies House', 'complete',
  ]) assert.ok(markup.includes(text), `Expected governance markup to include ${text}`)
})

test('missing governance snapshot renders unavailable status without claiming empty results', () => {
  const profile = {
    id: 'company-2', name: 'Historical Example Limited', jurisdiction: 'GB', register_id: '07654321',
    legal_form: null, status: null, incorporation_date: null, last_researched_at: null,
    latest_snapshot_version: 1, latest_snapshot_at: '2022-01-01T00:00:00Z', registered_address: null,
    snapshots: [{ id: 'snapshot-1', version: 1, captured_at: '2022-01-01T00:00:00Z', data: {} }],
    research_runs: [], sources: [], findings: [], reports: [], changes: [],
  }
  const markup = renderToStaticMarkup(React.createElement(GovernanceTab, { profile, snapshot: profile.snapshots[0] }))

  assert.ok(markup.includes('Officer data was not available'))
  assert.ok(markup.includes('Significant-control data was not available'))
  assert.ok(!markup.includes('No reported control records were returned'))
})

test('profile renders only navigation and overview by default, with dedicated intelligence tabs', () => {
  const profile = {
    id: 'company-3', name: 'Overview Example Limited', jurisdiction: 'GB', register_id: '01230000',
    legal_form: 'ltd', status: 'active', incorporation_date: '2021-05-06', last_researched_at: '2026-11-28T12:00:00Z',
    latest_snapshot_version: 1, latest_snapshot_at: '2026-11-28T12:00:00Z', registered_address: null,
    snapshots: [{ id: 'snapshot-1', version: 1, captured_at: '2026-11-28T12:00:00Z', data: {} }],
    research_runs: [], sources: [], findings: [], reports: [], changes: [],
  }
  const markup = renderToStaticMarkup(React.createElement(ProfilePanel, { profile, onClose() {} }))

  for (const label of ['Overview', 'Governance', 'Filings', 'Risk', 'Relationships', 'Evidence', 'History', 'Ask CompanyScope', 'Corporate overview']) {
    assert.ok(markup.includes(label), `Expected profile to include ${label}`)
  }
  assert.ok(markup.includes('AI-generated summary · Human review required.'))
  assert.ok(markup.includes('Semantic support is not assessed; quote matching alone does not establish that evidence entails a claim.'))
  assert.ok(markup.includes('class="cs-summary-disclaimer"'))
  assert.ok(markup.includes('View reports and history'))
  assert.ok(!markup.includes('Governance intelligence'))
  assert.ok(!markup.includes('Evidence graph and inspector'))
  assert.ok(!markup.includes('Evidence graph'))
  assert.ok(markup.includes('id="company-profile-tab-evidence"'))
  assert.ok(markup.includes('class="cs-profile-panel dossier-extravaganza"'))
  assert.ok(markup.includes('DECORATIVE BRAND ELEMENT · NOT AN INTELLIGENCE SCORE'))
  assert.ok(markup.includes('>Current officers</span><strong>—</strong>'), 'Missing governance data is shown as unavailable, not zero')
  assert.ok(!markup.includes('Research and company history'))
})

test('dossier seal uses the selected company monogram rather than fixed initials', () => {
  const markup = renderToStaticMarkup(React.createElement(DossierSeal, { companyName: 'TESCO PLC' }))
  assert.ok(markup.includes('>TP</text>'))
  assert.ok(!markup.includes('>AR</text>'))
})

test('overview presents evidence-linked intelligence and expandable supporting analysis', () => {
  const snapshot = { id: 'intelligence-1', version: 8, captured_at: '2026-11-28T12:00:00Z', data: { intelligence: {
    intelligence_schema_version: 1,
    analysis_mode: 'registry_only_fallback',
    executive_summary: { text: 'Summary', evidence: [{ source_id: 'registry-source-id', title: 'Official register', canonical_url: 'https://registry.example/company/1' }] },
    due_diligence_observations: [{ title: 'Review filing', detail: 'A recent filing warrants review.', priority: 'high', verification_state: 'unverified', evidence: [{ source_id: 'registry-source-id', title: 'Official register', canonical_url: 'https://registry.example/company/1' }], reasoning: 'Supporting record explanation.' }],
    corporate_developments: [{ title: 'Director appointed', detail: 'A director appointment appears in the captured register.', priority: 'medium', evidence: [{ source_id: 'registry-source-id', title: 'Official register', canonical_url: 'https://registry.example/company/1' }] }],
    unresolved_questions: [{ title: 'Document review needed', detail: 'The filed document has not been analyzed.', priority: 'routine', evidence: [] }],
    governance_insights: [{ title: 'Governance continuity', detail: 'A governance observation.', priority: 'routine', evidence: [] }],
    evidence_conflicts: [], recommended_review_steps: [{ title: 'Inspect filing', detail: 'Review the filed document.', priority: 'medium', evidence: [] }],
    coverage_limitations: ['Charges coverage is unavailable.'],
    analysis_limitations: ['Semantic support was not assessed.'],
    coverage: { registry_profile_fields: { sic_codes: 'returned_without_value' } },
  } } }
  const profile = {
    id: 'company-intel', name: 'Synthetic Intelligence Limited', jurisdiction: 'GB', register_id: '01234567',
    legal_form: 'ltd', status: 'active', incorporation_date: null, last_researched_at: null,
    latest_snapshot_version: 8, latest_snapshot_at: snapshot.captured_at, registered_address: null,
    snapshots: [snapshot], research_runs: [], sources: [{ id: 'registry-source-id', source_type: 'official_registry', canonical_url: 'https://registry.example/company/1', title: 'Official register' }], findings: [{ id: 'finding-1', claim: 'The selected registered name is on file.', category: 'identity', verification_state: 'supported', confidence: null, reasoning: null, evidence: [{ source_id: 'registry-source-id', locator: 'registry-anchors:registry.identity.legal_name' }] }], reports: [], changes: [],
  }
  const markup = renderToStaticMarkup(React.createElement(ProfilePanel, { profile, onClose() {} }))
  for (const text of ['Review filing', 'Director appointed', 'Document review needed', 'Inspect filing', 'Registry-only fallback · AI analysis unavailable · Human review required.', 'Supporting intelligence and limitations', 'Supporting record explanation', 'Charges coverage is unavailable.', 'Semantic support was not assessed.', 'Evidence · Official register', 'Official registry observation', 'AI interpretation', 'sic codes · returned without value']) {
    assert.ok(markup.includes(text), `Expected executive briefing to include ${text}`)
  }
  assert.ok(markup.includes('href="https://registry.example/company/1"'))
  assert.ok(markup.indexOf('Inspect filing') < markup.indexOf('Supporting intelligence and limitations'))
  assert.ok(!markup.includes('cs-intelligence-full" open'))
})

test('filings tab summarizes exact coverage, explains activity and verifies official link destinations', () => {
  const profile = {
    id: 'company-4', name: 'Synthetic Filings Limited', jurisdiction: 'GB', register_id: '01234567',
    legal_form: 'ltd', status: 'active', incorporation_date: '2021-01-01', last_researched_at: '2026-11-28T12:00:00Z',
    latest_snapshot_version: 4, latest_snapshot_at: '2026-11-28T12:00:00Z', registered_address: null,
    snapshots: [{ id: 'snapshot-4', version: 4, captured_at: '2026-11-28T12:00:00Z', data: {
      registry_profile: { data: { filings: {
        status: 'incomplete', filing_history_status: 'filing-history-available',
        items: [{ date: '2025-04-05', category: 'accounts', description: 'accounts-with-accounts-type-group', transaction_id: 'TX123', type: 'AA', links: { self: '/company/01234567/filing-history/TX123', document_metadata: 'https://document-api.company-information.service.gov.uk/document/doc-1' } }],
        retrieval: { source_url: 'https://api.company-information.service.gov.uk/company/01234567/filing-history', retrieved_at: '2026-11-28T12:00:00Z', pages: 4, item_count: 1, total_count: 410 },
      } } },
    } }],
    research_runs: [], sources: [], findings: [], reports: [], changes: [],
  }
  const markup = renderToStaticMarkup(React.createElement(FilingsTab, { profile, snapshot: profile.snapshots[0] }))

  for (const text of ['Filing history', 'Group accounts filed', 'accounts-with-accounts-type-group', 'TX123', 'incomplete', 'Reported total', '410', 'Filter filing category', 'View official filing history', 'doc-1', 'Individual document link unavailable', 'Activity to review', 'financial disclosure point']) {
    assert.ok(markup.includes(text), `Expected filings markup to include ${text}`)
  }
  assert.ok(markup.includes('cs-filing-history-disclosure'), 'Full filing history remains grouped in a disclosure section')
  assert.ok(!markup.includes('cs-filing-history-disclosure" open'), 'Full filing history starts collapsed')
  assert.ok(markup.includes('href="https://find-and-update.company-information.service.gov.uk/company/01234567/filing-history"'))
  assert.ok(!markup.includes('/filing-history/TX123"'), 'API transaction IDs are not presented as public filing URLs')
  assert.ok(!markup.includes('document-api.company-information.service.gov.uk'), 'Authenticated metadata endpoints are not rendered as user links')
})

test('Tesco v4 filing presentation uses captured snapshot totals and category mix', () => {
  const items = [
    ...Array.from({ length: 344 }, (_, i) => ({ date: '2026-11-24', category: 'capital', description: i === 0 ? 'capital-cancellation-shares' : 'capital-return-purchase-own-shares', transaction_id: `CAP${i}`, type: 'SH06' })),
    ...Array.from({ length: 29 }, (_, i) => ({ date: '2026-11-09', category: 'officers', description: 'appoint-person-director-company-with-name-date', transaction_id: `OFF${i}`, type: 'AP01' })),
    ...Array.from({ length: 6 }, (_, i) => ({ date: '2026-07-25', category: 'accounts', description: 'accounts-with-accounts-type-group', transaction_id: `ACC${i}`, type: 'AA' })),
    ...Array.from({ length: 6 }, (_, i) => ({ date: '2026-07-01', category: 'confirmation-statement', description: 'confirmation-statement-with-no-updates', transaction_id: `CS${i}`, type: 'CS01' })),
    ...Array.from({ length: 15 }, (_, i) => ({ date: '2026-01-01', category: 'miscellaneous', description: 'miscellaneous', transaction_id: `MISC${i}`, type: 'OTH' })),
  ]
  const snapshot = { id: 'tesco-v4', version: 4, captured_at: '2026-11-28T14:29:45Z', data: { registry_profile: { data: { filings: {
    status: 'incomplete', items, retrieval: { retrieved_at: '2026-11-28T14:29:30Z', pages: 4, item_count: 400, total_count: 8376 },
  } } } } }
  const profile = { id: 'tesco', name: 'TESCO PLC', jurisdiction: 'GB', register_id: '00445790', snapshots: [snapshot] }
  const markup = renderToStaticMarkup(React.createElement(FilingsTab, { profile, snapshot }))

  for (const text of ['Captured', '400', '8,376', 'incomplete', 'capital: 344 of 400', 'officers: 29 of 400', 'accounts: 6 of 400', 'confirmation-statement: 6 of 400', '7,976 not captured', 'Cancellation of shares with a statement of capital']) {
    assert.ok(markup.includes(text), `Expected Tesco v4 filing markup to include ${text}`)
  }
  assert.ok(!markup.includes('≥400'), 'Captured count is exact even though coverage is incomplete')
})

test('saved legacy annotations render available context and only validated public document destinations', () => {
  const snapshot = { id: 'legacy', version: 1, captured_at: '2025-01-01T00:00:00Z', data: { registry_profile: { data: { filings: {
    status: 'complete', items: [
      { type: 'ANNOTATION', description: 'legacy', transaction_id: 'ANN1', annotations: [{ description: 'Legacy annotation', annotation: 'Correction recorded by the registry.' }] },
      { type: 'AA', description: 'accounts-with-accounts-type-full', transaction_id: 'TX2', links: { document: 'https://find-and-update.company-information.service.gov.uk/company/01234567/filing-history/TX2/document?format=pdf', document_metadata: 'javascript:alert(1)' } },
      { type: 'AA', description: 'legacy', transaction_id: 'TX3', links: { document: 'https://attacker.example/document.pdf' } },
    ], retrieval: { item_count: 3, total_count: 3, retrieved_at: '2025-01-01T00:00:00Z' },
  } } } } }
  const profile = { id: 'legacy', name: 'Legacy Limited', register_id: '01234567', snapshots: [snapshot] }
  const markup = renderToStaticMarkup(React.createElement(FilingsTab, { profile, snapshot }))
  assert.ok(markup.includes('Correction recorded by the registry.'))
  assert.ok(markup.includes('href="https://find-and-update.company-information.service.gov.uk/company/01234567/filing-history/TX2/document?format=pdf"'))
  assert.ok(markup.includes('Individual document link unavailable'))
  assert.ok(!markup.includes('attacker.example'))
  assert.ok(!markup.includes('javascript:'))
})

test('risk tab distinguishes register observations from unavailable or incomplete information', () => {
  const profile = {
    id: 'company-5', name: 'Synthetic Risk Limited', jurisdiction: 'GB', register_id: '07654321',
    legal_form: 'ltd', status: 'active', incorporation_date: '2021-01-01', last_researched_at: '2026-11-28T12:00:00Z',
    latest_snapshot_version: 4, latest_snapshot_at: '2026-11-28T12:00:00Z', registered_address: null,
    snapshots: [{ id: 'snapshot-4', version: 4, captured_at: '2026-11-28T12:00:00Z', data: {
      registry_profile: { data: {
        accounts: { overdue: true, next_due: '2026-10-31', last_accounts: { made_up_to: '2025-12-31' } },
        confirmation_statement: { overdue: false, next_due: '2026-12-31' },
        risk: {
          charges: { status: 'complete', items: [{ official_identifier: 'charge-1', charge_number: 1, status: 'outstanding', created_on: '2024-01-02', classification: [{ type: 'nature-of-charge', description: 'Fixed charge' }], particulars: [{ type: 'charged-property-description', description: 'Synthetic operating assets', contains_fixed_charge: true }], secured_details: [{ type: 'obligations-secured', description: 'Synthetic secured obligations' }], corporate_entities_entitled: [{ name: 'Example Trustee Limited', registry_role: 'person-entitled' }], links: ['/company/07654321/charges/charge-1'], transactions: [{ delivered_on: '2024-01-03', filing_type: 'MR01', links: [{ filing: '/company/07654321/filing-history/FILE123' }] }] }], retrieval: { retrieved_at: '2026-11-28T12:00:00Z', item_count: 1 } },
          insolvency: { status: 'unavailable', company_status: null, items: [], retrieval: { retrieved_at: '2026-11-28T12:00:00Z', item_count: 0 } },
        },
      } },
    } }],
    research_runs: [], sources: [], findings: [], reports: [], changes: [],
    insolvency_request_failure: { provider: 'companies_house', operation: 'company_insolvency', error_code: 'provider_request_rejected_404', created_at: '2026-11-28T12:00:00Z' },
  }
  const markup = renderToStaticMarkup(React.createElement(RiskTab, { profile, snapshot: profile.snapshots[0] }))

  for (const text of ['Risk indicators', 'Documented register observations', 'Charge 1 · outstanding', 'does not necessarily establish outstanding debt', 'Overdue per registry', 'Insolvency information was unavailable', 'missing insolvency records do not establish solvency', 'Fixed charge — security over specified assets', 'Synthetic operating assets', 'Synthetic secured obligations', 'Example Trustee Limited', 'The register marks this charge outstanding', 'View official filing history', 'Open official charge record', 'Routine filing deadlines', 'Technical request details']) {
    assert.ok(markup.includes(text), `Expected risk markup to include ${text}`)
  }
  assert.ok(markup.includes('HTTP 404 · Resource not found'))
  assert.ok(markup.includes('not define that response as a confirmed-empty insolvency result'))
  assert.ok(markup.includes('https://find-and-update.company-information.service.gov.uk/company/07654321/charges/charge-1'))
  assert.ok(markup.includes('View official filing history'))
  assert.ok(!markup.includes('/filing-history/FILE123"'), 'Charge transaction IDs are not assumed to identify public documents')
})

test('charge status explanations distinguish register states without inferring debt', () => {
  const items = [
    { official_identifier: 'out', charge_number: 1, status: 'outstanding' },
    { official_identifier: 'part', charge_number: 2, status: 'part-satisfied' },
    { official_identifier: 'sat', charge_number: 3, status: 'satisfied' },
  ]
  const snapshot = { id: 'charges', version: 6, captured_at: '2026-11-28T12:00:00Z', data: { registry_profile: { data: { risk: {
    charges: { status: 'complete', items },
    insolvency: { status: 'confirmed_empty', items: [] },
  } } } } }
  const profile = { id: 'sample', name: 'Sample Limited', register_id: '01234567', snapshots: [snapshot], sources: [], reports: [], findings: [], changes: [] }
  const markup = renderToStaticMarkup(React.createElement(RiskTab, { profile, snapshot }))
  for (const text of [
    'The register marks this charge outstanding.',
    'The register records partial satisfaction.',
    'The register records this charge as satisfied.',
    'does not establish that all underlying financial obligations have been discharged',
    'not proof of an unpaid debt',
  ]) assert.ok(markup.includes(text), `Expected charge status explanation: ${text}`)
})

test('Tesco v4 risk tab prioritizes its recorded charge and filing-deadline observations', () => {
  const chargeItems = [
    { official_identifier: '9', charge_number: 9, status: 'outstanding', created_on: '2009-11-04' },
    { official_identifier: '8', charge_number: 8, status: 'outstanding', created_on: '2009-11-04' },
    ...Array.from({ length: 7 }, (_, i) => ({ official_identifier: String(i + 1), charge_number: i + 1, status: 'fully-satisfied', created_on: '2005-01-01', satisfied_on: '2009-11-25' })),
  ]
  const snapshot = { id: 'tesco-v4', version: 4, captured_at: '2026-11-28T14:29:45Z', data: { registry_profile: { data: {
    accounts: { overdue: false, next_due: '2027-08-26', last_accounts: { made_up_to: '2026-02-28' } },
    confirmation_statement: { overdue: false, next_due: '2027-07-02', last_made_up_to: '2026-06-18' },
    risk: {
      charges: { status: 'complete', items: chargeItems, retrieval: { retrieved_at: '2026-11-28T14:29:30Z', item_count: 9, total_count: 9 } },
      insolvency: { status: 'unavailable', items: [], retrieval: { retrieved_at: '2026-11-28T14:29:30Z', item_count: 0 } },
    },
  } } } }
  const profile = {
    id: 'tesco', name: 'TESCO PLC', jurisdiction: 'GB', register_id: '00445790', snapshots: [snapshot],
    insolvency_request_failure: { provider: 'companies_house', operation: 'company_insolvency', error_code: 'provider_request_rejected_404', created_at: '2026-11-28T14:29:30Z' },
  }
  const markup = renderToStaticMarkup(React.createElement(RiskTab, { profile, snapshot }))

  for (const text of ['9', '2 outstanding', '7 satisfied', 'Charge 9', 'Registered security interest', '2009-11-04', 'Not marked overdue', '2027-08-26', '2027-07-02', 'HTTP 404 · Resource not found']) {
    assert.ok(markup.includes(text), `Expected Tesco v4 risk markup to include ${text}`)
  }
  assert.ok(markup.includes('Details not captured — refresh research to retrieve available registry information.'))
})
