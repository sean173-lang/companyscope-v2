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
const { GovernanceTab, ProfilePanel } = await vite.ssrLoadModule('/src/components/CompanyProfileTabs.tsx')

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

  for (const label of ['Overview', 'Governance', 'Evidence', 'History', 'Corporate overview']) {
    assert.ok(markup.includes(label), `Expected profile to include ${label}`)
  }
  assert.ok(!markup.includes('Governance intelligence'))
  assert.ok(!markup.includes('Evidence graph and inspector'))
  assert.ok(!markup.includes('Research and company history'))
})
