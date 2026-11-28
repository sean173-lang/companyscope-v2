import assert from 'node:assert/strict'
import test from 'node:test'
import { claimInspectorModel, handleEvidenceNodeClick, sourceInspectorModel } from '../src/lib/evidenceGraphModel.ts'
import type { CompanyProfile } from '../src/lib/company.ts'

test('claim and source node click handlers select the matching inspector record', () => {
  const selections: { kind: 'claim' | 'source'; id: string }[] = []
  const onSelect = (selection: { kind: 'claim' | 'source'; id: string }) => selections.push(selection)

  assert.equal(handleEvidenceNodeClick('claim-finding-1', onSelect), true)
  assert.equal(handleEvidenceNodeClick('source-https%3A%2F%2Fsource.example', onSelect), true)
  assert.deepEqual(selections, [
    { kind: 'claim', id: 'finding-1' },
    { kind: 'source', id: 'source-https%3A%2F%2Fsource.example' },
  ])
  assert.equal(handleEvidenceNodeClick('unexpected-node', onSelect), false)
})

test('claim inspector model exposes verification status and reasoning', () => {
  const finding = {
    id: 'finding-1',
    research_run_id: 'run-1',
    claim: 'A synthetic company claim.',
    category: 'operations',
    verification_state: 'unverified',
    confidence: null,
    reasoning: 'The retrieved excerpt does not establish this point.',
    evidence_quality: { quote_presence: 'present', semantic_support: 'not_assessed', human_verification: 'pending' },
    evidence: [],
  } satisfies CompanyProfile['findings'][number]

  assert.deepEqual(claimInspectorModel(finding), {
    title: 'A synthetic company claim.',
    verificationStatus: 'unverified',
    reasoning: 'The retrieved excerpt does not establish this point.',
    evidenceQuality: { quote_presence: 'present', semantic_support: 'not_assessed', human_verification: 'pending' },
  })
})

test('source inspector model exposes source metadata and marks missing records unavailable', () => {
  const source = {
    id: 'source-2',
    research_run_id: 'run-1',
    canonical_url: 'https://source.example/report?id=synthetic',
    title: 'Synthetic source title',
    publisher: 'Synthetic Publisher',
    source_type: 'public_web',
    retrieved_at: '2026-11-28T12:00:00Z',
    published_at: null,
    content_sha256: 'a'.repeat(64),
    availability_status: 'unchecked',
  } satisfies CompanyProfile['sources'][number]

  assert.deepEqual(sourceInspectorModel(source), {
    title: 'Synthetic source title',
    publisher: 'Synthetic Publisher',
    sourceType: 'public_web',
    originalUrl: 'https://source.example/report?id=synthetic',
    retrievedAt: '2026-11-28T12:00:00Z',
    availabilityStatus: 'unchecked',
    contentSha256: 'a'.repeat(64),
    sourceId: 'source-2',
  })

  const missingSource = {
    id: 'source-1',
    research_run_id: 'run-1',
    canonical_url: '',
    title: 'Source record unavailable',
    publisher: 'Historical evidence relationship retained',
    source_type: 'missing_record',
    retrieved_at: '',
    published_at: null,
    content_sha256: null,
    availability_status: 'unavailable',
    missingRecord: true,
  } satisfies Parameters<typeof sourceInspectorModel>[0]

  assert.deepEqual(sourceInspectorModel(missingSource), {
    title: 'Source record unavailable',
    publisher: 'Historical evidence relationship retained',
    sourceType: 'missing_record',
    originalUrl: '',
    retrievedAt: null,
    availabilityStatus: 'unavailable',
    contentSha256: null,
    sourceId: 'source-1',
  })
})
