import { Fragment, useRef, useState, type KeyboardEvent } from 'react'
import { Activity, ArrowUpRight, CircleAlert, Clock3, Download, ExternalLink, FileSearch, FileText, GitFork, History, LayoutDashboard, LoaderCircle, MessageSquareText, Search, ShieldAlert, Users } from 'lucide-react'
import { AnimatePresence, motion, useReducedMotion } from 'motion/react'
import type { CompanyProfile } from '../lib/company'
import { companyResearchPdfBlob, companyResearchPdfFileName } from '../lib/researchReportPdf'
import { AskCompanyScope } from './AskCompanyScope'
import { EvidenceTab } from './EvidenceTab'
import { RelationshipsTab } from './RelationshipsTab'
import { DossierSeal } from './DossierSeal'

type Snapshot = CompanyProfile['snapshots'][number]
type RecordMap = Record<string, unknown>
type ProfileTab = 'overview' | 'governance' | 'filings' | 'risk' | 'relationships' | 'evidence' | 'history' | 'ask'
type TimelineEntry = { id: string; date: string; label: string; detail: string; kind: 'snapshot' | 'report' | 'change'; content: unknown }

const tabs: { id: ProfileTab; label: string; icon: typeof LayoutDashboard }[] = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'governance', label: 'Governance', icon: Users },
  { id: 'filings', label: 'Filings', icon: FileText },
  { id: 'risk', label: 'Risk', icon: ShieldAlert },
  { id: 'relationships', label: 'Relationships', icon: GitFork },
  { id: 'evidence', label: 'Evidence', icon: FileSearch },
  { id: 'history', label: 'History', icon: History },
  { id: 'ask', label: 'Ask CompanyScope', icon: MessageSquareText },
]

function timeLabel(value: string | null) {
  if (!value) return 'Not researched yet'
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? 'Date unavailable' : new Intl.DateTimeFormat('en-GB', { dateStyle: 'medium', timeStyle: 'short' }).format(date)
}

function dateOnlyLabel(value: string | null | undefined) {
  if (!value) return 'Not recorded'
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? 'Date unavailable' : new Intl.DateTimeFormat('en-GB', { dateStyle: 'medium', timeZone: 'UTC' }).format(date)
}

function objectValue(value: unknown): RecordMap | undefined {
  return value && typeof value === 'object' && !Array.isArray(value) ? value as RecordMap : undefined
}

function records(value: unknown): RecordMap[] {
  const items = objectValue(value)?.items
  return Array.isArray(items) ? items.filter((item): item is RecordMap => Boolean(item) && typeof item === 'object') : []
}

function latestRegistryData(snapshot: Snapshot | undefined) {
  return objectValue(objectValue(snapshot?.data.registry_profile)?.data)
}

function reportSummary(body: string | undefined) {
  if (!body) return null
  return body
    .replace(/^Preliminary AI-generated summary\s*\n\n/i, '')
    .replace(/^Preliminary official registry summary\s*\n\n/i, '')
    .replace(/^Registry-only fallback — AI analysis unavailable\s*\n\n/i, '')
    .replace(/\n\nCore fields were mapped from the captured registry record\.[\s\S]*$/i, '')
    .replace(/\n\nOnly deterministic facts mapped from captured official registry fields are included\.[\s\S]*$/i, '')
    .replace(/\n\n(?:The summary has not been semantically verified\. )?Findings require qualified human verification before legal reliance\.?\s*$/i, '')
    .trim() || null
}

function intelligenceValue(snapshot: Snapshot | undefined) {
  const value = objectValue(snapshot?.data.intelligence)
  return value?.intelligence_schema_version === 1 ? value : null
}

function intelligenceItems(value: unknown): RecordMap[] {
  return Array.isArray(value) ? value.filter((item): item is RecordMap => Boolean(item) && typeof item === 'object') : []
}

function intelligenceEvidence(value: unknown) {
  return Array.isArray(value) ? value.filter((item): item is RecordMap => Boolean(item) && typeof item === 'object') : []
}

function intelligenceTexts(value: unknown): string[] {
  return Array.isArray(value) ? value.filter((item): item is string => typeof item === 'string') : []
}

function IntelligenceEvidence({ value }: { value: unknown }) {
  const evidence = intelligenceEvidence(value)
  if (!evidence.length) return <small className="cs-intelligence-no-evidence">No validated source reference was retained for this item.</small>
  return <div className="cs-intelligence-evidence">{evidence.map((source, index) => {
    const url = typeof source.canonical_url === 'string' && /^https?:\/\//i.test(source.canonical_url) ? source.canonical_url : null
    const title = String(source.title || source.source_id || 'Evidence source')
    return url
      ? <a href={url} key={`${String(source.source_id || index)}-${index}`} target="_blank" rel="noreferrer">Evidence · {title}</a>
      : <small key={`${String(source.source_id || index)}-${index}`}>Evidence source unavailable in this report</small>
  })}</div>
}

function IntelligenceItemView({ item }: { item: RecordMap }) {
  const reviewState = typeof item.verification_state === 'string' ? item.verification_state : 'analysis'
  return <article className="cs-intelligence-item">
    <div><strong>{String(item.title || 'Research observation')}</strong><span>AI interpretation · {reviewState} · {String(item.priority || 'review')} priority</span></div>
    <p>{String(item.detail || '')}</p>
    <IntelligenceEvidence value={item.evidence} />
    {Boolean(item.reasoning) && <details><summary>Supporting analysis</summary><small>{String(item.reasoning)}</small></details>}
  </article>
}

function IntelligenceCoverage({ intelligence }: { intelligence: RecordMap }) {
  const coverage = objectValue(intelligence.coverage)
  const omissions = objectValue(intelligence.context_omissions)
  const profileFields = objectValue(coverage?.registry_profile_fields)
  const coverageRows = Object.entries(coverage || {}).filter((entry): entry is [string, RecordMap] => Boolean(entry[1]) && typeof entry[1] === 'object')
  const omissionRows = Object.entries(omissions || {})
  if (!coverageRows.length && !omissionRows.length && !profileFields) return null
  return <section className="cs-intelligence-limitations"><h5>Coverage and context</h5>
    {coverageRows.map(([key, value]) => <small key={key}>{key.replaceAll('_', ' ')} · {String(value.status || 'unknown')} · {String(value.captured_count ?? 0)} captured{value.reported_total !== null && value.reported_total !== undefined ? ` of ${String(value.reported_total)} reported` : ''}{Number(value.omitted_for_analysis || 0) > 0 ? ` · ${String(value.omitted_for_analysis)} omitted from analysis context` : ''}</small>)}
    {Object.entries(profileFields || {}).map(([key, value]) => <small key={`field-${key}`}>{key.replaceAll('_', ' ')} · {String(value).replaceAll('_', ' ')}</small>)}
    {omissionRows.map(([key, value]) => <small key={`omission-${key}`}>{key.replaceAll('_', ' ')} · {typeof value === 'number' ? `${value} omitted to fit the context budget` : String(value)}</small>)}
  </section>
}

function governanceControlLabel(value: unknown) {
  if (typeof value !== 'string') return ''
  const labels: Record<string, string> = {
    'ownership-of-shares-25-to-50-percent': 'Owns 25% to 50% of shares',
    'ownership-of-shares-50-to-75-percent': 'Owns 50% to 75% of shares',
    'ownership-of-shares-75-to-100-percent': 'Owns 75% to 100% of shares',
    'voting-rights-25-to-50-percent': 'Holds 25% to 50% of voting rights',
    'voting-rights-50-to-75-percent': 'Holds 50% to 75% of voting rights',
    'voting-rights-75-to-100-percent': 'Holds 75% to 100% of voting rights',
    'right-to-appoint-and-remove-directors': 'Can appoint or remove directors',
    'significant-influence-or-control': 'Reported significant influence or control',
  }
  return labels[value] || value.replaceAll('-', ' ')
}

function governanceEntityLabel(value: unknown) {
  if (typeof value !== 'string') return 'Reported control'
  if (value === 'persons-with-significant-control-statement') return 'Companies House statement'
  return value.replace(/^corporate-entity-/, '').replace(/-person-with-significant-control$/, '').replaceAll('-', ' ')
}

function governanceDate(value: unknown) {
  return typeof value === 'string' && value ? value : 'Not reported'
}

function formatCount(value: number) {
  return new Intl.NumberFormat('en-GB').format(value)
}

function governanceCountLabel(collection: RecordMap | undefined, count: number) {
  if (!collection || collection.status === 'unavailable') return '—'
  return collection.status === 'incomplete' ? `≥${count}` : String(count)
}

const filingDescriptionLabels: Record<string, string> = {
  'capital-cancellation-shares': 'Cancellation of shares with a statement of capital',
  'capital-cancellation-shares-by-plc': 'PLC share cancellation with a statement of capital',
  'capital-return-purchase-own-shares': 'Purchase of the company’s own shares',
  'accounts-with-accounts-type-group': 'Group accounts filed',
  'accounts-with-accounts-type-full': 'Full accounts filed',
  'accounts-with-accounts-type-dormant': 'Dormant company accounts filed',
  'confirmation-statement-with-no-updates': 'Confirmation statement filed; no updates reported',
  'appoint-person-director-company-with-name-date': 'Director appointment filed',
  'termination-director-company-with-name-termination-date': 'Director termination filed',
  'change-person-director-company-with-change-date': 'Director details changed',
  'resolution': 'Company resolution filed',
}

function readableFilingDescription(value: unknown) {
  if (typeof value !== 'string' || !value.trim()) return 'Filing description not reported'
  return filingDescriptionLabels[value] || value.replaceAll('-', ' ').replace(/^./, (letter) => letter.toUpperCase())
}

function officialDocumentReference(value: unknown) {
  if (typeof value !== 'string') return null
  try {
    const parsed = new URL(value)
    if (parsed.protocol !== 'https:' || parsed.hostname !== 'document-api.company-information.service.gov.uk' || !parsed.pathname.startsWith('/document/') || parsed.username || parsed.password) return null
    parsed.search = ''
    parsed.hash = ''
    return parsed.pathname.split('/').filter(Boolean).at(-1) || null
  } catch {
    return null
  }
}

function publicDocumentUrl(value: unknown, expectedCompanyNumber?: string) {
  if (typeof value !== 'string') return null
  try {
    const parsed = new URL(value)
    const match = parsed.pathname.match(/^\/company\/([A-Z0-9]+)\/filing-history\/[A-Za-z0-9_-]+\/document$/i)
    if (parsed.protocol !== 'https:' || parsed.hostname !== 'find-and-update.company-information.service.gov.uk' || parsed.username || parsed.password || !match) return null
    if (expectedCompanyNumber && match[1].toUpperCase() !== expectedCompanyNumber.toUpperCase()) return null
    if ([...parsed.searchParams.keys()].some((key) => !['format', 'download'].includes(key))) return null
    return parsed.toString()
  } catch {
    return null
  }
}

function filingHistoryFallbackUrl(companyNumber: string) {
  return `https://find-and-update.company-information.service.gov.uk/company/${encodeURIComponent(companyNumber)}/filing-history`
}

function filingAnnotationText(filing: RecordMap) {
  const annotations = Array.isArray(filing.annotations) ? filing.annotations.filter((item): item is RecordMap => Boolean(item) && typeof item === 'object') : []
  const descriptions = annotations.flatMap((item) => [item.description, item.annotation]).filter((value): value is string => typeof value === 'string' && Boolean(value.trim()))
  if (descriptions.length) return descriptions
  if (String(filing.type || '').toUpperCase() === 'ANNOTATION' || String(filing.description || '').toLowerCase() === 'legacy') {
    return ['Legacy annotation. Additional annotation text was not included in this saved registry capture; review the official filing history for context.']
  }
  return []
}

function publicChargeRecordUrl(value: unknown, companyNumber: string) {
  if (typeof value !== 'string') return null
  let path = value
  if (value.startsWith('https://')) {
    try {
      const parsed = new URL(value)
      if (parsed.hostname !== 'api.company-information.service.gov.uk' || parsed.username || parsed.password) return null
      path = parsed.pathname
    } catch {
      return null
    }
  }
  const match = path.match(/^\/company\/([A-Z0-9]+)\/charges\/([A-Za-z0-9_-]+)$/i)
  if (!match || match[1].toUpperCase() !== companyNumber.toUpperCase()) return null
  return `https://find-and-update.company-information.service.gov.uk/company/${match[1]}/charges/${match[2]}`
}

function readableChargeType(value: unknown) {
  if (typeof value !== 'string' || !value) return 'Charge detail'
  const labels: Record<string, string> = {
    'charged-property-description': 'Assets covered',
    'charged-property-or-undertaking-description': 'Assets or undertaking covered',
    'brief-description': 'Security particulars',
    'short-particulars': 'Security particulars',
    'amount-secured': 'Amount secured',
    'obligations-secured': 'Obligations secured',
    'fixed-charge': 'Fixed charge',
    'floating-charge': 'Floating charge',
  }
  return labels[value] || value.replaceAll('-', ' ').replace(/^./, (letter) => letter.toUpperCase())
}

function chargeClassification(charge: RecordMap) {
  const classifications = records({ items: charge.classification })
  const preferred = classifications.find((entry) => entry.type === 'charge-description')
    || classifications.find((entry) => entry.type === 'nature-of-charge')
    || classifications[0]
  const raw = preferred?.description || charge.charge_code
  if (typeof raw !== 'string' || !raw.trim()) return 'Registered security interest'
  const normalized = raw.trim().toLowerCase().replaceAll('-', ' ')
  const labels: Record<string, string> = {
    'fixed charge': 'Fixed charge — security over specified assets',
    'floating charge': 'Floating charge — security over a changing asset pool',
    'fixed and floating charge': 'Fixed and floating charge — security over specified and changing assets',
    debenture: 'Debenture — instrument creating or recording security',
    mortgage: 'Mortgage — security over specified property',
    'legal mortgage': 'Legal mortgage — security over specified property',
    'negative pledge': 'Negative pledge — restriction on granting competing security',
  }
  return labels[normalized] || raw.replace(/^./, (letter) => letter.toUpperCase())
}

function chargeStatusMeaning(status: string) {
  if (status === 'outstanding') return 'The register marks this charge outstanding. This is not proof of an unpaid debt or financial distress; review the instrument and later filings to establish its current legal effect.'
  if (status === 'part-satisfied') return 'The register records partial satisfaction. Review the instrument and subsequent filings to understand what security may remain; this is not a debt balance.'
  if (status === 'satisfied' || status === 'fully-satisfied') return 'The register records this charge as satisfied. That describes the register entry; it does not establish that all underlying financial obligations have been discharged.'
  return 'The register status was not captured or is not recognized; no conclusion is drawn about the current security position.'
}

const filingRationales: Record<string, string> = {
  capital: 'Share cancellations, purchases or other capital filings can change the recorded share structure. Review the relevant statements and resolutions to understand the specific effect; filing volume alone is not adverse evidence.',
  officers: 'Appointments and terminations can help assess governance continuity. Check the underlying entries and dates before drawing conclusions about leadership change.',
  accounts: 'Accounts filings mark a financial disclosure point. The filing metadata does not reveal performance; review the filed accounts before assessing the business.',
  'confirmation-statement': 'Confirmation statements relate to the company’s register information. Review the filing where current ownership or company particulars matter to a decision.',
}

export function GovernanceTab({ profile, snapshot }: { profile: CompanyProfile; snapshot: Snapshot | undefined }) {
  const sourceUrl = `https://find-and-update.company-information.service.gov.uk/company/${encodeURIComponent(profile.register_id)}`
  const [query, setQuery] = useState('')
  const [officerFilter, setOfficerFilter] = useState<'current' | 'former'>('current')
  const data = latestRegistryData(snapshot)
  const governance = objectValue(data?.governance)
  const officerCollection = objectValue(governance?.officers)
  const pscCollection = objectValue(governance?.significant_control)
  const officers = records(officerCollection)
  const controlRecords = records(pscCollection)
  const currentOfficers = officers.filter((item) => item.status === 'current')
  const formerOfficers = officers.filter((item) => item.status === 'former')
  const currentControls = controlRecords.filter((item) => item.status === 'current' && item.statement !== true)
  const formerControls = controlRecords.filter((item) => item.status === 'former' && item.statement !== true)
  const statements = controlRecords.filter((item) => item.statement === true)
  const shownOfficers = (officerFilter === 'current' ? currentOfficers : formerOfficers).filter((item) =>
    [item.name, item.role, item.appointed_on, item.resigned_on].some((value) => String(value || '').toLowerCase().includes(query.trim().toLowerCase())),
  )
  const status = (collection: RecordMap | undefined) => typeof collection?.status === 'string' ? collection.status : 'unavailable'

  return (
    <section className="cs-profile-tab-content cs-governance-view" aria-labelledby="governance-heading">
      <div className="cs-profile-section-heading"><div><span className="cs-kicker">OFFICIAL REGISTRY COVERAGE</span><h3 id="governance-heading">Governance intelligence</h3></div><span className="cs-profile-version">Snapshot v{snapshot?.version ?? '—'}</span></div>
      <p className="cs-governance-note">Companies House reports these appointments and significant-control statements. This is not a complete ownership register or a confirmation of ultimate beneficial ownership.</p>
      <div className="cs-governance-metrics" aria-label="Governance record counts">
        <div><span>Current officers</span><strong>{governanceCountLabel(officerCollection, currentOfficers.length)}</strong></div>
        <div><span>Former officers</span><strong>{governanceCountLabel(officerCollection, formerOfficers.length)}</strong></div>
        <div><span>Reported controls</span><strong>{governanceCountLabel(pscCollection, currentControls.length + formerControls.length)}</strong></div>
        <div><span>PSC statements</span><strong>{governanceCountLabel(pscCollection, statements.length)}</strong></div>
      </div>
      <div className="cs-governance-coverage">
        <span className={`cs-governance-status ${status(officerCollection)}`}>Officers · {status(officerCollection).replaceAll('_', ' ')}</span>
        <span className={`cs-governance-status ${status(pscCollection)}`}>Significant control · {status(pscCollection).replaceAll('_', ' ')}</span>
        <span className="cs-governance-freshness">Retrieved {timeLabel((objectValue(officerCollection?.retrieval)?.retrieved_at as string | undefined) || (objectValue(pscCollection?.retrieval)?.retrieved_at as string | undefined) || null)}</span>
      </div>

      <section className="cs-profile-subsection" aria-labelledby="officers-heading">
        <div className="cs-profile-section-heading compact"><div><h4 id="officers-heading">Directors and officers</h4><p>Search the registry entries and expand a row for appointment details.</p></div><a className="cs-governance-source" href={`${sourceUrl}/officers`} target="_blank" rel="noreferrer"><ExternalLink size={12} /> Companies House</a></div>
        <div className="cs-governance-toolbar">
          <div className="cs-governance-filter" role="group" aria-label="Filter officers"><button type="button" aria-pressed={officerFilter === 'current'} onClick={() => setOfficerFilter('current')}>Current <span>{currentOfficers.length}</span></button><button type="button" aria-pressed={officerFilter === 'former'} onClick={() => setOfficerFilter('former')}>Former <span>{formerOfficers.length}</span></button></div>
          <label className="cs-governance-search"><Search size={14} /><input aria-label="Search officers" placeholder="Search officers" value={query} onChange={(event) => setQuery(event.target.value)} /></label>
        </div>
        {status(officerCollection) === 'unavailable' ? <div className="cs-empty-note">Officer data was not available in this snapshot.</div> : shownOfficers.length ? (
          <div className="cs-officer-table-wrap"><table className="cs-officer-table"><thead><tr><th scope="col">Name and details</th><th scope="col">Role</th><th scope="col">Appointed</th><th scope="col">{officerFilter === 'former' ? 'Resigned' : 'Status'}</th></tr></thead><tbody>{shownOfficers.map((officer, index) => <tr key={`${String(officer.official_identifier || officer.name)}-${index}`}>
            <td><details className="cs-officer-details"><summary>{String(officer.name || 'Name not reported')}</summary><div><span>Official identifier</span><strong>{String(officer.official_identifier || 'Not provided')}</strong>{typeof objectValue(officer.links)?.self === 'string' && <small>Companies House record reference retained.</small>}</div></details></td>
            <td>{String(officer.role || 'Not reported')}</td><td>{governanceDate(officer.appointed_on)}</td><td>{officerFilter === 'former' ? governanceDate(officer.resigned_on) : <span className="cs-status-current">Current</span>}</td>
          </tr>)}</tbody></table></div>
        ) : <div className="cs-empty-note">{officerFilter === 'current' && status(officerCollection) === 'confirmed_empty' ? 'No current officer entries were returned.' : `No ${officerFilter} officers match this search.`}</div>}
        <small className="cs-governance-freshness">{String(objectValue(officerCollection?.retrieval)?.item_count ?? 0)} records · Captured {timeLabel((objectValue(officerCollection?.retrieval)?.retrieved_at as string | undefined) || null)}</small>
      </section>

      <section className="cs-profile-subsection" aria-labelledby="psc-heading">
        <div className="cs-profile-section-heading compact"><div><h4 id="psc-heading">Reported significant control</h4><p>Reported control records and statutory statements are shown separately.</p></div><a className="cs-governance-source" href={`${sourceUrl}/persons-with-significant-control`} target="_blank" rel="noreferrer"><ExternalLink size={12} /> Companies House</a></div>
        {status(pscCollection) === 'unavailable' ? <div className="cs-empty-note">Significant-control data was not available in this snapshot.</div> : <>
          {currentControls.length + formerControls.length > 0 ? <div className="cs-psc-list">{[...currentControls, ...formerControls].map((record, index) => {
            const controls = Array.isArray(record.natures_of_control) ? record.natures_of_control.map(governanceControlLabel).filter(Boolean) : []
            return <details className="cs-psc-record" key={`${String(record.official_identifier || record.name)}-${index}`}><summary><span><strong>{String(record.name || 'Name not reported')}</strong><small>{governanceEntityLabel(record.entity_type)} · {String(record.status || 'status unavailable')}</small></span><span className="cs-psc-record-date">{record.ceased_on ? `Ceased ${governanceDate(record.ceased_on)}` : `Notified ${governanceDate(record.notified_on)}`}</span></summary><div className="cs-psc-record-detail"><span>Nature of control</span>{controls.length ? controls.map((control) => <strong key={control}>{control}</strong>) : <strong>No nature of control recorded</strong>}<small>Notified {governanceDate(record.notified_on)}{record.ceased_on ? ` · Ceased ${governanceDate(record.ceased_on)}` : ''}</small>{typeof objectValue(record.links)?.self === 'string' && <small>Official registry record identifier: {String(record.official_identifier || 'Not provided')}</small>}</div></details>
          })}</div> : <div className="cs-empty-note">{status(pscCollection) === 'confirmed_empty' ? 'No reported control records were returned. An empty PSC response does not establish that no beneficial owner exists.' : 'No reported control records are present in this snapshot.'}</div>}
          {statements.length > 0 && <div className="cs-psc-statements"><h5>Companies House statements <span>{statements.length}</span></h5>{statements.map((statement, index) => <details className="cs-psc-record statement" key={`${String(statement.official_identifier || statement.name)}-${index}`}><summary><span><strong>{String(statement.name || 'PSC statement')}</strong><small>Statutory statement · {String(statement.status || 'status unavailable')}</small></span><span className="cs-psc-record-date">Notified {governanceDate(statement.notified_on)}</span></summary><div className="cs-psc-record-detail"><span>Statement type</span><strong>{String(statement.statement_type || 'Not specified')}</strong>{Boolean(statement.ceased_on) && <small>Ceased {governanceDate(statement.ceased_on)}</small>}</div></details>)}</div>}
        </>}
        <small className="cs-governance-freshness">{String(objectValue(pscCollection?.retrieval)?.item_count ?? 0)} records · Captured {timeLabel((objectValue(pscCollection?.retrieval)?.retrieved_at as string | undefined) || null)}</small>
      </section>
    </section>
  )
}

function OverviewTab({ profile, snapshot, onNavigate }: { profile: CompanyProfile; snapshot: Snapshot | undefined; onNavigate: (tab: ProfileTab) => void }) {
  const registryData = latestRegistryData(snapshot)
  const governance = objectValue(registryData?.governance)
  const officerCollection = objectValue(governance?.officers)
  const controlCollection = objectValue(governance?.significant_control)
  const officers = records(officerCollection)
  const controls = records(controlCollection)
  const currentOfficers = officers.filter((item) => item.status === 'current').length
  const currentControls = controls.filter((item) => item.status === 'current' && item.statement !== true).length
  const latestReport = profile.reports[0]
  const summary = reportSummary(latestReport?.body)
  const intelligence = intelligenceValue(snapshot)
  const sourcesById = new Map(profile.sources.map((source) => [source.id, source]))
  const intelligenceSections = [
    { key: 'due_diligence_observations', label: 'Due diligence priorities' },
    { key: 'corporate_developments', label: 'Corporate developments' },
    { key: 'unresolved_questions', label: 'Open questions' },
    { key: 'recommended_review_steps', label: 'Recommended review steps' },
  ].map((section) => ({ ...section, items: intelligenceItems(intelligence?.[section.key]) }))
  const address = profile.registered_address ? Object.values(profile.registered_address).filter((value): value is string => typeof value === 'string' && value.length > 0).join(', ') : ''
  const unavailableSources = profile.sources.filter((source) => source.availability_status === 'unavailable').length
  const uncheckedSources = profile.sources.filter((source) => source.availability_status === 'unchecked').length
  const statusKnown = Boolean(officerCollection?.status && controlCollection?.status)

  return <section className="cs-profile-tab-content cs-overview-tab dossier-brief" aria-labelledby="overview-heading">
    <div className="dossier-overview-grid">
      <div className="dossier-brief-main">
        <div className="dossier-section-title"><div><span className="cs-kicker">INTELLIGENCE BRIEF</span><h3 id="overview-heading">Corporate overview</h3></div><span className="cs-freshness-chip"><Clock3 size={13} /> {timeLabel(profile.last_researched_at)}</span></div>
        <section className="dossier-summary"><span className="dossier-eyebrow"><i /> SAVED ANALYSIS</span><div className="dossier-summary-meta"><strong>{latestReport?.title || 'Research summary'}</strong><span>{latestReport ? timeLabel(latestReport.generated_at) : 'No report'}</span></div>{summary ? <p>{summary}</p> : <div className="cs-empty-note">No saved research summary is available for this company.</div>}{Boolean(intelligence?.executive_summary) && <IntelligenceEvidence value={objectValue(intelligence?.executive_summary)?.evidence} />}<div className="cs-summary-disclaimer"><span>{intelligence?.analysis_mode === 'registry_only_fallback' ? 'Registry-only fallback · AI analysis unavailable · Human review required.' : objectValue(intelligence?.executive_summary)?.origin === 'official_registry' ? 'Official registry observations · Human review required.' : objectValue(intelligence?.executive_summary)?.origin === 'unavailable' ? 'Summary unavailable · no citable evidence.' : 'AI-generated summary · Human review required.'}</span><small>Semantic support is not assessed; quote matching alone does not establish that evidence entails a claim.</small></div><button className="cs-inline-link dossier-history-link" type="button" onClick={() => onNavigate('history')}>View reports and history <ArrowUpRight size={13} /></button></section>
        {intelligence && intelligenceSections.some((section) => section.items.length > 0) && <div className="cs-intelligence-highlights">{intelligenceSections.filter((section) => section.items.length).map((section) => <section key={section.key}><h5>{section.label}</h5>{section.items.slice(0, 2).map((item, index) => <IntelligenceItemView item={item} key={`${section.key}-${index}`} />)}</section>)}</div>}
        <section className="dossier-findings"><div className="dossier-section-title"><div><span className="cs-kicker">REVIEW PRIORITIES</span><h3>Key observations</h3></div><button className="cs-inline-link" type="button" onClick={() => onNavigate('evidence')}>All evidence <ArrowUpRight size={13} /></button></div>{profile.findings.length ? <div className="cs-overview-finding-list">{profile.findings.slice(0, 3).map((finding, index) => <article key={finding.id}><span className="dossier-finding-index">{String(index + 1).padStart(2, '0')}</span><div className="dossier-finding-copy"><span className={`cs-verification ${finding.verification_state}`}>{finding.verification_state}</span><strong>{finding.claim}</strong>{finding.evidence.some((reference) => sourcesById.get(reference.source_id)?.source_type === 'official_registry') && <span className="cs-registry-fact-label">Official registry observation</span>}<small>{finding.evidence.length} linked source{finding.evidence.length === 1 ? '' : 's'}</small>{finding.evidence.length > 0 && <IntelligenceEvidence value={finding.evidence.map((reference) => { const source = sourcesById.get(reference.source_id); return { source_id: reference.source_id, title: source?.title || undefined, canonical_url: source?.canonical_url || undefined } })} />}{finding.reasoning && <details className="cs-finding-analysis"><summary>Supporting analysis</summary><p>{finding.reasoning}</p></details>}</div><ArrowUpRight size={15} className="dossier-finding-arrow" /></article>)}</div> : <div className="cs-empty-note">No findings are recorded in this profile.</div>}</section>
        {intelligence && <details className="cs-intelligence-full dossier-supporting"><summary>Supporting intelligence and limitations</summary>{(['governance_insights', 'evidence_conflicts'] as const).map((key) => { const items = intelligenceItems(intelligence[key]); return items.length ? <section key={key}><h5>{key.replaceAll('_', ' ')}</h5>{items.map((item, index) => <IntelligenceItemView item={item} key={`${key}-${index}`} />)}</section> : null })}{[...intelligenceItems(intelligence.due_diligence_observations).slice(2), ...intelligenceItems(intelligence.corporate_developments).slice(2), ...intelligenceItems(intelligence.unresolved_questions).slice(2)].length > 0 && <section><h5>Additional observations</h5>{[...intelligenceItems(intelligence.due_diligence_observations).slice(2), ...intelligenceItems(intelligence.corporate_developments).slice(2), ...intelligenceItems(intelligence.unresolved_questions).slice(2)].map((item, index) => <IntelligenceItemView item={item} key={`additional-${index}`} />)}</section>}<IntelligenceCoverage intelligence={intelligence} />{intelligenceTexts(intelligence.coverage_limitations).length > 0 && <section className="cs-intelligence-limitations"><h5>Coverage limitations</h5>{intelligenceTexts(intelligence.coverage_limitations).map((item, index) => <small key={index}>{item}</small>)}</section>}{intelligenceTexts(intelligence.analysis_limitations).length > 0 && <section className="cs-intelligence-limitations"><h5>Analysis limitations</h5>{intelligenceTexts(intelligence.analysis_limitations).map((item, index) => <small key={index}>{item}</small>)}</section>}</details>}
      </div>
      <aside className="dossier-brief-aside"><div className="dossier-section-title"><div><span className="cs-kicker">ENTITY RECORD</span><h3>Identity &amp; coverage</h3></div></div><div className="dossier-identity-card"><dl><div><dt>Legal name</dt><dd>{profile.name}</dd></div><div><dt>Register number</dt><dd>{profile.register_id}</dd></div><div><dt>Jurisdiction</dt><dd>{profile.jurisdiction === 'GB' ? 'United Kingdom' : profile.jurisdiction}</dd></div><div><dt>Legal form</dt><dd>{profile.legal_form || 'Not recorded'}</dd></div><div><dt>Incorporated</dt><dd>{dateOnlyLabel(profile.incorporation_date)}</dd></div><div><dt>Registered office</dt><dd>{address || 'Not recorded'}</dd></div><div><dt>Snapshot</dt><dd>{snapshot ? `Version ${snapshot.version} · ${timeLabel(snapshot.captured_at)}` : 'Unavailable'}</dd></div></dl></div>
        <section className="dossier-coverage"><h4>Evidence &amp; coverage</h4><div className="dossier-coverage-row"><span>Official and external sources</span><b>{profile.sources.length || '—'}</b></div><div className="dossier-coverage-row"><span>Source-linked findings</span><b>{profile.findings.filter((finding) => finding.evidence.length > 0).length} / {profile.findings.length}</b></div><div className="dossier-coverage-row"><span>Current officers recorded</span><b>{governanceCountLabel(officerCollection, currentOfficers)}</b></div><div className="dossier-coverage-row"><span>Reported controllers</span><b>{governanceCountLabel(controlCollection, currentControls)}</b></div><p>Coverage describes records captured in this snapshot. It does not guarantee completeness or semantic verification.</p><button className="cs-inline-link" type="button" onClick={() => onNavigate('governance')}>Inspect governance <ArrowUpRight size={13} /></button></section>
      </aside>
    </div>
    <div className="cs-overview-limits"><ShieldAlert size={15} /><span><strong>Evidence limitations</strong>{' '}{unavailableSources} unavailable and {uncheckedSources} unchecked sources. Source availability and quote presence do not independently support a claim.</span><button className="cs-inline-link" type="button" onClick={() => onNavigate('evidence')}>Inspect evidence <ArrowUpRight size={13} /></button></div>
    {!statusKnown && <p className="cs-overview-coverage-note">Governance coverage is not available in this snapshot. View the Governance tab for capture details.</p>}
    <nav className="cs-profile-quick-nav" aria-label="Company intelligence shortcuts"><button type="button" onClick={() => onNavigate('governance')}><Users size={14} /> Governance details <ArrowUpRight size={12} /></button><button type="button" onClick={() => onNavigate('history')}><History size={14} /> Reports and history <ArrowUpRight size={12} /></button></nav>
  </section>
}

function HistoryTab({ profile }: { profile: CompanyProfile }) {
  const entries: TimelineEntry[] = [
    ...profile.snapshots.map((snapshot) => ({ id: `snapshot-${snapshot.id}`, date: snapshot.captured_at, label: `Snapshot v${snapshot.version}`, detail: `${Object.keys(snapshot.data).length} top-level data fields captured`, kind: 'snapshot' as const, content: snapshot.data })),
    ...profile.reports.map((report) => ({ id: `report-${report.id}`, date: report.generated_at, label: report.title, detail: `Report v${report.version}`, kind: 'report' as const, content: report.body })),
    ...profile.changes.map((change) => ({ id: `change-${change.id}`, date: change.detected_at, label: change.summary, detail: `Corporate change · ${change.change_type}`, kind: 'change' as const, content: change.details })),
  ].sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime())

  return <section className="cs-profile-tab-content" aria-labelledby="history-heading"><div className="cs-profile-section-heading"><div><span className="cs-kicker">CHRONOLOGY</span><h3 id="history-heading">Research and company history</h3></div><span className="cs-profile-version">{entries.length} recorded events</span></div>
    {entries.length ? <ol className="cs-profile-timeline">{entries.map((entry) => <li className={`cs-timeline-entry ${entry.kind}`} key={entry.id}><span className="cs-timeline-marker">{entry.kind === 'report' ? <FileText size={13} /> : entry.kind === 'change' ? <Activity size={13} /> : <Clock3 size={13} />}</span><div className="cs-timeline-body"><small>{timeLabel(entry.date)} · {entry.detail}</small><details><summary>{entry.label}</summary>{entry.kind === 'report' ? <pre>{String(entry.content)}</pre> : <pre>{JSON.stringify(entry.content, null, 2)}</pre>}</details></div></li>)}</ol> : <div className="cs-empty-note">No reports, snapshots or changes are recorded for this company.</div>}
  </section>
}

function ExportResearchPdfButton({ profile }: { profile: CompanyProfile }) {
  const [state, setState] = useState<'idle' | 'exporting' | 'downloaded' | 'error'>('idle')
  const [error, setError] = useState('')

  function exportPdf() {
    if (state === 'exporting') return
    setState('exporting')
    setError('')
    window.setTimeout(() => {
      void (async () => {
        try {
          const blob = await companyResearchPdfBlob(profile)
          if (blob.size < 100 || blob.type !== 'application/pdf') throw new Error('Generated PDF was empty or invalid.')
          const url = URL.createObjectURL(blob)
          const link = document.createElement('a')
          link.href = url
          link.download = companyResearchPdfFileName(profile)
          link.style.display = 'none'
          document.body.appendChild(link)
          link.click()
          link.remove()
          window.setTimeout(() => URL.revokeObjectURL(url), 30_000)
          setState('downloaded')
          window.setTimeout(() => setState((current) => current === 'downloaded' ? 'idle' : current), 3_000)
        } catch {
          setError('The PDF could not be generated. Try again.')
          setState('error')
        }
      })()
    }, 0)
  }

  return <div className="cs-profile-export-wrap">
    <button className="cs-profile-export-button" type="button" onClick={exportPdf} disabled={state === 'exporting'} aria-busy={state === 'exporting'}>
      {state === 'exporting' ? <LoaderCircle size={14} className="spin" /> : <Download size={14} />}
      {state === 'exporting' ? 'Preparing PDF…' : state === 'downloaded' ? 'PDF downloaded' : 'Export PDF'}
    </button>
    {state === 'exporting' && <span role="status">Preparing the saved company report.</span>}
    {state === 'downloaded' && <span role="status">PDF download started.</span>}
    {error && <span className="cs-profile-export-error" role="alert"><CircleAlert size={12} />{error}</span>}
  </div>
}

export function FilingsTab({ profile, snapshot }: { profile: CompanyProfile; snapshot: Snapshot | undefined }) {
  const [query, setQuery] = useState('')
  const [category, setCategory] = useState('all')
  const filings = objectValue(latestRegistryData(snapshot)?.filings)
  const filingRecords = records(filings)
  const retrieval = objectValue(filings?.retrieval)
  const status = typeof filings?.status === 'string' ? filings.status : 'unavailable'
  const categoryCounts = filingRecords.reduce<Record<string, number>>((counts, item) => {
    const key = typeof item.category === 'string' ? item.category : 'uncategorized'
    counts[key] = (counts[key] || 0) + 1
    return counts
  }, {})
  const categories = Object.keys(categoryCounts).sort()
  const maxCategoryCount = Math.max(1, ...Object.values(categoryCounts))
  const filtered = filingRecords.filter((item) => {
    const matchesCategory = category === 'all' || item.category === category
    const text = [item.description, item.category, item.type, item.subcategory, item.transaction_id, item.date].join(' ').toLowerCase()
    return matchesCategory && text.includes(query.trim().toLowerCase())
  }).sort((a, b) => String(b.date || '').localeCompare(String(a.date || '')))
  const totalCount = typeof retrieval?.total_count === 'number' ? retrieval.total_count : null
  const capturedCount = Number(retrieval?.item_count ?? filingRecords.length)
  const focusCategories = ['capital', 'officers', 'accounts', 'confirmation-statement']
  const focusActivity = focusCategories.flatMap((key) => {
    const matching = filingRecords.filter((item) => item.category === key)
    if (!matching.length) return []
    const latest = [...matching].sort((a, b) => String(b.date || '').localeCompare(String(a.date || '')))[0]
    return [{ key, count: matching.length, latestDate: typeof latest.date === 'string' ? latest.date : null }]
  })

  return <section className="cs-profile-tab-content cs-filings-view" aria-labelledby="filings-heading">
    <div className="cs-profile-section-heading"><div><span className="cs-kicker">OFFICIAL REGISTRY RECORD</span><h3 id="filings-heading">Filing history</h3></div><a className="cs-governance-source" href={filingHistoryFallbackUrl(profile.register_id)} target="_blank" rel="noreferrer"><ExternalLink size={12} /> View official filing history</a></div>
    <p className="cs-filings-note">Registry entries are grouped into review areas. Descriptions summarize filing metadata only; filed documents have not been analyzed.</p>
    <div className="cs-filings-metrics"><div><span>Captured</span><strong>{formatCount(capturedCount)}</strong></div><div><span>Reported total</span><strong>{totalCount === null ? 'Not reported' : formatCount(totalCount)}</strong></div><div><span>Coverage</span><strong className={`cs-governance-status ${status}`}>{status.replaceAll('_', ' ')}</strong></div><div><span>Retrieved</span><strong>{timeLabel((retrieval?.retrieved_at as string | undefined) || null)}</strong></div></div>
    {status === 'unavailable' && <div className="cs-empty-note">Companies House filing history was unavailable in this snapshot. No conclusion is drawn from missing filing data.</div>}
    {status !== 'unavailable' && <>
      {categories.length > 0 && <section className="cs-filing-distribution" aria-label="Filing category distribution">
        <div className="cs-filing-distribution-heading"><div><h4>Captured filing mix</h4><small>{formatCount(capturedCount)} captured entr{capturedCount === 1 ? 'y' : 'ies'}{totalCount !== null && totalCount > capturedCount ? ` · ${formatCount(totalCount - capturedCount)} not captured` : ''}</small></div><span>Registry categories</span></div>
        <div className="cs-filing-bars" role="img" aria-label={categories.map((key) => `${key}: ${categoryCounts[key]} of ${capturedCount}`).join('; ')}>
          {categories.map((key) => <div className="cs-filing-bar-row" key={key}><span>{key.replaceAll('-', ' ')}</span><div className="cs-filing-bar-track"><i style={{ width: `${Math.max(2, categoryCounts[key] / maxCategoryCount * 100)}%` }} /></div><strong>{categoryCounts[key]}</strong></div>)}
        </div>
      </section>}
      {focusActivity.length > 0 && <section className="cs-filing-activity" aria-label="Filing activity for due diligence">
        <div className="cs-filing-distribution-heading"><div><h4>Activity to review</h4><small>Deterministic prompts from the captured register categories</small></div></div>
        <div className="cs-filing-activity-grid">{focusActivity.map(({ key, count, latestDate }) => <article key={key}><div><strong>{key.replaceAll('-', ' ')}</strong><span>{count} captured · latest {governanceDate(latestDate)}</span></div><p>{filingRationales[key]}</p></article>)}</div>
      </section>}
      <div className="cs-filings-toolbar"><label className="cs-governance-search"><Search size={14} /><input aria-label="Search filings" placeholder="Search descriptions or transaction IDs" value={query} onChange={(event) => setQuery(event.target.value)} /></label><label className="cs-filings-category">Category<select aria-label="Filter filing category" value={category} onChange={(event) => setCategory(event.target.value)}><option value="all">All categories</option>{categories.map((value) => <option value={value} key={value}>{value.replaceAll('-', ' ')}</option>)}</select></label></div>
      <details className="cs-filing-history-disclosure"><summary>Show captured filing history <span>{filtered.length} shown of {capturedCount} captured</span></summary>
        {filtered.length ? <ol className="cs-filing-timeline">{filtered.map((filing, index) => {
          const links = objectValue(filing.links)
          const documentUrl = publicDocumentUrl(links?.document, profile.register_id)
          const documentReference = officialDocumentReference(links?.document_metadata)
          const descriptionValues = objectValue(filing.description_values)
          const annotationText = filingAnnotationText(filing)
          const resolutions = Array.isArray(filing.resolutions) ? filing.resolutions.filter((item): item is RecordMap => Boolean(item) && typeof item === 'object') : []
          return <li className="cs-filing-entry" key={`${String(filing.transaction_id || filing.date || 'filing')}-${index}`}><span className="cs-filing-date">{governanceDate(filing.date)}</span><details><summary><span className="cs-filing-category">{String(filing.category || 'Category not reported').replaceAll('-', ' ')}</span><strong>{readableFilingDescription(filing.description)}</strong><small>{String(filing.type || 'Filing type not reported')}{filing.subcategory ? ` · ${String(filing.subcategory).replaceAll('-', ' ')}` : ''}</small></summary><div className="cs-filing-detail"><div><span>Registry description code</span><strong>{String(filing.description || 'Not provided')}</strong><span>Transaction ID</span><strong>{String(filing.transaction_id || 'Not provided')}</strong>{Object.entries(descriptionValues || {}).map(([key, value]) => <Fragment key={key}><span>{key.replaceAll('_', ' ')}</span><strong>{String(value)}</strong></Fragment>)}{annotationText.map((text, annotationIndex) => <small key={`annotation-${annotationIndex}`}>{text}</small>)}{documentReference && <><span>Registry document reference</span><strong>{documentReference}</strong></>}{Boolean(filing.document_id) && <><span>Document ID</span><strong>{String(filing.document_id)}</strong></>}{resolutions.map((resolution, resolutionIndex) => <small key={`resolution-${resolutionIndex}`}>{String(resolution.description || 'Resolution')}{resolution.document_id ? ` · Document ID ${String(resolution.document_id)}` : ''}</small>)}</div>{documentUrl && <a href={documentUrl} target="_blank" rel="noreferrer"><ExternalLink size={12} />Open official document</a>}<a href={filingHistoryFallbackUrl(profile.register_id)} target="_blank" rel="noreferrer"><ExternalLink size={12} />View official filing history</a>{!documentUrl && <small>Individual document link unavailable: no public document destination was captured.</small>}</div></details></li>
        })}</ol> : <div className="cs-empty-note">{status === 'confirmed_empty' ? 'No filings were returned in this completed registry capture.' : 'No captured filings match the current search and category filters.'}</div>}
        <small className="cs-governance-freshness">{Number(retrieval?.pages || 0)} page{Number(retrieval?.pages || 0) === 1 ? '' : 's'} retrieved · {Number(retrieval?.malformed_item_count || 0)} malformed entr{Number(retrieval?.malformed_item_count || 0) === 1 ? 'y' : 'ies'} omitted</small>
      </details>
    </>}
  </section>
}

function registryOverdueLabel(value: unknown) {
  if (value === true) return { label: 'Overdue per registry', tone: 'review' }
  if (value === false) return { label: 'Not marked overdue', tone: 'clear' }
  return { label: 'Overdue status unavailable', tone: 'unknown' }
}

export function RiskTab({ profile, snapshot }: { profile: CompanyProfile; snapshot: Snapshot | undefined }) {
  const data = latestRegistryData(snapshot)
  const risk = objectValue(data?.risk)
  const charges = objectValue(risk?.charges)
  const insolvency = objectValue(risk?.insolvency)
  const chargeRecords = records(charges)
  const cases = records(insolvency)
  const chargeStatus = typeof charges?.status === 'string' ? charges.status : 'unavailable'
  const insolvencyStatus = typeof insolvency?.status === 'string' ? insolvency.status : 'unavailable'
  const outstanding = chargeRecords.filter((item) => item.status === 'outstanding').length
  const partSatisfied = chargeRecords.filter((item) => item.status === 'part-satisfied').length
  const satisfied = chargeRecords.filter((item) => ['satisfied', 'fully-satisfied'].includes(String(item.status))).length
  const accounts = objectValue(data?.accounts)
  const confirmation = objectValue(data?.confirmation_statement)
  const accountsOverdue = registryOverdueLabel(accounts?.overdue)
  const confirmationOverdue = registryOverdueLabel(confirmation?.overdue)
  const sourceUrl = `https://find-and-update.company-information.service.gov.uk/company/${encodeURIComponent(profile.register_id)}`
  const technicalFailure = profile.insolvency_request_failure
  const filingTransactions = (charge: RecordMap) => Array.isArray(charge.transactions)
    ? charge.transactions.filter((entry): entry is RecordMap => Boolean(entry) && typeof entry === 'object')
    : []
  const chargeDetails = (charge: RecordMap) => {
    const classification = records({ items: charge.classification })
    const particulars = records({ items: charge.particulars })
    const securedDetails = records({ items: charge.secured_details })
    const transactions = filingTransactions(charge)
    const hasParticulars = particulars.length || securedDetails.length || transactions.length
    const chargeLink = Array.isArray(charge.links)
      ? charge.links.map((link) => publicChargeRecordUrl(link, profile.register_id)).find(Boolean)
      : null
    return <div className="cs-psc-record-detail"><span>Registry particulars</span>
      <strong>Created {governanceDate(charge.created_on)} · Delivered {governanceDate(charge.delivered_on)} · Satisfied {governanceDate(charge.satisfied_on)}</strong>
      <span>Register status</span><small>{chargeStatusMeaning(String(charge.status || ''))}</small>
      {classification.length ? <><span>Official classification</span>{classification.map((entry, index) => <small key={`classification-${index}`}>{readableChargeType(entry.type)} · {String(entry.description || 'Description not provided')} <em>(registry wording)</em></small>)}</> : null}
      {particulars.length ? <><span>Nature of security and assets</span>{particulars.map((particular, index) => <div className="cs-risk-detail-block" key={`particular-${index}`}><strong>{readableChargeType(particular.type)}</strong>{Boolean(particular.description) && <small>{String(particular.description)}</small>}{[['contains_fixed_charge', 'Fixed charge'], ['contains_floating_charge', 'Floating charge'], ['contains_negative_pledge', 'Negative pledge'], ['floating_charge_covers_all', 'Floating charge covers all assets']].filter(([key]) => particular[key as string] === true).map(([key, label]) => <small key={key}>{label}</small>)}</div>)}</> : null}
      {securedDetails.length ? <><span>Secured obligations</span>{securedDetails.map((detail, index) => <small key={`secured-${index}`}>{readableChargeType(detail.type)} · {String(detail.description || 'Description not provided')}</small>)}</> : null}
      {records({ items: charge.corporate_entities_entitled }).length > 0 && <><span>Named corporate persons entitled</span>{records({ items: charge.corporate_entities_entitled }).map((entity, index) => <small key={`entity-${index}`}>{String(entity.name)} · registry role: person entitled</small>)}</>}
      {transactions.length ? <><span>Charge filing transactions</span>{transactions.map((transaction, index) => <div className="cs-risk-transaction" key={`transaction-${index}`}><small>{String(transaction.filing_type || 'Filing')} · {governanceDate(transaction.delivered_on)}{transaction.insolvency_case_number ? ` · Case ${String(transaction.insolvency_case_number)}` : ''}</small>{Array.isArray(transaction.links) && transaction.links.flatMap((linkSet) => {
        const links = objectValue(linkSet)
        return links?.filing ? [<a href={filingHistoryFallbackUrl(profile.register_id)} target="_blank" rel="noreferrer" key={`filing-history-${index}`}><ExternalLink size={11} />View official filing history</a>] : []
      })}</div>)}</> : null}
      {!hasParticulars && <small>Details not captured — refresh research to retrieve available registry information.</small>}
      <small>Official charge identifier: {String(charge.official_identifier)}</small>
      {chargeLink && <a href={chargeLink} target="_blank" rel="noreferrer"><ExternalLink size={12} />Open official charge record</a>}
      <a href={`${sourceUrl}/charges`} target="_blank" rel="noreferrer"><ExternalLink size={12} />Open official charge register</a>
    </div>
  }

  return <section className="cs-profile-tab-content cs-risk-view" aria-labelledby="risk-heading">
    <div className="cs-profile-section-heading"><div><span className="cs-kicker">REGISTER OBSERVATIONS · HUMAN REVIEW REQUIRED</span><h3 id="risk-heading">Risk indicators</h3></div><a className="cs-governance-source" href={sourceUrl} target="_blank" rel="noreferrer"><ExternalLink size={12} /> Official company record</a></div>
    <div className="cs-risk-caveat"><ShieldAlert size={15} /><p>These are reported register observations, not a risk score or a conclusion about financial health. A registered charge does not necessarily establish outstanding debt, and missing insolvency records do not establish solvency.</p></div>
    <div className="cs-risk-summary"><div><span>Registered charges</span><strong>{governanceCountLabel(charges, chargeRecords.length)}</strong><small>{outstanding} outstanding · {partSatisfied} part-satisfied · {satisfied} satisfied</small></div><div><span>Insolvency</span><strong>{insolvencyStatus === 'unavailable' ? 'Unavailable' : governanceCountLabel(insolvency, cases.length)}</strong><small>{cases.length} cases captured · {insolvencyStatus.replaceAll('_', ' ')}</small></div><div><span>Accounts filing</span><strong className={`cs-risk-state ${accountsOverdue.tone}`}>{accountsOverdue.label}</strong><small>Next due {governanceDate(accounts?.next_due)}</small></div><div><span>Confirmation statement</span><strong className={`cs-risk-state ${confirmationOverdue.tone}`}>{confirmationOverdue.label}</strong><small>Next due {governanceDate(confirmation?.next_due)}</small></div></div>
    <div className="cs-risk-capture-status"><span className={`cs-governance-status ${chargeStatus}`}>Charges · {chargeStatus.replaceAll('_', ' ')}</span><small>Retrieved {timeLabel((objectValue(charges?.retrieval)?.retrieved_at as string | undefined) || null)}</small><span className={`cs-governance-status ${insolvencyStatus}`}>Insolvency · {insolvencyStatus.replaceAll('_', ' ')}</span><small>Retrieved {timeLabel((objectValue(insolvency?.retrieval)?.retrieved_at as string | undefined) || null)}</small></div>

    <section className="cs-profile-subsection" aria-labelledby="documented-observations-heading"><div className="cs-profile-section-heading compact"><div><h4 id="documented-observations-heading">Documented register observations</h4><p>Prioritized for review from the captured Companies House records.</p></div></div>
      {chargeStatus === 'unavailable' ? <div className="cs-empty-note">Charge data was unavailable in this capture; no conclusion is drawn from missing records.</div> : <>
        {(outstanding + partSatisfied) > 0 && <div className="cs-risk-priority"><strong>{outstanding + partSatisfied} charge record{outstanding + partSatisfied === 1 ? '' : 's'} marked outstanding or part-satisfied</strong><p>Companies House records security interests against company assets. Review the associated instrument and later filings to understand the security, its scope and whether subsequent events affect it. A register status is not a debt balance or proof that an obligation remains payable.</p><span>Recommended review: inspect the charge particulars, secured details and satisfaction or release filings; refer material security to a qualified reviewer.</span></div>}
        {chargeStatus === 'incomplete' && <div className="cs-empty-note">The charge response was incomplete. Displayed totals cover captured records only.</div>}
        {(outstanding + partSatisfied) > 0 && <div className="cs-psc-list">{chargeRecords.filter((item) => ['outstanding', 'part-satisfied'].includes(String(item.status))).map((charge, index) => {
        const status = String(charge.status || 'Status not reported')
        return <details className="cs-psc-record cs-charge-record" key={`${String(charge.official_identifier)}-${index}`}><summary><span><strong>{chargeClassification(charge)}</strong><small>Charge {String(charge.charge_number ?? charge.official_identifier)} · {status.replaceAll('-', ' ')}</small></span><span className="cs-psc-record-date">Created {governanceDate(charge.created_on)}</span></summary>{chargeDetails(charge)}</details>
        })}</div>}
        {chargeRecords.length === 0 && <div className="cs-empty-note">{chargeStatus === 'confirmed_empty' ? 'No registered charges were returned in this completed capture.' : 'No charge records were present in this capture.'}</div>}
        {satisfied > 0 && <details className="cs-satisfied-charges"><summary>{satisfied} satisfied charge record{satisfied === 1 ? '' : 's'}</summary><div className="cs-psc-list">{chargeRecords.filter((item) => ['satisfied', 'fully-satisfied'].includes(String(item.status))).map((charge, index) => <details className="cs-psc-record cs-charge-record" key={`satisfied-${String(charge.official_identifier)}-${index}`}><summary><span><strong>{chargeClassification(charge)}</strong><small>Charge {String(charge.charge_number ?? charge.official_identifier)} · {String(charge.status).replaceAll('-', ' ')}</small></span><span className="cs-psc-record-date">Satisfied {governanceDate(charge.satisfied_on)}</span></summary>{chargeDetails(charge)}</details>)}</div></details>}
      </>}
    </section>

    <section className="cs-profile-subsection" aria-labelledby="compliance-heading"><div className="cs-profile-section-heading compact"><div><h4 id="compliance-heading">Routine filing deadlines</h4><p>Calendar obligations are separated from adverse indicators.</p></div></div>
      <div className="cs-risk-compliance"><article><span>Accounts</span><strong className={`cs-risk-state ${accountsOverdue.tone}`}>{accountsOverdue.label}</strong><small>Next due {governanceDate(accounts?.next_due)} · last accounts made up to {governanceDate(objectValue(accounts?.last_accounts)?.made_up_to)}</small></article><article><span>Confirmation statement</span><strong className={`cs-risk-state ${confirmationOverdue.tone}`}>{confirmationOverdue.label}</strong><small>Next due {governanceDate(confirmation?.next_due)} · last made up to {governanceDate(confirmation?.last_made_up_to)}</small></article></div>
      {(accounts?.overdue === true || confirmation?.overdue === true) && <div className="cs-risk-priority"><strong>One or more filings are marked overdue by the registry</strong><p>Confirm the current register status and review any filing submitted after this snapshot’s retrieval time.</p><span>Recommended review: check the company record for the latest filing and contact the responsible company officer where appropriate.</span></div>}
    </section>

    <section className="cs-profile-subsection" aria-labelledby="insolvency-heading"><div className="cs-profile-section-heading compact"><div><h4 id="insolvency-heading">Unavailable information</h4><p>Insolvency coverage requires a successful register response.</p></div><a className="cs-governance-source" href={sourceUrl} target="_blank" rel="noreferrer"><ExternalLink size={12} /> Companies House</a></div>
      {insolvencyStatus === 'unavailable' ? <div className="cs-empty-note">Insolvency information was unavailable in this capture.</div> : cases.length ? <div className="cs-psc-list">{cases.map((caseItem, index) => <details className="cs-psc-record" key={`${String(caseItem.case_number || caseItem.type)}-${index}`}><summary><span><strong>{governanceEntityLabel(caseItem.type)}</strong><small>Companies House register observation · Case {String(caseItem.case_number || 'number not reported')}</small></span><span className="cs-psc-record-date">{Array.isArray(caseItem.dates) && caseItem.dates[0] ? governanceDate(objectValue(caseItem.dates[0])?.date) : 'Date not reported'}</span></summary><div className="cs-psc-record-detail"><span>Case dates</span>{Array.isArray(caseItem.dates) && caseItem.dates.length ? caseItem.dates.map((dateEntry, dateIndex) => <small key={`${String(objectValue(dateEntry)?.type)}-${dateIndex}`}>{String(objectValue(dateEntry)?.type || 'Case date').replaceAll('-', ' ')} · {governanceDate(objectValue(dateEntry)?.date)}</small>) : <small>No case dates were reported.</small>}{Array.isArray(caseItem.notes) && caseItem.notes.map((note, noteIndex) => <small key={`note-${noteIndex}`}>{String(note)}</small>)}<small>Case reference: {String(caseItem.case_number || 'Not provided')}</small></div></details>)}</div> : <div className="cs-empty-note">{insolvencyStatus === 'confirmed_empty' ? 'No insolvency cases were listed in this completed response. This does not establish financial health.' : 'No case records are present in this partial capture.'}</div>}
      {insolvencyStatus === 'unavailable' && <div className="cs-risk-unavailable-explanation"><p>This snapshot cannot confirm whether Companies House has insolvency information. A missing or unavailable resource is not evidence that no proceedings exist.</p><details><summary>Technical request details</summary>{technicalFailure ? <div><strong>{technicalFailure.error_code === 'provider_request_rejected_404' ? 'HTTP 404 · Resource not found' : String(technicalFailure.error_code || 'Provider request failed')}</strong><small>{technicalFailure.provider} · {technicalFailure.operation} · {timeLabel(technicalFailure.created_at)}</small><p>{technicalFailure.error_code === 'provider_request_rejected_404' ? 'The Companies House API documents HTTP 404 as “Resource not found” for this endpoint. It does not define that response as a confirmed-empty insolvency result.' : 'The saved usage record contains a sanitized error code only; the provider response body is not retained.'}</p></div> : <p>No technical failure detail is available for this historical snapshot.</p>}</details></div>}
    </section>
  </section>
}

export function ProfilePanel({ profile, onClose, onStartResearch, token, workspaceId }: { profile: CompanyProfile; onClose: () => void; onStartResearch?: () => void; token?: string; workspaceId?: string }) {
  const [activeTab, setActiveTab] = useState<ProfileTab>('overview')
  const reducedMotion = useReducedMotion()
  const tabRefs = useRef(new Map<ProfileTab, HTMLButtonElement>())
  const tablistRef = useRef<HTMLDivElement>(null)
  const snapshot = profile.snapshots[0]
  const panel = activeTab === 'overview'
    ? <OverviewTab profile={profile} snapshot={snapshot} onNavigate={setActiveTab} />
    : activeTab === 'governance'
      ? <GovernanceTab profile={profile} snapshot={snapshot} />
      : activeTab === 'filings'
        ? <FilingsTab profile={profile} snapshot={snapshot} />
        : activeTab === 'risk'
          ? <RiskTab profile={profile} snapshot={snapshot} />
      : activeTab === 'relationships'
        ? <RelationshipsTab profile={profile} snapshot={snapshot} />
      : activeTab === 'evidence'
        ? <section className="cs-profile-tab-content" aria-labelledby="evidence-heading"><div className="cs-profile-section-heading"><div><span className="cs-kicker">SOURCE RELATIONSHIPS</span><h3 id="evidence-heading">Evidence and source inspector</h3></div><span className="cs-profile-version">{profile.findings.length} claims · {profile.sources.length} sources</span></div><EvidenceTab profile={profile} /></section>
        : activeTab === 'history' ? <HistoryTab profile={profile} /> : null

  const officerCollection = objectValue(objectValue(latestRegistryData(snapshot)?.governance)?.officers)
  const controllerCollection = objectValue(objectValue(latestRegistryData(snapshot)?.governance)?.significant_control)
  const officerTotal = !officerCollection || officerCollection.status === 'unavailable' ? '—' : `${records(officerCollection).filter((entry) => entry.status === 'current').length}${officerCollection.status === 'incomplete' ? '+' : ''}`
  const controllerTotal = !controllerCollection || controllerCollection.status === 'unavailable' ? '—' : `${records(controllerCollection).filter((entry) => entry.status === 'current' && entry.statement !== true).length}${controllerCollection.status === 'incomplete' ? '+' : ''}`
  const sourceLinked = profile.findings.filter((finding) => finding.evidence.length > 0).length
  const registeredAddress = profile.registered_address ? Object.values(profile.registered_address).filter((value): value is string => typeof value === 'string' && value.trim().length > 0).join(', ') : ''
  function moveTab(event: KeyboardEvent<HTMLDivElement>) {
    const currentIndex = tabs.findIndex((tab) => tab.id === activeTab)
    const nextIndex = event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length - 1 : (currentIndex + (event.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length
    if (['ArrowRight', 'ArrowLeft', 'Home', 'End'].includes(event.key)) {
      event.preventDefault()
      const next = tabs[nextIndex].id
      setActiveTab(next)
      tabRefs.current.get(next)?.focus()
    }
  }
  return <motion.section className="cs-profile-panel dossier-extravaganza" initial={reducedMotion ? false : { opacity: 0, y: 12, scale: .995 }} animate={{ opacity: 1, y: 0, scale: 1 }} transition={{ duration: reducedMotion ? 0 : .28, ease: [.22, 1, .36, 1] }} aria-labelledby="profile-title">
    <div className="dossier-toolbar"><button type="button" className="dossier-back" onClick={onClose}><ArrowUpRight size={14} /> Back to companies</button><span>DOSSIER / SAVED SNAPSHOT</span><span className="dossier-version">{profile.jurisdiction} · {profile.register_id}</span></div>
    <header className="dossier-hero"><div className="dossier-hero-copy"><span className="dossier-eyebrow"><i /> CORPORATE INTELLIGENCE / {profile.jurisdiction}</span><h2 id="profile-title">{profile.name}</h2><div className="dossier-hero-identity"><span className="dossier-company-status"><i />{profile.status || 'Status not reported'}</span><span>{profile.jurisdiction} / {profile.register_id}</span><span>{profile.legal_form || 'Legal form not reported'}</span></div>{registeredAddress && <p className="dossier-address">Registered office · {registeredAddress}</p>}<div className="dossier-actions"><button type="button" className="dossier-action primary" onClick={() => setActiveTab('ask')}><MessageSquareText size={15} /> Ask CompanyScope</button><ExportResearchPdfButton profile={profile} /><button type="button" className="dossier-action" onClick={onStartResearch}><Clock3 size={15} /> New research</button></div></div><DossierSeal companyName={profile.name} /></header>
    <div className="cs-profile-tabs dossier-tabs" ref={tablistRef} role="tablist" aria-label="Company profile sections" onKeyDown={moveTab}>{tabs.map(({ id, label, icon: Icon }) => <motion.button ref={(node) => { if (node) tabRefs.current.set(id, node); else tabRefs.current.delete(id) }} type="button" role="tab" id={`company-profile-tab-${id}`} aria-controls="company-profile-tabpanel" aria-selected={activeTab === id} tabIndex={activeTab === id ? 0 : -1} className={activeTab === id ? 'active' : ''} key={id} onClick={() => setActiveTab(id)} whileHover={reducedMotion ? undefined : { y: -1 }} whileTap={reducedMotion ? undefined : { scale: .98 }} transition={{ duration: reducedMotion ? 0 : .15 }}><Icon size={15} />{label}{activeTab === id && <motion.span layoutId="profile-tab-indicator" className="cs-profile-tab-indicator" transition={reducedMotion ? { duration: 0 } : { type: 'spring', stiffness: 500, damping: 38 }} />}</motion.button>)}</div>
    <section className="dossier-facts" aria-label="Captured company intelligence metrics"><div><span>Evidence sources</span><strong>{profile.sources.length || '—'}</strong></div><div><span>Source-linked findings</span><strong>{sourceLinked} / {profile.findings.length}</strong></div><div><span>Current officers</span><strong>{officerTotal}</strong></div><div><span>Snapshot captured</span><strong>{snapshot ? new Intl.DateTimeFormat('en-GB', { day: '2-digit', month: 'short', year: 'numeric' }).format(new Date(snapshot.captured_at)) : '—'}</strong></div><small>Reported controllers · {controllerTotal}</small></section>
    <div id="company-profile-tabpanel" role="tabpanel" aria-labelledby={`company-profile-tab-${activeTab}`} className="cs-profile-tabpanel">
      <div hidden={activeTab !== 'ask'}><AskCompanyScope key={`${workspaceId || 'workspace'}:${profile.id}`} companyId={profile.id} companyName={profile.name} token={token} workspaceId={workspaceId} /></div>
      <AnimatePresence mode="wait" initial={false}>{activeTab !== 'ask' && <motion.div key={activeTab} className="cs-profile-tab-enter" initial={reducedMotion ? false : { opacity: 0, y: 6, filter: 'blur(2px)' }} animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }} exit={reducedMotion ? undefined : { opacity: 0, y: -3, filter: 'blur(1px)' }} transition={{ duration: reducedMotion ? 0 : .2, ease: [.22, 1, .36, 1] }}>{panel}</motion.div>}</AnimatePresence>
    </div>
    <div className="cs-human-review dossier-human-review"><ShieldAlert size={16} /><span>CompanyScope research is preliminary. A qualified professional should verify the underlying records and cited sources before legal reliance.</span></div>
  </motion.section>
}
