import { Background, Controls, ReactFlow, type Edge, type Node } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import type { CompanyProfile } from '../lib/company'

export default function EvidenceGraph({ profile }: { profile: CompanyProfile }) {
  const evidenceItems = profile.findings.flatMap((finding) =>
    finding.evidence.map((evidence) => ({ finding, evidence })),
  )
  if (!evidenceItems.length) {
    return <div className="cs-empty-note">No claim-to-source relationships are recorded for this profile yet.</div>
  }
  const sourceIds = [...new Set(evidenceItems.map(({ evidence }) => evidence.source_id))]
  const nodes: Node[] = [
    ...profile.findings.map((finding, index) => ({
      id: `finding-${finding.id}`,
      position: { x: 40, y: 26 + index * 106 },
      data: { label: <div className="evidence-node"><span>{finding.verification_state}</span><strong>{finding.claim}</strong></div> },
      className: 'evidence-node-finding',
      style: { width: 300 },
    })),
    ...sourceIds.map((sourceId, index) => {
      const source = profile.sources.find((item) => item.id === sourceId)
      return {
        id: `source-${sourceId}`,
        position: { x: 430, y: 26 + index * 106 },
        data: { label: <div className="evidence-node"><span>PUBLIC SOURCE</span><strong>{source?.title || source?.canonical_url || 'Source'}</strong></div> },
        className: 'evidence-node-source',
        style: { width: 260 },
      }
    }),
  ]
  const edges: Edge[] = evidenceItems.map(({ finding, evidence }, index) => ({
    id: `evidence-${index}-${finding.id}-${evidence.source_id}`,
    source: `finding-${finding.id}`,
    target: `source-${evidence.source_id}`,
    label: evidence.locator?.replace('quote-sha256:', 'quote hash · ') ?? 'linked evidence',
    type: 'smoothstep',
    animated: false,
    style: { stroke: '#8070ca', strokeWidth: 1.3 },
    labelStyle: { fill: '#aaa0d6', fontSize: 9 },
  }))
  return (
    <div className="evidence-graph" aria-label="Interactive graph of findings linked to their source records">
      <ReactFlow nodes={nodes} edges={edges} fitView fitViewOptions={{ padding: 0.2 }} nodesDraggable nodesConnectable={false} elementsSelectable colorMode="dark">
        <Background color="#4d4962" gap={25} size={1} />
        <Controls showInteractive={false} />
      </ReactFlow>
    </div>
  )
}
