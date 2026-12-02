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
const { RelationshipsTab } = await vite.ssrLoadModule('/src/components/RelationshipsTab.tsx')
test.after(async () => vite.close())

test('relationships tab renders saved network controls, coverage, selected-company details and source links', () => {
  const profile = {
    id: 'company-rel', name: 'Synthetic Relationships Limited', jurisdiction: 'GB', register_id: '01234567',
    legal_form: 'private-limited-company', status: 'active', incorporation_date: '2001-02-03',
    last_researched_at: '2026-11-28T12:00:00Z', latest_snapshot_version: 2,
    latest_snapshot_at: '2026-11-28T12:00:00Z', registered_address: null,
    sources: [], findings: [], reports: [], changes: [], research_runs: [], snapshots: [],
  }
  const snapshot = {
    id: 'snapshot-rel', version: 2, captured_at: '2026-11-28T12:00:00Z', data: {
      registry_profile: { data: { governance: {
        officers: { status: 'complete', items: [{ name: 'Synthetic Director', role: 'director', status: 'current' }] },
        significant_control: { status: 'complete', items: [{ name: 'Synthetic Parent Limited', entity_type: 'corporate-entity-person-with-significant-control', status: 'current' }] },
      }, risk: { charges: { status: 'incomplete', items: [{ charge_id: 'charge-9', charge_number: 9, status: 'outstanding', corporate_entities_entitled: [{ name: 'Synthetic Trustee Limited' }] }] } } } },
    },
  }
  const markup = renderToStaticMarkup(React.createElement(RelationshipsTab, { profile, snapshot }))

  for (const text of [
    'Corporate relationships', 'All relationships', 'Officers', 'Reported persons with control',
    'Corporate controllers', 'Charge beneficiaries', 'Current', 'Historical',
    'Synthetic Relationships Limited', '01234567', 'Show selected relationship details',
    'Synthetic Director', 'Synthetic Parent Limited', 'Synthetic Trustee Limited',
    'incomplete · 1 captured', 'Current charge register status',
  ]) assert.ok(markup.includes(text), `Expected relationship markup to include ${text}`)
  assert.ok(markup.includes('react-flow'))
  assert.ok(markup.includes('aria-expanded="false"'))
})
