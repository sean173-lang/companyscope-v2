import { lazy, Suspense, useState } from 'react'
import { Activity, ArrowUpRight, Building2, Clock3, ExternalLink, FileText, History, LayoutDashboard, Network, Search, ShieldAlert, Users } from 'lucide-react'
import { motion, useReducedMotion } from 'motion/react'
import type { CompanyProfile } from '../lib/company'
const EvidenceGraph = lazy(() => import('./EvidenceGraph'))

type Snapshot = CompanyProfile['snapshots'][number]
type RecordMap = Record<string, unknown>
type ProfileTab = 'overview' | 'governance' | 'evidence' | 'history'
type TimelineEntry = { id: string; date: string; label: string; detail: string; kind: 'snapshot' | 'report' | 'change'; content: unknown }

const tabs: { id: ProfileTab; label: string; icon: typeof LayoutDashboard }[] = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'governance', label: 'Governance', icon: Users },
  { id: 'evidence', label: 'Evidence', icon: Network },
  { id: 'history', label: 'History', icon: History },
]

function timeLabel(value: string | null) {
  if (!value) return 'Not researched yet'
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? 'Date unavailable' : new Intl.DateTimeFormat('en-GB', { dateStyle: 'medium', timeStyle: 'short' }).format(date)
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
    .replace(/\n\nFindings require qualified human verification before legal reliance\.?\s*$/i, '')
    .trim() || null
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

function governanceCountLabel(collection: RecordMap | undefined, count: number) {
  if (!collection || collection.status === 'unavailable') return '—'
  return collection.status === 'incomplete' ? `≥${count}` : String(count)
}

export function GovernanceTab({ profile, snapshot }: { profile: CompanyProfile; snapshot: Snapshot | undefined }) {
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
  const sourceUrl = `https://find-and-update.company-information.service.gov.uk/company/${encodeURIComponent(profile.register_id)}`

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
  const address = profile.registered_address ? Object.values(profile.registered_address).filter((value): value is string => typeof value === 'string' && value.length > 0).join(', ') : ''
  const unavailableSources = profile.sources.filter((source) => source.availability_status === 'unavailable').length
  const uncheckedSources = profile.sources.filter((source) => source.availability_status === 'unchecked').length
  const statusKnown = Boolean(officerCollection?.status && controlCollection?.status)

  return <section className="cs-profile-tab-content cs-overview-tab" aria-labelledby="overview-heading">
    <div className="cs-profile-section-heading"><div><span className="cs-kicker">EXECUTIVE BRIEF</span><h3 id="overview-heading">Corporate overview</h3></div><span className="cs-freshness-chip"><Clock3 size={13} /> Researched {timeLabel(profile.last_researched_at)}</span></div>
    <div className="cs-overview-identity"><div className="cs-overview-monogram"><Building2 size={20} /></div><div><h4>{profile.name}</h4><p>{profile.jurisdiction} · Company number {profile.register_id} · {profile.legal_form || 'Legal form not recorded'}</p>{address && <small>Registered office · {address}</small>}</div><span className={`cs-overview-status ${profile.status?.toLowerCase() === 'active' ? 'active' : ''}`}>{profile.status || 'Status not reported'}</span></div>
    <div className="cs-overview-metrics"><div><span>Current officers</span><strong>{governanceCountLabel(officerCollection, currentOfficers)}</strong></div><div><span>Reported controllers</span><strong>{governanceCountLabel(controlCollection, currentControls)}</strong></div><div><span>Latest snapshot</span><strong>{snapshot ? `v${snapshot.version}` : 'Unavailable'}</strong></div><div><span>Evidence sources</span><strong>{profile.sources.length}</strong></div></div>
    <div className="cs-overview-columns">
      <section className="cs-overview-summary"><div className="cs-profile-section-heading compact"><div><span className="cs-kicker">LATEST RESEARCH</span><h4>{latestReport?.title || 'Research summary'}</h4></div><span>{latestReport ? timeLabel(latestReport.generated_at) : 'No report'}</span></div>{summary ? <p>{summary}</p> : <div className="cs-empty-note">No saved research summary is available for this company.</div>}<button className="cs-inline-link" type="button" onClick={() => onNavigate('history')}>View reports and history <ArrowUpRight size={13} /></button></section>
      <section className="cs-overview-findings"><div className="cs-profile-section-heading compact"><div><span className="cs-kicker">REVIEW PRIORITIES</span><h4>Recent findings</h4></div><span>{profile.findings.length} recorded</span></div>{profile.findings.length ? <div className="cs-overview-finding-list">{profile.findings.slice(0, 3).map((finding) => <article key={finding.id}><span className={`cs-verification ${finding.verification_state}`}>{finding.verification_state}</span><strong>{finding.claim}</strong><small>{finding.evidence.length} linked source{finding.evidence.length === 1 ? '' : 's'}</small></article>)}</div> : <div className="cs-empty-note">No findings are recorded in this profile.</div>}</section>
    </div>
    <div className="cs-overview-limits"><ShieldAlert size={15} /><span><strong>Evidence limitations</strong>{' '}{unavailableSources} unavailable and {uncheckedSources} unchecked sources; quote matching alone does not establish that evidence entails a claim. All findings require human review.</span><button className="cs-inline-link" type="button" onClick={() => onNavigate('evidence')}>Inspect evidence <ArrowUpRight size={13} /></button></div>
    {!statusKnown && <p className="cs-overview-coverage-note">Governance coverage is not available in this snapshot. View the Governance tab for capture details.</p>}
    <nav className="cs-profile-quick-nav" aria-label="Company intelligence shortcuts"><button type="button" onClick={() => onNavigate('governance')}><Users size={14} /> Governance details <ArrowUpRight size={12} /></button><button type="button" onClick={() => onNavigate('evidence')}><Network size={14} /> Evidence graph <ArrowUpRight size={12} /></button><button type="button" onClick={() => onNavigate('history')}><History size={14} /> Reports and history <ArrowUpRight size={12} /></button></nav>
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

export function ProfilePanel({ profile, onClose }: { profile: CompanyProfile; onClose: () => void }) {
  const [activeTab, setActiveTab] = useState<ProfileTab>('overview')
  const reducedMotion = useReducedMotion()
  const snapshot = profile.snapshots[0]
  const panel = activeTab === 'overview'
    ? <OverviewTab profile={profile} snapshot={snapshot} onNavigate={setActiveTab} />
    : activeTab === 'governance'
      ? <GovernanceTab profile={profile} snapshot={snapshot} />
      : activeTab === 'evidence'
        ? <section className="cs-profile-tab-content" aria-labelledby="evidence-heading"><div className="cs-profile-section-heading"><div><span className="cs-kicker">SOURCE RELATIONSHIPS</span><h3 id="evidence-heading">Evidence graph and inspector</h3></div><span className="cs-profile-version">{profile.findings.length} claims · {profile.sources.length} sources</span></div><SuspenseEvidence profile={profile} /></section>
        : <HistoryTab profile={profile} />

  return <motion.section className="cs-profile-panel" initial={reducedMotion ? false : { opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} aria-labelledby="profile-title">
    <header className="cs-profile-heading"><div><span className="cs-kicker">SAVED COMPANY PROFILE · {profile.jurisdiction}</span><h2 id="profile-title">{profile.name}</h2><p>{profile.legal_form || 'Legal form not recorded'} · Register ID {profile.register_id} · {profile.status || 'Status not reported'}</p></div><button type="button" className="cs-quiet-button" onClick={onClose}>Close profile</button></header>
    <div className="cs-profile-tabs" role="tablist" aria-label="Company profile sections">{tabs.map(({ id, label, icon: Icon }) => <button type="button" role="tab" id={`company-profile-tab-${id}`} aria-controls="company-profile-tabpanel" aria-selected={activeTab === id} tabIndex={activeTab === id ? 0 : -1} className={activeTab === id ? 'active' : ''} key={id} onClick={() => setActiveTab(id)}><Icon size={14} />{label}</button>)}</div>
    <motion.div key={activeTab} id="company-profile-tabpanel" role="tabpanel" aria-labelledby={`company-profile-tab-${activeTab}`} className="cs-profile-tabpanel" initial={reducedMotion ? false : { opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: reducedMotion ? 0 : 0.16 }}>{panel}</motion.div>
    <div className="cs-human-review"><ShieldAlert size={16} /><span>Preliminary AI-generated intelligence. A qualified professional must verify each claim and source before legal reliance.</span></div>
  </motion.section>
}

function SuspenseEvidence({ profile }: { profile: CompanyProfile }) {
  return <Suspense fallback={<div className="cs-empty-note" role="status">Loading claim and source relationships…</div>}><EvidenceGraph profile={profile} /></Suspense>
}
