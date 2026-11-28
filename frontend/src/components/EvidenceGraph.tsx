import { useMemo, useState } from 'react'
import { ArrowUpRight, CircleHelp } from 'lucide-react'
import { Background, Controls, ReactFlow, Position, type Edge, type Node, type NodeMouseHandler } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import type { CompanyProfile } from '../lib/company'
import { EvidenceInspector } from './EvidenceInspector'
import { handleEvidenceNodeClick } from '../lib/evidenceGraphModel'

type GraphSource = CompanyProfile['sources'][number] & {
  graphId: string
  aliases: string[]
  missingRecord?: boolean
}
type Relation = { finding: CompanyProfile['findings'][number]; source: GraphSource; locator: string | null }

function sourceKey(value: string): string {
  try {
    const url = new URL(value)
    url.hash = ''
    url.hostname = url.hostname.toLowerCase()
    if ((url.protocol === 'https:' && url.port === '443') || (url.protocol === 'http:' && url.port === '80')) url.port = ''
    url.pathname = url.pathname.replace(/\/$/, '') || '/'
    return url.toString()
  } catch {
    return value.trim()
  }
}

function isOfficialRegistry(source: GraphSource): boolean {
  if (source.source_type === 'official_registry') return true
  try {
    return /(^|\.)companieshouse\.gov\.uk$/i.test(new URL(source.canonical_url).hostname)
  } catch {
    return false
  }
}

function safeExternalUrl(value: string): string | null {
  try {
    const url = new URL(value)
    return (url.protocol === 'https:' || url.protocol === 'http:') && !url.username && !url.password
      ? url.toString()
      : null
  } catch {
    return null
  }
}

function availabilityLabel(source: GraphSource): string {
  if (source.missingRecord || source.availability_status === 'unavailable') return 'Source record unavailable'
  if (!safeExternalUrl(source.canonical_url)) return 'No usable source URL stored'
  if (source.availability_status === 'accessible_at_retrieval') return 'Official registry API responded at retrieval'
  return 'Publisher page unchecked'
}

export default function EvidenceGraph({ profile }: { profile: CompanyProfile }) {
  const [selected, setSelected] = useState<{ kind: 'claim' | 'source'; id: string } | null>(null)

  const { sources, relations } = useMemo(() => {
    const grouped = new Map<string, GraphSource>()
    const idToKey = new Map<string, string>()
    for (const source of profile.sources) {
      const key = sourceKey(source.canonical_url)
      const existing = grouped.get(key)
      if (existing) {
        existing.aliases.push(source.id)
        if (source.source_type === 'official_registry' && existing.source_type !== 'official_registry') {
          grouped.set(key, { ...source, graphId: existing.graphId, aliases: existing.aliases })
        }
      } else {
        grouped.set(key, { ...source, graphId: `source-${encodeURIComponent(key)}`, aliases: [source.id] })
      }
      idToKey.set(source.id, key)
    }

    const allRelations: Relation[] = []
    for (const finding of profile.findings) {
      for (const evidence of finding.evidence) {
        let key = idToKey.get(evidence.source_id)
        let source = key ? grouped.get(key) : undefined
        if (!source) {
          key = 'missing:' + evidence.source_id
          source = grouped.get(key)
          if (!source) {
            source = {
              id: evidence.source_id,
              research_run_id: finding.research_run_id,
              canonical_url: '',
              title: 'Source record unavailable',
              publisher: 'Historical evidence relationship retained',
              source_type: 'missing_record',
              retrieved_at: '',
              published_at: null,
              content_sha256: null,
              availability_status: 'unavailable',
              graphId: 'source-missing-' + evidence.source_id,
              aliases: [evidence.source_id],
              missingRecord: true,
            }
            grouped.set(key, source)
          }
        }
        allRelations.push({ finding, source, locator: evidence.locator })
      }
    }

    const claimOrder = new Map(profile.findings.map((finding, index) => [finding.id, index]))
    const sortedSources = [...grouped.values()].sort((a, b) => {
      const registryPriority = Number(isOfficialRegistry(b)) - Number(isOfficialRegistry(a))
      if (registryPriority !== 0) return registryPriority
      const meanPosition = (source: GraphSource) => {
        const related = allRelations.filter((relation) => relation.source.graphId === source.graphId)
        if (!related.length) return Number.MAX_SAFE_INTEGER
        return related.reduce((sum, relation) => sum + (claimOrder.get(relation.finding.id) ?? 0), 0) / related.length
      }
      const positionDifference = meanPosition(a) - meanPosition(b)
      if (Number.isFinite(positionDifference) && positionDifference !== 0) return positionDifference
      return Number(isOfficialRegistry(b)) - Number(isOfficialRegistry(a)) || a.title?.localeCompare(b.title || '') || 0
    })
    return { sources: sortedSources, relations: allRelations }
  }, [profile.findings, profile.sources])

  if (!relations.length) {
    return <div className="cs-empty-note">No claim-to-source relationships are recorded for this profile yet.</div>
  }

  const rowHeight = 144
  const canvasHeight = Math.max(440, (Math.max(profile.findings.length, sources.length) * rowHeight) + 72)
  const nodes: Node[] = [
    ...profile.findings.map((finding, index) => ({
      id: `claim-${finding.id}`,
      type: 'default',
      position: { x: 30, y: 28 + index * rowHeight },
      sourcePosition: Position.Right,
      targetPosition: Position.Left,
      data: {
        label: <button
          type="button"
          className="evidence-node-trigger nodrag nopan"
          aria-label={'Inspect claim: ' + finding.claim}
          onPointerDown={(event) => event.stopPropagation()}
          onClick={(event) => {
            event.stopPropagation()
            handleEvidenceNodeClick('claim-' + finding.id, setSelected)
          }}
        >
          <span>CLAIM · {finding.verification_state}</span>
          <strong>{finding.claim}</strong>
          <small>Inspect claim and citations</small>
        </button>,
      },
      className: 'evidence-node-finding',
      style: { width: 320, minHeight: 92 },
    })),
    ...sources.map((source, index) => {
      const official = isOfficialRegistry(source)
      const state = availabilityLabel(source)
      return {
        id: source.graphId,
        type: 'default',
        position: { x: 500, y: 28 + index * rowHeight },
        sourcePosition: Position.Right,
        targetPosition: Position.Left,
        data: {
          label: <button
            type="button"
            className="evidence-node-trigger nodrag nopan"
            aria-label={'Inspect source ' + (source.title || source.canonical_url || 'record unavailable')}
            onPointerDown={(event) => event.stopPropagation()}
            onClick={(event) => {
              event.stopPropagation()
              handleEvidenceNodeClick(source.graphId, setSelected)
            }}
          >
            <span className={official ? 'evidence-source-kind official' : 'evidence-source-kind'}>{official ? 'OFFICIAL REGISTRY' : 'THIRD-PARTY SOURCE'}</span>
            <strong>{source.title || source.canonical_url || 'Source'}</strong>
            <small>{state} · inspect source</small>
          </button>,
        },
        className: (official ? 'evidence-node-source evidence-node-official' : 'evidence-node-source') + (source.missingRecord ? ' evidence-node-missing' : ''),
        style: { width: 300, minHeight: 92 },
      }
    }),
  ]

  const uniqueRelations = new Map<string, Relation>()
  for (const relation of relations) {
    const key = `${relation.finding.id}:${relation.source.graphId}`
    if (!uniqueRelations.has(key)) uniqueRelations.set(key, relation)
  }
  const edges: Edge[] = [...uniqueRelations.values()].map(({ finding, source }) => ({
    id: `evidence-${finding.id}-${source.graphId}`,
    source: `claim-${finding.id}`,
    target: source.graphId,
    type: 'smoothstep',
    animated: false,
    style: { stroke: isOfficialRegistry(source) ? '#62b99a' : '#8878ca', strokeWidth: 1.7 },
  }))

  const selectedClaim = selected?.kind === 'claim' ? profile.findings.find((finding) => finding.id === selected.id) : undefined
  const selectedSource = selected?.kind === 'source' ? sources.find((source) => source.graphId === selected.id) : undefined
  const selectedRelations = relations.filter((relation) => selected?.kind === 'claim'
    ? relation.finding.id === selected.id
    : selected?.kind === 'source' && relation.source.graphId === selected.id)
  const onNodeClick: NodeMouseHandler = (_event, node) => {
    handleEvidenceNodeClick(node.id, setSelected)
  }

  return (
    <section className="evidence-graph-shell" aria-label="Evidence relationships">
      <div className="evidence-graph-legend">
        <span><i className="evidence-legend-dot claim" />Claims</span>
        <span><i className="evidence-legend-dot registry" />Official registry</span>
        <span><i className="evidence-legend-dot third-party" />Third-party sources</span>
        <span className="evidence-graph-direction">CLAIMS <ArrowUpRight size={12} /> SOURCES</span>
      </div>
      <div className="evidence-graph-scroll">
        <div className="evidence-graph-canvas" style={{ height: canvasHeight }}>
          <ReactFlow
            nodes={nodes}
            edges={edges}
            onNodeClick={onNodeClick}
            fitView
            fitViewOptions={{ padding: 0.12, minZoom: 0.45, maxZoom: 0.85 }}
            nodesDraggable={false}
            nodesConnectable={false}
            elementsSelectable
            colorMode="dark"
            proOptions={{ hideAttribution: true }}
          >
            <Background color="#4d4962" gap={26} size={1} />
            <Controls showInteractive={false} />
          </ReactFlow>
        </div>
      </div>
      <div className="evidence-graph-note"><CircleHelp size={13} /> Historical source links are not routinely rechecked. A broken link does not invalidate saved evidence or prove its claim false.</div>

      <EvidenceInspector
        claim={selectedClaim}
        source={selectedSource}
        relations={selectedRelations}
        onClose={() => setSelected(null)}
      />
    </section>
  )
}
