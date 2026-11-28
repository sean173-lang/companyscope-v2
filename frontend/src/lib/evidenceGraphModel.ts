import type { CompanyProfile } from './company'

export type EvidenceSelection = { kind: 'claim' | 'source'; id: string }
export type InspectorClaim = CompanyProfile['findings'][number]
export type InspectorSource = CompanyProfile['sources'][number] & {
  missingRecord?: boolean
  graphId?: string
  aliases?: string[]
}

export function handleEvidenceNodeClick(
  nodeId: string,
  onSelect: (selection: EvidenceSelection) => void,
): boolean {
  if (nodeId.startsWith('claim-')) {
    onSelect({ kind: 'claim', id: nodeId.slice('claim-'.length) })
    return true
  }
  if (nodeId.startsWith('source-')) {
    onSelect({ kind: 'source', id: nodeId })
    return true
  }
  return false
}

export function claimInspectorModel(finding: InspectorClaim) {
  return {
    title: finding.claim,
    verificationStatus: finding.verification_state,
    reasoning: finding.reasoning,
    evidenceQuality: finding.evidence_quality || null,
  }
}

export function sourceInspectorModel(source: InspectorSource) {
  return {
    title: source.title || source.canonical_url || 'Source record unavailable',
    publisher: source.publisher || 'Publisher not recorded',
    sourceType: source.source_type,
    originalUrl: source.canonical_url,
    retrievedAt: source.retrieved_at || null,
    availabilityStatus: source.missingRecord
      ? 'unavailable'
      : source.availability_status,
    contentSha256: source.content_sha256,
    sourceId: source.id,
  }
}
