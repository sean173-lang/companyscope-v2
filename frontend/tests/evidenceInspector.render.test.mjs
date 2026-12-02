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
const { EvidenceInspector } = await vite.ssrLoadModule('/src/components/EvidenceInspector.tsx')
const { EvidenceTab } = await vite.ssrLoadModule('/src/components/EvidenceTab.tsx')
const source = {
  id: 'source-1',
  research_run_id: 'run-1',
  canonical_url: 'https://publisher.example/company?ref=synthetic',
  title: 'Synthetic acquisition report',
  publisher: 'Synthetic Publisher',
  source_type: 'public_web',
  retrieved_at: '2026-11-28T12:00:00Z',
  published_at: null,
  content_sha256: 'a'.repeat(64),
  availability_status: 'unchecked',
}
const finding = {
  id: 'finding-1',
  research_run_id: 'run-1',
  claim: 'The synthetic company completed an acquisition.',
  category: 'operations',
  verification_state: 'unverified',
  confidence: null,
  evidence_quality: { quote_presence: 'present', entity_attribution: 'ambiguous', semantic_support: 'not_assessed', human_verification: 'pending' },
  reasoning: 'The source excerpt is insufficient to establish this.',
  evidence: [],
}

test.after(async () => vite.close())

test('Evidence tab preserves searchable claims, source citations and the evidence inspector without a graph', () => {
  const markup = renderToStaticMarkup(React.createElement(EvidenceTab, {
    profile: {
      findings: [{ ...finding, evidence: [{ source_id: source.id, locator: 'quote-sha256:synthetic-hash' }] }],
      sources: [source],
    },
  }))

  assert.ok(markup.includes('Search claims and sources'))
  assert.ok(markup.includes(finding.claim))
  assert.ok(markup.includes('Synthetic acquisition report'))
  assert.ok(markup.includes('Publisher page unchecked'))
  assert.ok(markup.includes('Open source'))
  assert.ok(markup.includes('EVIDENCE INSPECTOR'))
  assert.ok(markup.includes('role="region"') || markup.includes('aria-label="Evidence inspector"'))
  assert.ok(!markup.includes('react-flow'))
})

test('source inspector renders provenance, availability, URL, linked claim and audit metadata', () => {
  const markup = renderToStaticMarkup(React.createElement(EvidenceInspector, {
    source,
    relations: [{ finding, source, locator: 'quote-sha256:synthetic-hash' }],
    onClose() {},
  }))

  for (const text of [
    'Synthetic acquisition report',
    'Synthetic Publisher',
    'Source type',
    'public_web',
    'Publisher page unchecked',
    'https://publisher.example/company?ref=synthetic',
    'Open source',
    'Associated claims',
    'Technical metadata',
    'quote-sha256:synthetic-hash',
  ]) assert.ok(markup.includes(text), `Expected inspector markup to include ${text}`)
})

test('Evidence tab keeps citations to missing historical source records', () => {
  const markup = renderToStaticMarkup(React.createElement(EvidenceTab, {
    profile: {
      findings: [{ ...finding, evidence: [{ source_id: 'retired-source', locator: 'quote-sha256:historical-hash' }] }],
      sources: [],
    },
  }))

  assert.ok(markup.includes('Source record unavailable'))
  assert.ok(markup.includes('Historical record'))
  assert.ok(markup.includes('1 linked claim'))
})

test('claim inspector renders verification state, reasoning and associated source', () => {
  const markup = renderToStaticMarkup(React.createElement(EvidenceInspector, {
    claim: finding,
    relations: [{ finding, source, locator: null }],
    onClose() {},
  }))

  assert.ok(markup.includes(finding.claim))
  assert.ok(markup.includes('unverified'))
  assert.ok(markup.includes(finding.reasoning))
  assert.ok(markup.includes(source.title))
  assert.ok(markup.includes('Evidence quality checks'))
  assert.ok(markup.includes('semantic support'))
  assert.ok(markup.includes('not assessed'))
  assert.ok(!markup.includes('Model confidence'))
})

test('missing historical source records render as unavailable without dropping the claim relation', () => {
  const missingSource = {
    ...source,
    id: 'missing-source-id',
    canonical_url: '',
    title: 'Source record unavailable',
    publisher: 'Historical evidence relationship retained',
    source_type: 'missing_record',
    retrieved_at: '',
    content_sha256: null,
    availability_status: 'unavailable',
    missingRecord: true,
  }
  const markup = renderToStaticMarkup(React.createElement(EvidenceInspector, {
    source: missingSource,
    relations: [{ finding, source: missingSource, locator: 'quote-sha256:historical-hash' }],
    onClose() {},
  }))

  assert.ok(markup.includes('Source record unavailable'))
  assert.ok(markup.includes('No URL retained for this historical source record.'))
  assert.ok(markup.includes(finding.claim))
  assert.ok(markup.includes('quote-sha256:historical-hash'))
})
