import { ArrowUpRight, BadgeCheck, CircleHelp, ExternalLink, FileSearch, ShieldAlert } from 'lucide-react'
import {
  claimInspectorModel,
  sourceInspectorModel,
  type InspectorClaim,
  type InspectorSource,
} from '../lib/evidenceGraphModel'

export type InspectorRelation = {
  finding: InspectorClaim
  source: InspectorSource
  locator: string | null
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

function sourceAvailability(source: InspectorSource): string {
  if (source.missingRecord || source.availability_status === 'unavailable') return 'Source record unavailable'
  if (!safeExternalUrl(source.canonical_url)) return 'No usable source URL stored'
  if (source.availability_status === 'accessible_at_retrieval') return 'Official registry API responded at retrieval'
  return 'Publisher page unchecked'
}

function isOfficialRegistry(source: InspectorSource): boolean {
  if (source.source_type === 'official_registry') return true
  try {
    return /(^|\.)companieshouse\.gov\.uk$/i.test(new URL(source.canonical_url).hostname)
  } catch {
    return false
  }
}

function retrievalLabel(value: string | null): string {
  if (!value) return 'Retrieval timestamp unavailable'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return 'Retrieval timestamp unavailable'
  return 'Retrieved ' + new Intl.DateTimeFormat('en-GB', { dateStyle: 'medium', timeStyle: 'short' }).format(date)
}

export function EvidenceInspector({
  claim,
  source,
  relations,
  onClose,
}: {
  claim?: InspectorClaim
  source?: InspectorSource
  relations: InspectorRelation[]
  onClose: () => void
}) {
  const claimDetails = claim ? claimInspectorModel(claim) : undefined
  const sourceDetails = source ? sourceInspectorModel(source) : undefined
  if (!claimDetails && !sourceDetails) {
    return (
      <aside className="evidence-detail" aria-label="Evidence inspector" aria-live="polite">
        <div className="evidence-inspector-empty">
          <span className="cs-kicker">EVIDENCE INSPECTOR</span>
          <strong>Select a claim or source node to inspect its evidence record.</strong>
        </div>
      </aside>
    )
  }

  const unavailable = Boolean(
    source && (source.missingRecord || source.availability_status === 'unavailable' || !safeExternalUrl(source.canonical_url)),
  )
  return (
    <aside className="evidence-detail" aria-label="Evidence inspector" aria-live="polite">
      <div className="evidence-detail-heading">
        <div>
          <span className="cs-kicker">{claimDetails ? 'CLAIM DETAIL' : isOfficialRegistry(source!) ? 'OFFICIAL REGISTRY SOURCE' : 'THIRD-PARTY SOURCE'}</span>
          <h4>{claimDetails?.title || sourceDetails?.title}</h4>
        </div>
        <button type="button" className="cs-quiet-button" onClick={onClose} aria-label="Close evidence details">Close</button>
      </div>
      {claimDetails && <p className="evidence-detail-copy">
        Verification status: <strong>{claimDetails.verificationStatus}</strong>
        {claimDetails.reasoning ? ' · ' + claimDetails.reasoning : ''}
      </p>}
      {claimDetails && <div className="evidence-quality" aria-label="Observable evidence quality checks">
        <strong>Evidence quality checks</strong>
        {claimDetails.evidenceQuality
          ? Object.entries(claimDetails.evidenceQuality).filter(([key]) => key !== 'independent_source_count').map(([key, value]) => <span key={key}><small>{key.replaceAll('_', ' ')}</small><b>{String(value).replaceAll('_', ' ')}</b></span>)
          : <span><small>Historical review</small><b>Quality indicators not captured for this finding</b></span>}
        <p>Quote matching records provenance only. It does not establish semantic support or factual accuracy.</p>
      </div>}
      {source && sourceDetails && <>
        <div className="evidence-source-meta">
          <span>{sourceDetails.publisher}</span>
          <span>Source type · {sourceDetails.sourceType}</span>
          <span><FileSearch size={12} /> {retrievalLabel(sourceDetails.retrievedAt)}</span>
          <span className={'evidence-availability ' + (unavailable ? 'unavailable' : sourceDetails.availabilityStatus)}>
            {unavailable ? <ShieldAlert size={12} /> : sourceDetails.availabilityStatus === 'unchecked' ? <CircleHelp size={12} /> : <BadgeCheck size={12} />}
            {sourceAvailability(source)}
          </span>
          {(source.aliases?.length || 0) > 1 && <span>{source.aliases?.length} duplicate records grouped by URL</span>}
        </div>
        <div className="evidence-source-url"><span>Recorded URL</span><code>{sourceDetails.originalUrl || 'No URL retained for this historical source record.'}</code></div>
        {safeExternalUrl(sourceDetails.originalUrl)
          ? <a className="evidence-open-link" href={safeExternalUrl(sourceDetails.originalUrl)!} target="_blank" rel="noreferrer"><ExternalLink size={14} /> Open source <ArrowUpRight size={13} /></a>
          : <p className="cs-unverified-note">This record does not contain a safe external HTTP(S) link.</p>}
        <details className="evidence-technical">
          <summary>Technical metadata</summary>
          <div><span>Source record ID</span><code>{sourceDetails.sourceId}</code></div>
          <div><span>Content fingerprint</span><code>{sourceDetails.contentSha256 || 'Not retained in this snapshot'}</code></div>
          <div><span>Availability basis</span><small>{sourceDetails.availabilityStatus === 'accessible_at_retrieval' ? 'The official registry API returned this record at retrieval time. The human-facing URL above has not been checked.' : source.missingRecord ? 'The historical finding references a source ID absent from the current profile response.' : 'The search provider supplied an excerpt, but the publisher page was not fetched or checked.'}</small></div>
        </details>
      </>}
      <div className="evidence-linked-claims">
        <strong>{claimDetails ? 'Linked sources' : 'Associated claims'}</strong>
        {relations.map((relation, index) => <div key={relation.finding.id + '-' + (relation.source.graphId || relation.source.id) + '-' + index} className="evidence-linked-row">
          <span>{claimDetails ? relation.source.title || relation.source.canonical_url : relation.finding.claim}</span>
          {!claimDetails && <small>{relation.finding.verification_state}{relation.finding.reasoning ? ' · ' + relation.finding.reasoning : ''}</small>}
          {relation.locator && <details>
            <summary>Technical audit detail</summary>
            <code>{relation.locator}</code>
            <small>A quote hash supports provenance only; it does not prove that the source entails the claim.</small>
          </details>}
        </div>)}
      </div>
    </aside>
  )
}
