import type { CompanyProfile } from './company'

export type InspectorClaim = CompanyProfile['findings'][number]
export type InspectorSource = CompanyProfile['sources'][number] & { missingRecord?: boolean }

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
