import '@xyflow/react/dist/style.css'
import { useCallback, useEffect, useMemo, useRef, useState, type RefObject } from 'react'
import { Background, Controls, Handle, MarkerType, Position, ReactFlow, useEdgesState, useNodesState, useReactFlow, type Edge, type Node, type NodeProps } from '@xyflow/react'
import { ExternalLink, Info, ShieldAlert, X } from 'lucide-react'
import { AnimatePresence, motion, useReducedMotion } from 'motion/react'
import type { CompanyProfile } from '../lib/company'
import { buildCorporateRelationshipModel, type RelationshipKind, type RelationshipNode, type RelationshipState } from '../lib/corporateRelationships'
import { layoutCorporateRelationships, type RelationshipKindFilter, type RelationshipStateFilter } from '../lib/corporateRelationshipLayout'

type NodeData = RelationshipNode & { onSelect: (id: string) => void }
type FlowNode = Node<NodeData, 'relationship'>
const kindFilters: { id: RelationshipKindFilter; label: string }[] = [
  { id: 'all', label: 'All relationships' },
  { id: 'officer', label: 'Officers' },
  { id: 'psc_person', label: 'Reported persons with control' },
  { id: 'corporate_controller', label: 'Corporate controllers' },
  { id: 'entitled_entity', label: 'Charge beneficiaries' },
]
const kindColors: Record<RelationshipKind, string> = {
  company: '#b7a5ff',
  officer: '#9eafff',
  psc_person: '#d9a9ee',
  corporate_controller: '#7fd0b1',
  entitled_entity: '#e5c27e',
}

function stateLabel(state: RelationshipState) {
  if (state === 'current') return 'Current register record'
  if (state === 'historical') return 'Historical register record'
  if (state === 'current_registry') return 'Current charge register status'
  return 'Status unavailable'
}

function nodeCategoryLabel(node: RelationshipNode) {
  if (node.kind === 'company') return 'Selected company'
  if (node.kind === 'officer') return 'Director or officer'
  if (node.kind === 'psc_person') return 'Person · reported control'
  if (node.kind === 'corporate_controller') return 'Entity · reported control'
  return 'Corporate charge link'
}

function FlowRelationshipNode({ data }: NodeProps<FlowNode>) {
  const company = data.kind === 'company'
  return <div className={`cs-rel-node ${company ? 'company' : data.kind}`} style={{ '--relationship-color': kindColors[data.kind] } as React.CSSProperties}>
    {company ? <>
      <Handle type="target" position={Position.Left} id="target-left" className="cs-rel-handle" />
      <Handle type="target" position={Position.Right} id="target-right" className="cs-rel-handle" />
    </> : <Handle
      type="source"
      position={['corporate_controller', 'entitled_entity'].includes(data.kind) ? Position.Left : Position.Right}
      id={['corporate_controller', 'entitled_entity'].includes(data.kind) ? 'source-left' : 'source-right'}
      className="cs-rel-handle"
    />}
    <button type="button" className="cs-rel-node-select nodrag nopan" aria-label={`Inspect ${company ? 'company' : data.caption}: ${data.label}`} onClick={() => data.onSelect(data.id)}>
      <span className="cs-rel-node-kind">{nodeCategoryLabel(data)}</span>
      <strong>{data.label}</strong>
      <small>{company ? data.caption : stateLabel(data.state)}</small>
    </button>
  </div>
}

const nodeTypes = { relationship: FlowRelationshipNode }

function RelationshipFitView({ revision, reducedMotion, viewportRef }: { revision: string; reducedMotion: boolean; viewportRef: RefObject<HTMLDivElement | null> }) {
  const { fitView } = useReactFlow()
  useEffect(() => {
    let frame = 0
    const refit = () => {
      cancelAnimationFrame(frame)
      frame = requestAnimationFrame(() => {
      void fitView({ padding: 0.14, minZoom: 0.12, maxZoom: 1.05, duration: reducedMotion ? 0 : 220 })
      })
    }
    refit()
    const viewport = viewportRef.current
    const observer = viewport ? new ResizeObserver(refit) : null
    if (viewport && observer) observer.observe(viewport)
    return () => {
      cancelAnimationFrame(frame)
      observer?.disconnect()
    }
  }, [fitView, reducedMotion, revision, viewportRef])
  return null
}

export function RelationshipsTab({ profile, snapshot }: { profile: CompanyProfile; snapshot: CompanyProfile['snapshots'][number] | undefined }) {
  const model = useMemo(() => buildCorporateRelationshipModel(profile, snapshot), [profile, snapshot])
  const [kindFilter, setKindFilter] = useState<RelationshipKindFilter>('all')
  const [stateFilter, setStateFilter] = useState<RelationshipStateFilter>('all')
  const [officerLimit, setOfficerLimit] = useState(6)
  const [detailsOpen, setDetailsOpen] = useState(false)
  const [selectedId, setSelectedId] = useState('company')
  const reducedMotion = useReducedMotion()
  const viewportRef = useRef<HTMLDivElement | null>(null)
  const onSelect = useCallback((id: string) => {
    setSelectedId(id)
    setDetailsOpen(true)
  }, [])
  const layout = useMemo(() => layoutCorporateRelationships(model, kindFilter, stateFilter, officerLimit), [model, kindFilter, stateFilter, officerLimit])
  const positionsById = useMemo(() => new Map(layout.positions.map((position) => [position.id, position])), [layout.positions])
  const reactFlowNodes = useMemo<FlowNode[]>(() => layout.positions.map((position) => {
    const relationshipNode = layout.visibleNodes.find((node) => node.id === position.id) as RelationshipNode
    return {
      id: position.id,
      type: 'relationship',
      position: { x: position.x, y: position.y },
      data: { ...relationshipNode, onSelect },
      draggable: true,
      style: { width: position.width, height: position.height },
    }
  }), [layout.positions, layout.visibleNodes, onSelect])
  const reactFlowEdges = useMemo<Edge[]>(() => layout.visibleRelationships.map((relationship) => {
    const sourceNode = model.nodes.find((node) => node.id === relationship.source)
    const sourcePosition = positionsById.get(relationship.source)
    const companyPosition = positionsById.get('company')
    const sourceIsRightOfCompany = Boolean(sourcePosition && companyPosition && sourcePosition.x > companyPosition.x)
    return {
      id: relationship.id,
      source: relationship.source,
      target: relationship.target,
      sourceHandle: sourceIsRightOfCompany ? 'source-left' : 'source-right',
      targetHandle: sourceIsRightOfCompany ? 'target-right' : 'target-left',
      type: 'smoothstep',
      style: { stroke: kindColors[sourceNode?.kind || 'officer'], strokeWidth: 2 },
      markerEnd: { type: MarkerType.ArrowClosed, color: kindColors[sourceNode?.kind || 'officer'], width: 14, height: 14 },
    }
  }), [layout.visibleRelationships, model.nodes, positionsById])
  const fitRevision = `${model.companyId}:${model.snapshotVersion ?? 'none'}:${kindFilter}:${stateFilter}:${officerLimit}:${layout.positions.length}:${detailsOpen}`
  const [nodes, setNodes, onNodesChange] = useNodesState<FlowNode>(reactFlowNodes)
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>(reactFlowEdges)

  useEffect(() => {
    setNodes(reactFlowNodes)
    setEdges(reactFlowEdges)
    if (!reactFlowNodes.some((node) => node.id === selectedId)) setSelectedId('company')
  }, [reactFlowNodes, reactFlowEdges, selectedId, setEdges, setNodes])

  const selectedNode = model.nodes.find((node) => node.id === selectedId) || model.nodes[0]
  const selectedRelationship = model.relationships.find((relationship) => relationship.source === selectedId)
  const countFor = (kind: RelationshipKind) => model.nodes.filter((node) => node.kind === kind).length
  const sourceUrl = selectedNode?.sourceUrl || model.companyUrl

  return <motion.section className="cs-profile-tab-content cs-relationships" aria-labelledby="relationships-heading" initial={reducedMotion ? false : { opacity: 0, y: 7 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: reducedMotion ? 0 : .24, ease: [.22, 1, .36, 1] }}>
    <div className="cs-profile-section-heading"><div><span className="cs-kicker">CAPTURED CORPORATE CONNECTIONS</span><h3 id="relationships-heading">Corporate relationships</h3></div><span className="cs-profile-version">Snapshot v{model.snapshotVersion ?? '—'}</span></div>
    <p className="cs-relationships-caveat"><ShieldAlert size={14} /> Relationships reproduce captured register records. Matching names do not prove identity or affiliation; significant-control records are not a complete ownership map. Charge beneficiaries show only captured corporate entities, and charge status does not establish a debt balance.</p>
    <div className="cs-relationships-coverage" aria-label="Relationship record coverage">
      {model.coverage.map((item) => <span key={item.kind}><i style={{ backgroundColor: kindColors[item.kind] }} />{kindLabel(item.kind)} · {item.status}</span>)}
      <small>{model.capturedAt ? `Captured ${model.capturedAt.replace('T', ' ').replace('Z', ' UTC')}` : 'No snapshot capture time available'}</small>
    </div>
    <div className="cs-relationships-toolbar">
      <div className="cs-relationship-filter" role="group" aria-label="Filter relationship type">{kindFilters.map((filter) => <button key={filter.id} type="button" aria-pressed={kindFilter === filter.id} onClick={() => setKindFilter(filter.id)}>{filter.label}{filter.id !== 'all' && <span>{countFor(filter.id)}</span>}</button>)}</div>
      <div className="cs-relationship-filter temporal" role="group" aria-label="Filter relationship status">{(['all', 'current', 'historical'] as const).map((state) => <button key={state} type="button" aria-pressed={stateFilter === state} onClick={() => setStateFilter(state)}>{state === 'all' ? 'All status' : state === 'current' ? 'Current' : 'Historical'}</button>)}</div>
    </div>
    {(layout.omittedOfficerCount > 0 || layout.visibleOfficerCount > 6) && <div className="cs-rel-officer-progress" aria-live="polite">
      <span>Showing {layout.visibleOfficerCount} of {layout.filteredOfficerCount} matching officer records</span>
      {layout.omittedOfficerCount > 0
        ? <button type="button" onClick={() => setOfficerLimit((limit) => limit + 6)}>Show 6 more · {layout.omittedOfficerCount} hidden</button>
        : <button type="button" onClick={() => setOfficerLimit(6)}>Show fewer</button>}
    </div>}
    <div className="cs-relationships-legend" aria-label="Relationship legend">{kindFilters.slice(1).map((filter) => <span key={filter.id}><i style={{ backgroundColor: kindColors[filter.id as RelationshipKind] }} />{filter.label}</span>)}</div>
    <div className={`cs-relationships-layout ${detailsOpen ? 'details-open' : 'details-collapsed'}`}>
      <div ref={viewportRef} className="cs-rel-flow-scroll" aria-label="Corporate relationship network">
        {!layout.visibleRelationships.length && <div className="cs-relationships-empty"><Info size={15} />No relationships match the selected filters. The saved snapshot may also have incomplete or unavailable coverage.</div>}
        <div className="cs-relationships-canvas" aria-label="Interactive corporate relationship network">
          <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onNodeClick={(_event, node) => onSelect(node.id)}
          nodeTypes={nodeTypes}
          nodesDraggable
          nodesConnectable={false}
          elementsSelectable
          fitView
          fitViewOptions={{ padding: 0.14, minZoom: 0.12, maxZoom: 1.05 }}
          colorMode="dark"
          proOptions={{ hideAttribution: true }}
        >
          <RelationshipFitView revision={fitRevision} reducedMotion={Boolean(reducedMotion)} viewportRef={viewportRef} />
          <Background color="#454155" gap={30} size={1} />
          <Controls showInteractive={false} />
          </ReactFlow>
        </div>
      </div>
      <motion.aside layout transition={{ duration: reducedMotion ? 0 : .22, ease: [.22, 1, .36, 1] }} className={`cs-relationship-detail ${detailsOpen ? 'is-open' : 'is-collapsed'}`} aria-label="Selected relationship details" aria-live="polite">
        <AnimatePresence mode="wait" initial={false}>{!detailsOpen ? <motion.button key="collapsed" className="cs-rel-details-collapsed" type="button" aria-label="Show selected relationship details" aria-expanded="false" onClick={() => setDetailsOpen(true)} initial={reducedMotion ? false : { opacity: 0, scale: .96 }} animate={{ opacity: 1, scale: 1 }} exit={reducedMotion ? undefined : { opacity: 0, scale: .96 }}><Info size={15} /><span>Details</span></motion.button> : <motion.div key="expanded" className="cs-rel-detail-content" initial={reducedMotion ? false : { opacity: 0, x: 6 }} animate={{ opacity: 1, x: 0 }} exit={reducedMotion ? undefined : { opacity: 0, x: 4 }} transition={{ duration: reducedMotion ? 0 : .18 }}>
        <div className="cs-rel-details-heading"><span className="cs-kicker">RECORD DETAILS</span><button type="button" aria-label="Hide relationship details" aria-expanded="true" onClick={() => setDetailsOpen(false)}><X size={14} /></button></div>
        <h4>{selectedNode?.label || profile.name}</h4>
        <span className="cs-rel-detail-kind" style={{ color: kindColors[selectedNode?.kind || 'company'] }}>{selectedNode ? kindLabel(selectedNode.kind) : 'Company'}</span>
        <p>{selectedNode?.caption}</p>
        {selectedNode && <div className="cs-relationship-detail-state">{selectedNode.kind === 'company' ? 'Selected company · latest saved profile' : stateLabel(selectedNode.state)}</div>}
        {selectedRelationship && <div className="cs-relationship-detail-label">Relationship · {selectedRelationship.label}</div>}
        <ul>{(selectedNode?.details || []).map((detail, index) => <li key={`${index}-${detail}`}>{detail}</li>)}</ul>
        {selectedNode?.officialIdentifier && <small className="cs-relationship-id">Official identifier · {selectedNode.officialIdentifier}</small>}
        {selectedNode?.sourceUrl && <a className="cs-governance-source" href={sourceUrl} target="_blank" rel="noreferrer"><ExternalLink size={12} /> Open official registry source</a>}
        <small className="cs-relationship-note">A captured relationship is not an independent identity match. Verify the source record and current register before relying on it.</small>
        </motion.div>}</AnimatePresence>
      </motion.aside>
    </div>
  </motion.section>
}

function kindLabel(kind: RelationshipKind) {
  const labels: Record<RelationshipKind, string> = {
    company: 'Selected company',
    officer: 'Director or officer',
    psc_person: 'Reported person with significant control',
    corporate_controller: 'Reported corporate controller',
    entitled_entity: 'Corporate person entitled under charge',
  }
  return labels[kind]
}
