import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState, type FormEvent, type KeyboardEvent as ReactKeyboardEvent } from 'react'
import { Activity, ArrowDownRight, ArrowRight, ArrowUpRight, Building2, Clock3, ExternalLink, FileText, LoaderCircle, Search, ShieldAlert, Sparkles } from 'lucide-react'
import { motion, useReducedMotion } from 'motion/react'
import { getCompanies, getCompany, getRegistryCandidates, streamResearch, type CompanyListItem, type CompanyProfile, type RegistryCandidate, type ResearchProgress } from '../lib/company'

const EvidenceGraph = lazy(() => import('./EvidenceGraph'))

type Props = { token: string; workspaceId: string; mode: 'overview' | 'companies'; onStartResearch?: () => void }

const stageNames: Record<string, string> = {
  registry: 'Corporate registry',
  public_sources: 'Public evidence search',
  structured_analysis: 'Structured analysis',
  persistence: 'Workspace persistence',
}
const legalJokes = ['Partner asks for a “quick” 40-page memo.', 'Time entry rejected: “0.1 is not a strategy.”', 'Your espresso has been billed as a disbursement.']

function timeLabel(value: string | null) {
  if (!value) return 'Not researched yet'
  return new Intl.DateTimeFormat('en-GB', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value))
}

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

function ProfilePanel({ profile, onClose }: { profile: CompanyProfile; onClose: () => void }) {
  const [olderSnapshot, setOlderSnapshot] = useState('')
  const snapshots = profile.snapshots
  const selectedOlder = snapshots.find((item) => item.id === olderSnapshot)
  const latest = snapshots[0]
  const sourceMap = useMemo(() => new Map(profile.sources.map((source) => [source.id, source])), [profile.sources])
  const snapshotDifferences = selectedOlder && latest
    ? [...new Set([...Object.keys(selectedOlder.data), ...Object.keys(latest.data)])]
      .filter((key) => JSON.stringify(selectedOlder.data[key]) !== JSON.stringify(latest.data[key]))
    : []

  return (
    <motion.section className="cs-profile-panel" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} aria-labelledby="profile-title">
      <div className="cs-profile-heading">
        <div><span className="cs-kicker">SAVED COMPANY PROFILE · {profile.jurisdiction}</span><h2 id="profile-title">{profile.name}</h2><p>{profile.legal_form || 'Legal form not recorded'} · Register ID {profile.register_id}</p></div>
        <button className="cs-quiet-button" onClick={onClose}>Close profile</button>
      </div>
      <div className="cs-profile-facts">
        <div><span>Registry status</span><strong>{profile.status || 'Not reported'}</strong></div>
        <div><span>Incorporated</span><strong>{profile.incorporation_date || 'Not reported'}</strong></div>
        <div><span>Last researched</span><strong>{timeLabel(profile.last_researched_at)}</strong></div>
        <div><span>Snapshot versions</span><strong>{snapshots.length}</strong></div>
      </div>

      <section className="cs-subsection" aria-labelledby="reports-title">
        <div className="cs-section-title"><div><span className="cs-kicker">EVIDENCE-BACKED INTELLIGENCE</span><h3 id="reports-title">Research findings</h3></div><span className="cs-count">{profile.findings.length} claims</span></div>
        {profile.findings.length ? <div className="cs-finding-list">{profile.findings.map((finding) => (
          <article className="cs-finding" key={finding.id}>
            <div className={`cs-verification ${finding.verification_state}`}>{finding.verification_state}</div>
            <div className="cs-finding-body"><h4>{finding.claim}</h4>{finding.reasoning && <p>{finding.reasoning}</p>}
              <div className="cs-evidence-links">{finding.evidence.length ? finding.evidence.map((reference) => {
                const source = sourceMap.get(reference.source_id)
                if (!source) return null
                const href = safeExternalUrl(source.canonical_url)
                return href ? <a href={href} target="_blank" rel="noreferrer" key={reference.source_id}><ExternalLink size={12} />{source.title || source.publisher || 'Open source'}<span>{reference.locator?.startsWith('quote-sha256:') ? 'Quote hash' : 'Evidence link'}</span></a> : <span className="cs-unverified-note" key={reference.source_id}>Source URL is not a safe external link.</span>
              }) : <span className="cs-unverified-note">No retained evidence link; human verification required.</span>}</div>
            </div>
          </article>
        ))}</div> : <div className="cs-empty-note">No findings are recorded in this workspace profile.</div>}
      </section>

      <section className="cs-subsection">
        <div className="cs-section-title"><div><span className="cs-kicker">SOURCE INSPECTION</span><h3>Retrieved public sources</h3></div><span className="cs-count">{profile.sources.length} sources</span></div>
        {profile.sources.length ? <div className="cs-source-list">{profile.sources.map((source) => {
          const href = safeExternalUrl(source.canonical_url)
          const content = <><span className="cs-source-icon"><ExternalLink size={14} /></span><span><strong>{source.title || source.canonical_url}</strong><small>{source.publisher || source.source_type} · Retrieved {timeLabel(source.retrieved_at)}</small></span><ArrowUpRight size={14} /></>
          return href ? <a key={source.id} href={href} target="_blank" rel="noreferrer" className="cs-source-row">{content}</a> : <div key={source.id} className="cs-source-row" aria-label="Source URL unavailable">{content}</div>
        })}</div> : <div className="cs-empty-note">No source records are available yet.</div>}
        <p className="cs-retention-note">Original excerpts are not retained. Source pages open at their publisher; linked quote hashes support provenance checks but are not a substitute for reviewing the source in context.</p>
      </section>

      <section className="cs-subsection">
        <div className="cs-section-title"><div><span className="cs-kicker">SNAPSHOT HISTORY</span><h3>Changes over time</h3></div><span className="cs-count">{profile.changes.length} detected changes</span></div>
        {profile.changes.length ? <div className="cs-change-list">{profile.changes.map((change) => <article key={change.id}><span className="cs-change-icon">{change.change_type === 'added' ? <ArrowUpRight size={14} /> : <ArrowDownRight size={14} />}</span><div><strong>{change.summary}</strong><small>{timeLabel(change.detected_at)} · {change.change_type}</small></div></article>)}</div> : <div className="cs-empty-note">No differences have been detected between saved snapshots.</div>}
        {snapshots.length > 1 && <div className="cs-snapshot-compare"><label htmlFor="snapshot-compare">Compare the latest snapshot with</label><select id="snapshot-compare" value={olderSnapshot} onChange={(event) => setOlderSnapshot(event.target.value)}><option value="">Choose earlier version</option>{snapshots.slice(1).map((snapshot) => <option value={snapshot.id} key={snapshot.id}>Version {snapshot.version} · {timeLabel(snapshot.captured_at)}</option>)}</select>
          {selectedOlder && latest && <div className="cs-compare-grid"><div><span>Earlier capture</span><strong>v{selectedOlder.version} · {timeLabel(selectedOlder.captured_at)}</strong></div><div><span>Latest capture</span><strong>v{latest.version} · {timeLabel(latest.captured_at)}</strong></div><p>{snapshotDifferences.length} field difference{snapshotDifferences.length === 1 ? '' : 's'} across the stored snapshots.</p>{snapshotDifferences.map((key) => <div className="cs-difference-row" key={key}><span>{key}</span><strong>{JSON.stringify(selectedOlder.data[key] ?? null)} <ArrowRight size={11} /> {JSON.stringify(latest.data[key] ?? null)}</strong></div>)}</div>}
        </div>}
      </section>

      <section className="cs-subsection">
        <div className="cs-section-title"><div><span className="cs-kicker">EVIDENCE GRAPH</span><h3>Claims connected to sources</h3></div></div>
        <Suspense fallback={<div className="cs-empty-note" role="status">Loading claim and source relationships…</div>}>
          <EvidenceGraph profile={profile} />
        </Suspense>
      </section>

      <section className="cs-subsection">
        <div className="cs-section-title"><div><span className="cs-kicker">REPORT VERSIONS</span><h3>Saved research reports</h3></div><span className="cs-count">{profile.reports.length} reports</span></div>
        {profile.reports.length ? profile.reports.map((report) => <details className="cs-report" key={report.id}><summary><FileText size={15} /><span>{report.title}</span><small>v{report.version} · {timeLabel(report.generated_at)}</small></summary><pre>{report.body}</pre></details>) : <div className="cs-empty-note">No reports have been saved for this company.</div>}
      </section>
      <div className="cs-human-review"><ShieldAlert size={16} /><span>Preliminary AI-generated intelligence. A qualified professional must verify each claim and source before legal reliance.</span></div>
    </motion.section>
  )
}

export default function CompanyWorkspace({ token, workspaceId, mode, onStartResearch }: Props) {
  const reducedMotion = useReducedMotion()
  const [companies, setCompanies] = useState<CompanyListItem[]>([])
  const [loading, setLoading] = useState(true)
  const [listError, setListError] = useState('')
  const [query, setQuery] = useState('')
  const [name, setName] = useState('')
  const [jurisdiction, setJurisdiction] = useState<'GB' | 'DE'>('GB')
  const [registryCandidates, setRegistryCandidates] = useState<RegistryCandidate[]>([])
  const [selectedCandidate, setSelectedCandidate] = useState<RegistryCandidate | null>(null)
  const [registryLoading, setRegistryLoading] = useState(false)
  const [registryError, setRegistryError] = useState('')
  const [registryListOpen, setRegistryListOpen] = useState(false)
  const [activeCandidateIndex, setActiveCandidateIndex] = useState(-1)
  const [allowProviders, setAllowProviders] = useState(false)
  const [researching, setResearching] = useState(false)
  const [progress, setProgress] = useState<ResearchProgress[]>([])
  const [researchError, setResearchError] = useState('')
  const [summary, setSummary] = useState('')
  const [profile, setProfile] = useState<CompanyProfile | null>(null)
  const [gameOpen, setGameOpen] = useState(false)

  const refreshCompanies = useCallback(async () => {
    setLoading(true)
    try {
      setCompanies(await getCompanies(token, workspaceId, query))
      setListError('')
    } catch (error) {
      setListError(error instanceof Error ? error.message : 'Saved companies could not be loaded.')
    } finally {
      setLoading(false)
    }
  }, [token, workspaceId, query])

  useEffect(() => { void refreshCompanies() }, [refreshCompanies])

  useEffect(() => {
    const search = name.trim()
    if (jurisdiction !== 'GB' || selectedCandidate || search.length < 2) {
      setRegistryCandidates([])
      setRegistryLoading(false)
      return
    }
    const controller = new AbortController()
    let cancelled = false
    const debounce = window.setTimeout(async () => {
      setRegistryLoading(true)
      setRegistryError('')
      try {
        const result = await getRegistryCandidates(token, workspaceId, search, controller.signal)
        if (!cancelled) {
          setRegistryCandidates(result.candidates)
          setActiveCandidateIndex(-1)
          setRegistryListOpen(true)
        }
      } catch (error) {
        if (!cancelled && !controller.signal.aborted) {
          setRegistryCandidates([])
          setRegistryError(error instanceof Error ? error.message : 'Companies House search is unavailable.')
          setRegistryListOpen(true)
        }
      } finally {
        if (!cancelled) setRegistryLoading(false)
      }
    }, 350)
    return () => {
      cancelled = true
      window.clearTimeout(debounce)
      controller.abort()
    }
  }, [jurisdiction, name, selectedCandidate, token, workspaceId])

  async function openProfile(companyId: string) {
    setProfile(null)
    setListError('')
    try {
      setProfile(await getCompany(token, workspaceId, companyId))
    } catch (error) {
      setListError(error instanceof Error ? error.message : 'Company profile could not be loaded.')
    }
  }

  function chooseCandidate(candidate: RegistryCandidate) {
    setSelectedCandidate(candidate)
    setName(candidate.official_name)
    setRegistryCandidates([])
    setRegistryError('')
    setRegistryListOpen(false)
    setActiveCandidateIndex(-1)
    setAllowProviders(false)
  }

  function handleRegistryKeyDown(event: ReactKeyboardEvent<HTMLInputElement>) {
    if (event.key === 'Escape') {
      setRegistryListOpen(false)
      setActiveCandidateIndex(-1)
      return
    }
    if (!registryListOpen || registryCandidates.length === 0) return
    if (event.key === 'ArrowDown') {
      event.preventDefault()
      setActiveCandidateIndex((index) => (index + 1) % registryCandidates.length)
    } else if (event.key === 'ArrowUp') {
      event.preventDefault()
      setActiveCandidateIndex((index) => (index <= 0 ? registryCandidates.length - 1 : index - 1))
    } else if (event.key === 'Enter' && activeCandidateIndex >= 0) {
      event.preventDefault()
      chooseCandidate(registryCandidates[activeCandidateIndex])
    }
  }

  async function submitResearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!allowProviders || researching || (jurisdiction === 'GB' && !selectedCandidate)) return
    setResearching(true)
    setProgress([])
    setResearchError('')
    setSummary('')
    setProfile(null)
    try {
      const result = await streamResearch(token, workspaceId, {
        company_name: selectedCandidate?.official_name || name.trim(),
        company_number: selectedCandidate?.registration_number,
        jurisdiction,
        confirm_external_request: true,
      }, (next) => setProgress((items) => [...items, next]))
      setSummary(result.summary)
      await refreshCompanies()
      await openProfile(result.company_id)
    } catch (error) {
      setResearchError(error instanceof Error ? error.message : 'Research could not be completed.')
    } finally {
      setResearching(false)
    }
  }

  const progressByStage = new Map(progress.map((item) => [item.stage, item]))
  const layout = reducedMotion === false ? { initial: { opacity: 0, y: 10 }, animate: { opacity: 1, y: 0 } } : {}

  return (
    <div className="cs-workspace content">
      {mode === 'companies' && <motion.div className="cs-hero" {...layout}>
        <div><span className="cs-kicker"><span className="cs-kicker-dot" /> COMPANY INTELLIGENCE</span><h1>Your company<br /><em>intelligence library.</em></h1><p>Corporate registry facts, public evidence, and structured analysis in one workspace.</p></div>
        <div className="cs-hero-mark" aria-hidden="true"><Building2 size={31} /><span>CS / {jurisdiction}</span></div>
      </motion.div>}

      {mode === 'overview' && <section className="cs-research-card" aria-labelledby="research-title">
        <div className="cs-card-heading"><div><span className="cs-kicker">START A RESEARCH RUN</span><h2 id="research-title">Find a company</h2></div><span className="cs-secure-badge"><ShieldAlert size={13} /> Authenticated workspace</span></div>
        <form className="cs-research-form" onSubmit={submitResearch}>
          <div className="cs-research-input-row">
            <div className="cs-field cs-company-field cs-registry-field" onBlur={(event) => {
              if (!event.currentTarget.contains(event.relatedTarget as Node | null)) {
                setRegistryListOpen(false)
                setActiveCandidateIndex(-1)
              }
            }}>
              <label htmlFor="company-query">Company name or registration number</label>
              <div className="cs-company-input"><Search size={16} aria-hidden="true" /><input
                id="company-query"
                role={jurisdiction === 'GB' ? 'combobox' : undefined}
                aria-autocomplete={jurisdiction === 'GB' ? 'list' : undefined}
                aria-expanded={jurisdiction === 'GB' ? registryListOpen && !selectedCandidate && name.trim().length >= 2 : undefined}
                aria-controls={jurisdiction === 'GB' ? 'registry-candidate-list' : undefined}
                aria-activedescendant={activeCandidateIndex >= 0 ? `registry-candidate-${activeCandidateIndex}` : undefined}
                aria-describedby="registry-search-hint"
                autoComplete="organization"
                placeholder={jurisdiction === 'GB' ? 'Search by legal name or Companies House number' : 'Enter the exact registered company name'}
                value={name}
                onFocus={() => { if (jurisdiction === 'GB' && !selectedCandidate && name.trim().length >= 2) setRegistryListOpen(true) }}
                onKeyDown={handleRegistryKeyDown}
                onChange={(event) => {
                  setName(event.target.value)
                  setSelectedCandidate(null)
                  setAllowProviders(false)
                  setRegistryCandidates([])
                  setRegistryLoading(false)
                  setActiveCandidateIndex(-1)
                  setRegistryError('')
                  setRegistryListOpen(true)
                }}
                disabled={researching}
                required
                minLength={2}
                maxLength={200}
              />{registryLoading && jurisdiction === 'GB' && <LoaderCircle size={15} className="spin cs-registry-spinner" aria-label="Searching Companies House" />}</div>
              <span id="registry-search-hint" className="cs-registry-hint">{jurisdiction === 'GB' ? 'Companies House is searched as you type. Tavily and OpenAI are not contacted until you select an entity and confirm research.' : 'Use the exact registered name for OpenRegister research.'}</span>
              {jurisdiction === 'GB' && !selectedCandidate && registryListOpen && name.trim().length >= 2 && <motion.div className="cs-registry-dropdown" role="region" aria-label="Companies House search results" initial={reducedMotion ? false : { opacity: 0, y: 5 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: reducedMotion ? 0 : 0.16 }}>
                {registryLoading && <div className="cs-registry-state" role="status"><LoaderCircle size={14} className="spin" /> Searching Companies House…</div>}
                {!registryLoading && registryError && <div className="cs-registry-state error" role="alert">{registryError}</div>}
                {!registryLoading && !registryError && registryCandidates.length === 0 && <div className="cs-registry-state">No matching companies found. Try the full registered name or registration number.</div>}
                <div id="registry-candidate-list" role="listbox" aria-label="Select the registered legal entity">
                  {!registryLoading && !registryError && registryCandidates.map((candidate, index) => <button
                    type="button"
                    role="option"
                    aria-selected={activeCandidateIndex === index}
                    id={`registry-candidate-${index}`}
                    className={`cs-registry-option${activeCandidateIndex === index ? ' active' : ''}`}
                    key={`${candidate.jurisdiction}-${candidate.registration_number}`}
                    onMouseEnter={() => setActiveCandidateIndex(index)}
                    onMouseDown={(event) => event.preventDefault()}
                    onClick={() => chooseCandidate(candidate)}
                  >
                    <span className="cs-registry-option-main"><span><strong>{candidate.official_name}</strong><small>{candidate.jurisdiction} · No. {candidate.registration_number}</small></span><span className={`cs-registry-status ${candidate.company_status?.toLowerCase() === 'active' ? 'active' : ''}`}>{candidate.company_status || 'Status not reported'}</span></span>
                    <span className="cs-registry-option-meta"><span>{candidate.registered_address ? `Registered office · ${candidate.registered_address}` : 'Registered office address not provided by search results'}</span>{candidate.incorporation_date && <small>Incorporated {candidate.incorporation_date}</small>}</span>
                  </button>)}
                </div>
              </motion.div>}
              {selectedCandidate && <div className="cs-registry-selected" aria-live="polite"><span className="cs-registry-selected-mark"><Building2 size={15} /></span><span><strong>Selected legal entity</strong><b>{selectedCandidate.official_name}</b><small>{selectedCandidate.jurisdiction} · No. {selectedCandidate.registration_number} · Status: {selectedCandidate.company_status || 'not reported'}</small><small>{selectedCandidate.registered_address ? `Registered office · ${selectedCandidate.registered_address}` : 'Registered office address not reported'}</small></span><button type="button" className="cs-quiet-button" onClick={() => { setSelectedCandidate(null); setName(''); setAllowProviders(false); setRegistryListOpen(true) }}>Change</button></div>}
            </div>
            <label className="cs-field"><span>Jurisdiction</span><select value={jurisdiction} onChange={(event) => {
              setJurisdiction(event.target.value as 'GB' | 'DE')
              setSelectedCandidate(null)
              setRegistryCandidates([])
              setActiveCandidateIndex(-1)
              setRegistryListOpen(false)
              setAllowProviders(false)
            }} disabled={researching}><option value="GB">United Kingdom · Companies House</option><option value="DE">Germany · OpenRegister</option></select></label>
          </div>
          <div className="cs-confirm-row"><input id="provider-confirm" type="checkbox" checked={allowProviders} onChange={(event) => setAllowProviders(event.target.checked)} disabled={researching || (jurisdiction === 'GB' && !selectedCandidate)} /><label htmlFor="provider-confirm">I authorize Tavily public search (may use a credit) and OpenAI analysis for the selected company.</label></div>
          <button className="cs-primary-button" type="submit" disabled={!allowProviders || researching || name.trim().length < 2 || (jurisdiction === 'GB' && !selectedCandidate)}>{researching ? <><LoaderCircle size={15} className="spin" /> Research in progress</> : <><Sparkles size={15} /> Begin evidence-backed research <ArrowUpRight size={14} /></>}</button>
        </form>
        {researching && <div className="cs-progress" role="status" aria-live="polite"><div className="cs-progress-head"><span><Activity size={15} /> Live backend events</span><button type="button" onClick={() => setGameOpen(true)}>Take a billable break <ArrowUpRight size={12} /></button></div><div className="cs-progress-stages">{['registry', 'public_sources', 'structured_analysis', 'persistence'].map((stage) => {
          const event = progressByStage.get(stage)
          const state = event?.state || 'waiting'
          return <div className={`cs-progress-stage ${state}`} key={stage}><i /> <span>{stageNames[stage]}</span><b>{state === 'waiting' ? 'Waiting for backend' : state === 'running' ? 'In progress' : state === 'completed' ? 'Complete' : 'Failed'}{event?.result_count !== undefined ? ` · ${event.result_count} items` : ''}{event?.finding_count !== undefined ? ` · ${event.finding_count} claims` : ''}</b></div>
        })}</div></div>}
        {researchError && <div className="cs-inline-error" role="alert">{researchError}</div>}
        {summary && <div className="cs-result-summary"><span className="cs-kicker">SAVED RESEARCH SUMMARY</span><p>{summary}</p></div>}
      </section>}

      <section className="cs-company-library" aria-labelledby="company-list-title">
        <div className="cs-section-title"><div><span className="cs-kicker">WORKSPACE RECORDS</span><h2 id="company-list-title">{mode === 'overview' ? 'Saved companies' : 'Company profiles'}</h2></div><label className="cs-list-search"><Search size={14} /><input aria-label="Search saved companies" placeholder="Search saved profiles" value={query} onChange={(event) => setQuery(event.target.value)} /></label></div>
        {listError && <div className="cs-inline-error" role="alert">{listError}</div>}
        {loading ? <div className="cs-loading"><LoaderCircle size={16} className="spin" /> Loading workspace records…</div> : companies.length ? <div className="cs-company-grid">{companies.map((company) => <button className="cs-company-tile" key={company.id} onClick={() => void openProfile(company.id)}>
          <span className="cs-company-tile-icon"><Building2 size={17} /></span><span className="cs-company-jurisdiction">{company.jurisdiction} · {company.status || 'Status not reported'}</span><strong>{company.name}</strong><small>{company.legal_form || 'Legal form unavailable'} · {company.register_id}</small><span className="cs-company-researched"><Clock3 size={12} /> {timeLabel(company.last_researched_at)}</span>
        </button>)}</div> : <div className="cs-empty-state"><div className="cs-empty-emblem"><Building2 size={20} /></div><h3>{query ? 'No matching saved profiles' : 'Your workspace is ready'}</h3><p>{query ? 'Try another name or clear your search.' : 'Research a company to create the first persistent profile. This list only contains records saved in this workspace.'}</p>{mode !== 'overview' && <button className="cs-quiet-button" onClick={onStartResearch}>Start research</button>}</div>}
      </section>

      {profile && <ProfilePanel profile={profile} onClose={() => setProfile(null)} />}

      <footer className="cs-footer"><span>COMPANYSCOPE · OBSIDIAN</span><span>AI findings require qualified human verification.</span></footer>

      {gameOpen && <SnakeEsqModal onClose={() => setGameOpen(false)} />}
    </div>
  )
}

function SnakeEsqModal({ onClose }: { onClose: () => void }) {
  type Cell = { x: number; y: number }
  type Direction = 'up' | 'down' | 'left' | 'right'
  const size = 14
  const [snake, setSnake] = useState<Cell[]>([{ x: 5, y: 7 }, { x: 4, y: 7 }, { x: 3, y: 7 }])
  const [direction, setDirection] = useState<Direction>('right')
  const directionRef = useRef<Direction>('right')
  const [espresso, setEspresso] = useState<Cell>({ x: 9, y: 5 })
  const [partnerEmail, setPartnerEmail] = useState<Cell>({ x: 10, y: 10 })
  const [billables, setBillables] = useState(0)
  const [gameOver, setGameOver] = useState(false)
  const [ticks, setTicks] = useState(0)
  const [jokeIndex, setJokeIndex] = useState(0)
  const reducedMotion = useReducedMotion()
  const dialogRef = useRef<HTMLElement>(null)
  const closeAction = useRef(onClose)
  closeAction.current = onClose

  function turn(next: Direction) {
    const current = directionRef.current
    const reverses = (current === 'up' && next === 'down') || (current === 'down' && next === 'up') || (current === 'left' && next === 'right') || (current === 'right' && next === 'left')
    if (!reverses) {
      directionRef.current = next
      setDirection(next)
    }
  }

  useEffect(() => {
    const previousFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null
    const closeButton = dialogRef.current?.querySelector<HTMLButtonElement>('[data-dialog-close]')
    closeButton?.focus()
    const onKey = (event: KeyboardEvent) => {
      const map: Record<string, Direction> = { ArrowUp: 'up', ArrowDown: 'down', ArrowLeft: 'left', ArrowRight: 'right' }
      if (map[event.key]) { event.preventDefault(); turn(map[event.key]) }
      if (event.key === 'Escape') { event.preventDefault(); closeAction.current() }
      if (event.key === 'Tab' && dialogRef.current) {
        const focusable = [...dialogRef.current.querySelectorAll<HTMLElement>('button:not([disabled]), [href], [tabindex]:not([tabindex="-1"])')]
        const first = focusable[0]
        const last = focusable[focusable.length - 1]
        if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus() }
        else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus() }
      }
    }
    window.addEventListener('keydown', onKey)
    return () => {
      window.removeEventListener('keydown', onKey)
      previousFocus?.focus()
    }
  }, [])

  useEffect(() => {
    if (ticks > 0 && ticks % 18 === 0) {
      setJokeIndex((current) => {
        const choices = legalJokes.map((_joke, index) => index).filter((index) => index !== current)
        return choices[Math.floor(Math.random() * choices.length)]
      })
    }
  }, [ticks])

  useEffect(() => {
    if (gameOver) return
    const timer = window.setInterval(() => {
      setTicks((current) => current + 1)
      setBillables((current) => current + 0.01)
      setSnake((current) => {
        const head = current[0]
        const vector: Record<Direction, Cell> = {
          up: { x: 0, y: -1 }, down: { x: 0, y: 1 }, left: { x: -1, y: 0 }, right: { x: 1, y: 0 },
        }
        const step = vector[directionRef.current]
        const next = { x: head.x + step.x, y: head.y + step.y }
        const ate = next.x === espresso.x && next.y === espresso.y
        const collisionBody = ate ? current : current.slice(0, -1)
        const hitsSelf = collisionBody.some((cell) => cell.x === next.x && cell.y === next.y)
        if (next.x < 0 || next.y < 0 || next.x >= size || next.y >= size || hitsSelf || (next.x === partnerEmail.x && next.y === partnerEmail.y)) {
          setGameOver(true)
          return current
        }
        if (ate) {
          setBillables((value) => value + 0.2)
          let nextEspresso: Cell
          do { nextEspresso = { x: Math.floor(Math.random() * size), y: Math.floor(Math.random() * size) } }
          while (current.some((cell) => cell.x === nextEspresso.x && cell.y === nextEspresso.y) || (nextEspresso.x === partnerEmail.x && nextEspresso.y === partnerEmail.y))
          setEspresso(nextEspresso)
          let nextPartner: Cell
          do { nextPartner = { x: Math.floor(Math.random() * size), y: Math.floor(Math.random() * size) } }
          while (current.some((cell) => cell.x === nextPartner.x && cell.y === nextPartner.y) || (nextPartner.x === nextEspresso.x && nextPartner.y === nextEspresso.y))
          setPartnerEmail(nextPartner)
        }
        return [next, ...current].slice(0, current.length + (ate ? 1 : 0))
      })
    }, reducedMotion ? 200 : 150)
    return () => window.clearInterval(timer)
  }, [espresso, gameOver, partnerEmail, reducedMotion])
  const career = billables >= 8 ? 'Equity Partner' : billables >= 4 ? 'Senior Associate' : billables >= 1 ? 'Associate' : 'Summer Associate'

  return (
    <div className="snake-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose() }}>
      <motion.section ref={dialogRef} className="snake-modal" role="dialog" aria-modal="true" aria-labelledby="snake-title" initial={reducedMotion ? false : { opacity: 0, y: 8, scale: 0.985 }} animate={{ opacity: 1, y: 0, scale: 1 }} transition={{ duration: reducedMotion ? 0 : 0.18 }}>
        <div className="snake-header"><div><span className="cs-kicker">OPTIONAL WAITING ROOM MINI-GAME</span><h2 id="snake-title">SNAKE, ESQ. <em>— The Billable Hour</em></h2></div><button className="cs-quiet-button" data-dialog-close onClick={onClose}>Return to research</button></div>
        <p>Collect espresso. Avoid the partner’s urgent emails. Your research continues in the background.</p>
        <div className="snake-score"><span>Billable hours <strong>{billables.toFixed(1)}</strong></span><span>Career <strong>{career}</strong></span><span>Game days <strong>{ticks}</strong></span></div>
        <div className="snake-board" role="img" aria-label="Snake game board. Use the arrow keys or controls below. Collect espresso and avoid the partner email.">
          {Array.from({ length: size * size }, (_, index) => {
            const cell = { x: index % size, y: Math.floor(index / size) }
            const isHead = snake[0]?.x === cell.x && snake[0]?.y === cell.y
            const isSnake = snake.some((point) => point.x === cell.x && point.y === cell.y)
            const isEspresso = espresso.x === cell.x && espresso.y === cell.y
            const isEmail = partnerEmail.x === cell.x && partnerEmail.y === cell.y
            return <span aria-hidden="true" className={`snake-cell${isSnake ? ' filled' : ''}${isHead ? ' snake-head' : ''}${isEspresso ? ' espresso' : ''}${isEmail ? ' partner-email' : ''}`} key={index}>{isEspresso ? '☕' : isEmail ? '!' : ''}</span>
          })}
        </div>
        <div className="snake-joke" aria-live="polite">{gameOver ? 'The partner found a typo in your time entry. The research continues.' : legalJokes[jokeIndex]}</div>
        <div className="snake-controls"><button onClick={() => turn('left')} aria-label="Turn left">←</button><button onClick={() => turn('up')} aria-label="Turn up">↑</button><button onClick={() => turn('down')} aria-label="Turn down">↓</button><button onClick={() => turn('right')} aria-label="Turn right">→</button></div>
        <small>Keyboard arrows or touch controls · game score is temporary and is not saved. Direction: {direction}.</small>
      </motion.section>
    </div>
  )
}
