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
const { default: EvidenceGraph } = await vite.ssrLoadModule('/src/components/EvidenceGraph.tsx')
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
  graphId: 'source-https%3A%2F%2Fpublisher.example%2Fcompany%3Fref%3Dsynthetic',
  aliases: ['source-1'],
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

test('evidence graph renders accessible clickable claim and source controls with an inspector', () => {
  const markup = renderToStaticMarkup(React.createElement(EvidenceGraph, {
    profile: {
      findings: [{ ...finding, evidence: [{ source_id: source.id, locator: 'quote-sha256:synthetic-hash' }] }],
      sources: [source],
    },
  }))

  assert.ok(markup.includes('Inspect claim: ' + finding.claim))
  assert.ok(markup.includes('Inspect source Synthetic acquisition report'))
  assert.ok(markup.includes('EVIDENCE INSPECTOR'))
  assert.ok(markup.includes('role="region"') || markup.includes('aria-label="Evidence inspector"'))
})

test('official registry sources are placed before third-party source nodes', () => {
  const officialSource = {
    ...source,
    id: 'registry-1',
    canonical_url: 'https://find-and-update.company-information.service.gov.uk/company/01234567',
    title: 'Companies House profile',
    publisher: 'Companies House',
    source_type: 'official_registry',
    availability_status: 'accessible_at_retrieval',
  }
  const markup = renderToStaticMarkup(React.createElement(EvidenceGraph, {
    profile: {
      findings: [
        { ...finding, id: 'finding-third-party', evidence: [{ source_id: source.id, locator: null }] },
        { ...finding, id: 'finding-registry', evidence: [{ source_id: officialSource.id, locator: null }] },
      ],
      sources: [source, officialSource],
    },
  }))

  assert.ok(markup.indexOf('Companies House profile') < markup.indexOf('Synthetic acquisition report'))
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
    graphId: 'source-missing-source-id',
    aliases: ['missing-source-id'],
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
