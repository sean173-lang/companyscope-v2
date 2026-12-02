import type { CorporateRelationshipModel, RelationshipKind } from './corporateRelationships'

export type RelationshipKindFilter = 'all' | Exclude<RelationshipKind, 'company'>
export type RelationshipStateFilter = 'all' | 'current' | 'historical'

export type PositionedRelationshipNode = {
  id: string
  kind: RelationshipKind
  label: string
  x: number
  y: number
  width: number
  height: number
}

const columnX: Record<RelationshipKind, number> = {
  officer: 20,
  psc_person: 220,
  company: 440,
  corporate_controller: 670,
  entitled_entity: 870,
}

const nodeSize: Record<RelationshipKind, { width: number; height: number }> = {
  company: { width: 188, height: 82 },
  officer: { width: 164, height: 72 },
  psc_person: { width: 164, height: 72 },
  corporate_controller: { width: 164, height: 72 },
  entitled_entity: { width: 164, height: 72 },
}

const groupOrder: RelationshipKind[] = ['officer', 'psc_person', 'company', 'corporate_controller', 'entitled_entity']
const rowHeight = 88

export function layoutCorporateRelationships(
  model: CorporateRelationshipModel,
  kindFilter: RelationshipKindFilter,
  stateFilter: RelationshipStateFilter,
  officerLimit = 6,
) {
  const nodesById = new Map(model.nodes.map((node) => [node.id, node]))
  const filteredRelationships = model.relationships.filter((relationship) => {
    const sourceNode = nodesById.get(relationship.source)
    const kindMatch = kindFilter === 'all' || sourceNode?.kind === kindFilter
    const stateMatch = stateFilter === 'all'
      || (stateFilter === 'current' && ['current', 'current_registry'].includes(relationship.state))
      || (stateFilter === 'historical' && relationship.state === 'historical')
    return kindMatch && stateMatch
  })

  const visibleIds = new Set(filteredRelationships.flatMap((relationship) => [relationship.source, relationship.target]))
  visibleIds.add('company')
  const filteredNodes = model.nodes.filter((node) => visibleIds.has(node.id))
  const filteredOfficers = filteredNodes.filter((node) => node.kind === 'officer')
  const shownOfficerIds = new Set(filteredOfficers.slice(0, Math.max(0, officerLimit)).map((node) => node.id))
  const omittedOfficerCount = Math.max(0, filteredOfficers.length - shownOfficerIds.size)
  const visibleNodes = filteredNodes.filter((node) => node.kind !== 'officer' || shownOfficerIds.has(node.id))
  const visibleNodeIds = new Set(visibleNodes.map((node) => node.id))
  const visibleRelationships = filteredRelationships.filter((relationship) =>
    visibleNodeIds.has(relationship.source) && visibleNodeIds.has(relationship.target),
  )

  const grouped = new Map(groupOrder.map((kind) => [kind, visibleNodes.filter((node) => node.kind === kind)]))
  const maxRows = Math.max(1, ...[...grouped.entries()].filter(([kind]) => kind !== 'company').map(([, group]) => group.length))
  const height = Math.max(500, 128 + maxRows * rowHeight)
  const positions: PositionedRelationshipNode[] = []

  for (const kind of groupOrder) {
    const group = grouped.get(kind) || []
    const size = nodeSize[kind]
    const groupHeight = group.length * size.height + Math.max(0, group.length - 1) * (rowHeight - size.height)
    const startY = kind === 'company' ? (height - size.height) / 2 : (height - groupHeight) / 2
    group.forEach((node, index) => {
      positions.push({
        id: node.id,
        kind,
        label: node.label,
        x: columnX[kind],
        y: startY + index * rowHeight,
        width: size.width,
        height: size.height,
      })
    })
  }

  return {
    positions,
    visibleNodes,
    visibleRelationships,
    filteredOfficerCount: filteredOfficers.length,
    visibleOfficerCount: shownOfficerIds.size,
    omittedOfficerCount,
    width: 1054,
    height,
  }
}
