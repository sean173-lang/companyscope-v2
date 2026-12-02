import assert from 'node:assert/strict'
import test from 'node:test'
import { buildCorporateRelationshipModel } from '../src/lib/corporateRelationships.ts'
import { layoutCorporateRelationships } from '../src/lib/corporateRelationshipLayout.ts'
import type { CompanyProfile } from '../src/lib/company.ts'

const profile = {
  id: 'company-1',
  name: 'Synthetic Example Limited',
  jurisdiction: 'GB',
  register_id: '01234567',
  legal_form: 'private-limited-company',
  status: 'active',
  incorporation_date: '2001-02-03',
  last_researched_at: '2026-11-28T12:00:00Z',
  latest_snapshot_version: 4,
  latest_snapshot_at: '2026-11-28T12:00:00Z',
  registered_address: null,
  snapshots: [],
  research_runs: [], sources: [], findings: [], reports: [], changes: [],
} satisfies Omit<CompanyProfile, 'snapshots'> & { snapshots: [] }

const snapshot = {
  id: 'snapshot-4',
  version: 4,
  captured_at: '2026-11-28T12:00:00Z',
  data: {
    registry_profile: { data: {
      governance: {
        officers: { status: 'complete', items: [
          { name: 'Jordan Example', role: 'director', status: 'current', appointed_on: '2022-05-01', official_identifier: 'officer-1' },
          { name: 'Jordan Example', role: 'secretary', status: 'former', appointed_on: '2019-01-02', resigned_on: '2021-08-03', official_identifier: 'officer-2' },
          { name: 'Unclassified Officer', role: 'director' },
        ] },
        significant_control: { status: 'complete', items: [
          { name: 'Taylor Example', entity_type: 'individual-person-with-significant-control', status: 'current', notified_on: '2022-05-04', natures_of_control: ['ownership-of-shares-25-to-50-percent'], official_identifier: 'psc-1' },
          { name: 'Synthetic Holdings Limited', entity_type: 'corporate-entity-person-with-significant-control', status: 'former', ceased_on: '2023-02-01', natures_of_control: ['significant-influence-or-control'], official_identifier: 'psc-2' },
          { name: 'Do not map this statement', entity_type: 'persons-with-significant-control-statement', statement: true, status: 'current' },
        ] },
      },
      risk: { charges: { status: 'complete', items: [
        { charge_id: 'charge-8', charge_number: 8, status: 'satisfied', created_on: '2020-02-01', satisfied_on: '2024-03-03', corporate_entities_entitled: [{ name: 'Synthetic Holdings Limited', registry_role: 'person-entitled' }] },
        { charge_number: 9, status: 'outstanding', corporate_entities_entitled: [{ name: 'Example Trustee Limited', registry_role: 'person-entitled' }] },
      ] } },
    } },
  },
} satisfies CompanyProfile['snapshots'][number]

test('relationship model uses captured officer, PSC, corporate controller and charge-entitled records only', () => {
  const model = buildCorporateRelationshipModel(profile, snapshot)
  assert.equal(model.nodes[0].id, 'company')
  assert.equal(model.nodes[0].label, profile.name)
  assert.equal(model.relationships.length, 7)
  assert.equal(model.nodes.some((node) => node.label === 'Do not map this statement'), false)
  assert.equal(model.nodes.some((node) => node.label === 'Unclassified Officer' && node.state === 'unknown'), true)
  assert.ok(model.nodes.some((node) => node.kind === 'officer' && node.label === 'Jordan Example' && node.state === 'current'))
  assert.ok(model.nodes.some((node) => node.kind === 'officer' && node.label === 'Jordan Example' && node.state === 'historical'))
  assert.ok(model.nodes.some((node) => node.kind === 'corporate_controller' && node.label === 'Synthetic Holdings Limited'))
  assert.ok(model.nodes.some((node) => node.kind === 'entitled_entity' && node.label === 'Synthetic Holdings Limited'))
  assert.equal(model.nodes.filter((node) => node.label === 'Synthetic Holdings Limited').length, 2)
  assert.ok(model.relationships.some((relationship) => relationship.state === 'historical' && relationship.details.some((detail) => detail.includes('underlying obligation'))))
  assert.ok(model.relationships.every((relationship) => relationship.target === 'company'))
  assert.ok(model.nodes.filter((node) => node.sourceUrl).every((node) => node.sourceUrl?.startsWith('https://find-and-update.company-information.service.gov.uk/company/01234567')))
})

test('missing snapshot does not manufacture relationships or imply empty complete coverage', () => {
  const model = buildCorporateRelationshipModel(profile, undefined)
  assert.equal(model.relationships.length, 0)
  assert.equal(model.nodes.length, 1)
  assert.ok(model.coverage.every((item) => item.status.startsWith('unavailable')))
})

test('relationship layout keeps compact nodes in bounds and puts the selected company at the visual center', () => {
  const model = buildCorporateRelationshipModel(profile, snapshot)
  const layout = layoutCorporateRelationships(model, 'all', 'all')
  const company = layout.positions.find((position) => position.id === 'company')
  assert.ok(company)
  assert.equal(company.x, 440)
  assert.ok(company.width <= 188)
  assert.ok(company.height <= 82)
  assert.ok(layout.positions.every((position) => position.x >= 0 && position.y >= 0))
  assert.ok(layout.positions.every((position) => position.x + position.width <= layout.width))
  assert.ok(layout.positions.every((position) => position.y + position.height <= layout.height))
  for (let first = 0; first < layout.positions.length; first += 1) {
    for (let second = first + 1; second < layout.positions.length; second += 1) {
      const a = layout.positions[first]
      const b = layout.positions[second]
      const overlapX = a.x < b.x + b.width && a.x + a.width > b.x
      const overlapY = a.y < b.y + b.height && a.y + a.height > b.y
      assert.equal(overlapX && overlapY, false, `${a.id} should not overlap ${b.id}`)
    }
  }
})

test('large officer groups use progressive disclosure and filters keep the company node visible', () => {
  const company = buildCorporateRelationshipModel(profile, undefined).nodes[0]
  const officers = Array.from({ length: 20 }, (_, index) => ({
    id: `officer:${index}`,
    kind: 'officer' as const,
    label: `Director ${index + 1}`,
    state: 'current' as const,
    caption: 'Director',
    details: [],
    sourceUrl: null,
    officialIdentifier: String(index + 1),
  }))
  const model = {
    companyId: profile.id,
    companyUrl: 'https://find-and-update.company-information.service.gov.uk/company/01234567',
    capturedAt: null,
    snapshotVersion: null,
    nodes: [company, ...officers],
    relationships: officers.map((officer) => ({
      id: `relationship:${officer.id}`,
      source: officer.id,
      target: 'company',
      label: 'Director',
      state: 'current' as const,
      details: [],
      sourceUrl: null,
    })),
    coverage: [],
  }
  const initial = layoutCorporateRelationships(model, 'all', 'all')
  assert.equal(initial.visibleOfficerCount, 6)
  assert.equal(initial.omittedOfficerCount, 14)
  assert.equal(initial.visibleRelationships.length, 6)
  assert.ok(initial.positions.some((position) => position.id === 'company'))

  const expanded = layoutCorporateRelationships(model, 'officer', 'current', 12)
  assert.equal(expanded.filteredOfficerCount, 20)
  assert.equal(expanded.visibleOfficerCount, 12)
  assert.equal(expanded.omittedOfficerCount, 8)
  assert.equal(expanded.visibleRelationships.length, 12)
  assert.ok(expanded.positions.every((position) => position.x + position.width <= expanded.width))
})
