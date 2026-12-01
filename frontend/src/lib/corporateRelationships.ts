import type { CompanyProfile } from './company'

export type RelationshipKind = 'company' | 'officer' | 'psc_person' | 'corporate_controller' | 'entitled_entity'
export type RelationshipState = 'current' | 'historical' | 'unknown' | 'current_registry'

export type RelationshipNode = {
  id: string
  kind: RelationshipKind
  label: string
  state: RelationshipState
  caption: string
  details: string[]
  sourceUrl: string | null
  officialIdentifier: string | null
}

export type CorporateRelationship = {
  id: string
  source: string
  target: string
  label: string
  state: RelationshipState
  details: string[]
  sourceUrl: string | null
}

export type CorporateRelationshipModel = {
  companyId: string
  companyUrl: string
  capturedAt: string | null
  snapshotVersion: number | null
  nodes: RelationshipNode[]
  relationships: CorporateRelationship[]
  coverage: { kind: RelationshipKind; status: string; captured: number }[]
}

type RecordMap = Record<string, unknown>
type Snapshot = CompanyProfile['snapshots'][number]

function objectValue(value: unknown): RecordMap | null {
  return value && typeof value === 'object' && !Array.isArray(value) ? value as RecordMap : null
}

function items(value: unknown): RecordMap[] {
  const collection = objectValue(value)
  return Array.isArray(collection?.items)
    ? collection.items.filter((item): item is RecordMap => Boolean(item) && typeof item === 'object')
    : []
}

function text(value: unknown, fallback = ''): string {
  return typeof value === 'string' && value.trim() ? value.trim() : fallback
}

function dateText(value: unknown, label: string): string | null {
  const valueText = text(value)
  return valueText ? `${label} ${valueText}` : null
}

function sourcePath(companyUrl: string, collection: string): string {
  return `${companyUrl}/${collection}`
}

function chargeUrl(companyUrl: string, charge: RecordMap): string {
  const chargeId = text(charge.charge_id)
  return chargeId && /^[A-Za-z0-9_-]+$/.test(chargeId)
    ? `${companyUrl}/charges/${encodeURIComponent(chargeId)}`
    : sourcePath(companyUrl, 'charges')
}

function collectionState(value: unknown, count: number): string {
  const status = text(objectValue(value)?.status, 'unavailable').replaceAll('_', ' ')
  return `${status} · ${count} captured`
}

function isCorporateController(record: RecordMap): boolean {
  return /corporate|legal-entity|firm/i.test(text(record.entity_type))
}

export function buildCorporateRelationshipModel(
  profile: CompanyProfile,
  snapshot: Snapshot | undefined,
): CorporateRelationshipModel {
  const companyUrl = `https://find-and-update.company-information.service.gov.uk/company/${encodeURIComponent(profile.register_id)}`
  const data = objectValue(objectValue(snapshot?.data.registry_profile)?.data)
  const governance = objectValue(data?.governance)
  const risk = objectValue(data?.risk)
  const officerCollection = governance?.officers
  const pscCollection = governance?.significant_control
  const chargeCollection = risk?.charges
  const officers = items(officerCollection)
  const pscRecords = items(pscCollection).filter((record) => record.statement !== true)
  const charges = items(chargeCollection)

  const companyNode: RelationshipNode = {
    id: 'company',
    kind: 'company',
    label: profile.name,
    state: 'unknown',
    caption: `${profile.register_id} · ${profile.status || 'Status not reported'}`,
    details: [
      profile.legal_form ? `Legal form · ${profile.legal_form}` : 'Legal form not recorded',
      profile.incorporation_date ? `Incorporated · ${profile.incorporation_date}` : 'Incorporation date not recorded',
      snapshot ? `Snapshot v${snapshot.version} · captured ${snapshot.captured_at}` : 'No saved snapshot available',
    ],
    sourceUrl: companyUrl,
    officialIdentifier: profile.register_id,
  }

  const nodes: RelationshipNode[] = [companyNode]
  const relationships: CorporateRelationship[] = []
  const addRelationship = (node: RelationshipNode, relationship: CorporateRelationship) => {
    nodes.push(node)
    relationships.push(relationship)
  }

  officers.forEach((officer, index) => {
    const former = officer.status === 'former' || Boolean(officer.resigned_on)
    const current = officer.status === 'current'
    const state: RelationshipState = former ? 'historical' : current ? 'current' : 'unknown'
    const id = `officer:${text(officer.official_identifier, String(index))}:${index}`
    const role = text(officer.role, 'Officer role not reported')
    const name = text(officer.name, 'Officer name not reported')
    const details = [
      `Registry role · ${role}`,
      dateText(officer.appointed_on, 'Appointed') || 'Appointment date not reported',
      dateText(officer.resigned_on, 'Resigned') || (state === 'current' ? 'No resignation date recorded' : 'Resignation date not reported'),
      state === 'unknown' ? 'Current/former status not established in this record' : `Record status · ${former ? 'former' : 'current'}`,
    ]
    const node: RelationshipNode = {
      id,
      kind: 'officer',
      label: name,
      state,
      caption: role,
      details,
      sourceUrl: sourcePath(companyUrl, 'officers'),
      officialIdentifier: text(officer.official_identifier) || null,
    }
    addRelationship(node, {
      id: `relationship:${id}`,
      source: id,
      target: 'company',
      label: role,
      state,
      details,
      sourceUrl: node.sourceUrl,
    })
  })

  pscRecords.forEach((record, index) => {
    const entityType = text(record.entity_type, 'control type not reported')
    const corporate = isCorporateController(record)
    const former = record.status === 'former' || Boolean(record.ceased_on)
    const current = record.status === 'current'
    const state: RelationshipState = former ? 'historical' : current ? 'current' : 'unknown'
    const kind: RelationshipKind = corporate ? 'corporate_controller' : 'psc_person'
    const id = `${kind}:${text(record.official_identifier, String(index))}:${index}`
    const name = text(record.name, corporate ? 'Corporate controller not named' : 'Controller not named')
    const controlValues = Array.isArray(record.natures_of_control)
      ? record.natures_of_control.filter((item): item is string => typeof item === 'string')
      : []
    const details = [
      `Reported record type · ${entityType}`,
      ...controlValues.map((value) => `Nature of control · ${value.replaceAll('-', ' ')}`),
      dateText(record.notified_on, 'Notified') || 'Notification date not reported',
      dateText(record.ceased_on, 'Ceased') || (state === 'current' ? 'No cessation date recorded' : 'Cessation date not reported'),
      state === 'unknown' ? 'Current/former status not established in this record' : `Record status · ${former ? 'former' : 'current'}`,
      'Reported significant control is not a complete ownership or ultimate beneficial ownership finding.',
    ]
    const node: RelationshipNode = {
      id,
      kind,
      label: name,
      state,
      caption: corporate ? 'Corporate entity · reported significant control' : 'Person · reported significant control',
      details,
      sourceUrl: sourcePath(companyUrl, 'persons-with-significant-control'),
      officialIdentifier: text(record.official_identifier) || null,
    }
    addRelationship(node, {
      id: `relationship:${id}`,
      source: id,
      target: 'company',
      label: 'Reported significant control',
      state,
      details,
      sourceUrl: node.sourceUrl,
    })
  })

  charges.forEach((charge, chargeIndex) => {
    const chargeNumber = text(charge.charge_number, 'not reported')
    const status = text(charge.status, 'status unavailable')
    const state: RelationshipState = ['satisfied', 'fully-satisfied'].includes(status)
      ? 'historical'
      : status === 'outstanding' || status === 'part-satisfied'
        ? 'current_registry'
        : 'unknown'
    const entitled = Array.isArray(charge.corporate_entities_entitled)
      ? charge.corporate_entities_entitled.filter((item): item is RecordMap => Boolean(item) && typeof item === 'object')
      : []
    entitled.forEach((entity, entityIndex) => {
      const id = `entitled:${text(charge.charge_id, String(chargeIndex))}:${entityIndex}`
      const name = text(entity.name, 'Entity name not reported')
      const details = [
        'Companies House lists this corporate entity as a person entitled under the charge.',
        `Charge number · ${chargeNumber}`,
        `Charge register status · ${status}`,
        dateText(charge.created_on, 'Created') || 'Creation date not reported',
        dateText(charge.satisfied_on, 'Marked satisfied') || 'Satisfaction date not reported',
        'Charge status does not establish an unpaid balance, repayment, or the current amount of any underlying obligation.',
      ]
      const node: RelationshipNode = {
        id,
        kind: 'entitled_entity',
        label: name,
        state,
        caption: `Person entitled · charge ${chargeNumber}`,
        details,
        sourceUrl: chargeUrl(companyUrl, charge),
        officialIdentifier: text(charge.charge_id) || null,
      }
      addRelationship(node, {
        id: `relationship:${id}`,
        source: id,
        target: 'company',
        label: 'Person entitled under registered charge',
        state,
        details,
        sourceUrl: node.sourceUrl,
      })
    })
  })

  return {
    companyId: profile.id,
    companyUrl,
    capturedAt: snapshot?.captured_at || null,
    snapshotVersion: snapshot?.version ?? null,
    nodes,
    relationships,
    coverage: [
      { kind: 'officer', status: collectionState(officerCollection, officers.length), captured: officers.length },
      { kind: 'psc_person', status: collectionState(pscCollection, pscRecords.filter((record) => !isCorporateController(record)).length), captured: pscRecords.filter((record) => !isCorporateController(record)).length },
      { kind: 'corporate_controller', status: collectionState(pscCollection, pscRecords.filter(isCorporateController).length), captured: pscRecords.filter(isCorporateController).length },
      { kind: 'entitled_entity', status: collectionState(chargeCollection, charges.reduce((sum, charge) => sum + (Array.isArray(charge.corporate_entities_entitled) ? charge.corporate_entities_entitled.length : 0), 0)), captured: relationships.filter((relationship) => relationship.label === 'Person entitled under registered charge').length },
    ],
  }
}
