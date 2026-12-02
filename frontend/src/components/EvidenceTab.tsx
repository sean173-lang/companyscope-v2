import { useMemo, useState } from 'react'
import { ExternalLink, Search, ShieldAlert } from 'lucide-react'
import type { CompanyProfile } from '../lib/company'
import { EvidenceInspector, type InspectorRelation } from './EvidenceInspector'

type Source = CompanyProfile['sources'][number] & { missingRecord?: boolean }
type Selection = { kind: 'claim'; id: string } | { kind: 'source'; id: string } | null

function safeExternalUrl(value: string) {
  try {
    const url = new URL(value)
    return (url.protocol === 'https:' || url.protocol === 'http:') && !url.username && !url.password
      ? url.toString()
      : null
  } catch {
    return null
  }
}

function sourceState(source: Source) {
  if (source.missingRecord || source.availability_status === 'unavailable') return 'Unavailable'
  if (source.availability_status === 'accessible_at_retrieval') return 'Registry API responded at retrieval'
  return 'Publisher page unchecked'
}

function isOfficialRegistry(source: Source) {
  if (source.source_type === 'official_registry') return true
  try {
    return /(^|\.)companieshouse\.gov\.uk$/i.test(new URL(source.canonical_url).hostname)
  } catch {
    return false
  }
}

export function EvidenceTab({ profile }: { profile: CompanyProfile }) {
  const [query, setQuery] = useState('')
  const [selection, setSelection] = useState<Selection>(null)

  const { sources, relations } = useMemo(() => {
    const byId = new Map<string, Source>(profile.sources.map((source) => [source.id, source]))
    const linked: InspectorRelation[] = []

    for (const finding of profile.findings) {
      for (const evidence of finding.evidence) {
        let source = byId.get(evidence.source_id)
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
            missingRecord: true,
          }
          byId.set(source.id, source)
        }
        linked.push({ finding, source, locator: evidence.locator })
      }
    }

    return { sources: [...byId.values()], relations: linked }
  }, [profile.findings, profile.sources])

  const normalizedQuery = query.trim().toLocaleLowerCase()
  const matches = (value: string) => !normalizedQuery || value.toLocaleLowerCase().includes(normalizedQuery)
  const visibleFindings = profile.findings.filter((finding) =>
    matches(`${finding.claim} ${finding.category} ${finding.verification_state} ${finding.reasoning || ''}`),
  )
  const visibleSources = sources.filter((source) =>
    matches(`${source.title} ${source.publisher} ${source.source_type} ${source.canonical_url}`),
  )

  const selectedClaim = selection?.kind === 'claim'
    ? profile.findings.find((finding) => finding.id === selection.id)
    : undefined
  const selectedSource = selection?.kind === 'source'
    ? sources.find((source) => source.id === selection.id)
    : undefined
  const selectedRelations = relations.filter((relation) => selection?.kind === 'claim'
    ? relation.finding.id === selection.id
    : selection?.kind === 'source' && relation.source.id === selection.id)

  return <div className="cs-evidence-tab">
    <p className="cs-evidence-caveat"><ShieldAlert size={13} /> Citation links preserve provenance. Quote matching does not establish semantic support or factual accuracy. Historical publisher pages are not routinely rechecked.</p>
    <label className="cs-evidence-search"><Search size={14} /><span className="cs-sr-only">Search claims and sources</span><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search claims and sources…" /></label>
    <div className="cs-evidence-columns">
      <section className="cs-evidence-list" aria-labelledby="evidence-claims-heading">
        <h4 id="evidence-claims-heading">Claims <span>{visibleFindings.length}</span></h4>
        {visibleFindings.length ? visibleFindings.map((finding) => {
          const claimRelations = relations.filter((relation) => relation.finding.id === finding.id)
          return <article className="cs-evidence-claim" key={finding.id}>
            <button type="button" className="cs-evidence-inspect-claim" onClick={() => setSelection({ kind: 'claim', id: finding.id })}>
              <span className={`cs-verification ${finding.verification_state}`}>{finding.verification_state.replaceAll('_', ' ')}</span>
              <strong>{finding.claim}</strong>
              {finding.reasoning && <small>{finding.reasoning}</small>}
            </button>
            {finding.evidence_quality && <div className="cs-evidence-quality-summary">
              {Object.entries(finding.evidence_quality).filter(([key]) => key !== 'independent_source_count').map(([key, value]) => <span key={key}>{key.replaceAll('_', ' ')} · {String(value).replaceAll('_', ' ')}</span>)}
            </div>}
            <div className="cs-evidence-citations" aria-label={`Sources for claim: ${finding.claim}`}>
              {claimRelations.length ? claimRelations.map((relation, index) => <button type="button" key={`${relation.source.id}-${index}`} onClick={() => setSelection({ kind: 'source', id: relation.source.id })}>
                <ExternalLink size={11} /> {relation.source.title || relation.source.canonical_url || 'Source record unavailable'}
              </button>) : <small>No source relationship was retained for this claim.</small>}
            </div>
          </article>
        }) : <p className="cs-empty-note">No claims match this search.</p>}
      </section>
      <section className="cs-evidence-list" aria-labelledby="evidence-sources-heading">
        <h4 id="evidence-sources-heading">Sources <span>{visibleSources.length}</span></h4>
        {visibleSources.length ? visibleSources.map((source) => {
          const linkedCount = relations.filter((relation) => relation.source.id === source.id).length
          const official = isOfficialRegistry(source)
          return <article className={`cs-evidence-source${official ? ' official' : ''}${source.missingRecord ? ' unavailable' : ''}`} key={source.id}>
            <button type="button" onClick={() => setSelection({ kind: 'source', id: source.id })}>
              <span>{source.missingRecord ? 'Historical record' : official ? 'Official registry' : 'Third-party source'}</span>
              <strong>{source.title || source.canonical_url || 'Source record unavailable'}</strong>
              <small>{source.publisher || 'Publisher not recorded'} · {sourceState(source)} · {linkedCount} linked claim{linkedCount === 1 ? '' : 's'}</small>
            </button>
            {safeExternalUrl(source.canonical_url) && <a className="cs-evidence-open" href={safeExternalUrl(source.canonical_url)!} target="_blank" rel="noreferrer" aria-label={`Open source ${source.title}`}><ExternalLink size={13} /></a>}
          </article>
        }) : <p className="cs-empty-note">No sources match this search.</p>}
      </section>
    </div>
    <EvidenceInspector
      claim={selectedClaim}
      source={selectedSource}
      relations={selectedRelations}
      onClose={() => setSelection(null)}
    />
  </div>
}
