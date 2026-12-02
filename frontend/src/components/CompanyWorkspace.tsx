import { useCallback, useEffect, useRef, useState, type FormEvent, type KeyboardEvent as ReactKeyboardEvent } from 'react'
import { Activity, Building2, Clock3, LoaderCircle, Search, Sparkles } from 'lucide-react'
import { AnimatePresence, motion, useReducedMotion } from 'motion/react'
import { companyInitials, getCompanies, getCompany, getRegistryCandidates, streamResearch, type CompanyListItem, type CompanyProfile, type RegistryCandidate, type ResearchProgress } from '../lib/company'
import { ProfilePanel } from './CompanyProfileTabs'
import { ExtravaganzaIcon } from './ExtravaganzaIconSprite'
import { IntelligenceLens } from './IntelligenceLens'


type WorkspacePage = 'overview' | 'companies' | 'usage' | 'integrations'
type Props = { token: string; workspaceId: string; mode: 'overview' | 'companies'; onStartResearch?: () => void; onOpenGame: () => void; onProfileVisibilityChange?: (open: boolean) => void; onNavigate?: (page: WorkspacePage) => void }

const stageNames: Record<string, string> = {
  registry: 'Corporate registry',
  public_sources: 'Public evidence search',
  structured_analysis: 'Structured analysis',
  persistence: 'Workspace persistence',
}

function timeLabel(value: string | null) {
  if (!value) return 'Not researched yet'
  return new Intl.DateTimeFormat('en-GB', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value))
}

function dateLabel(value: string | null) {
  if (!value) return 'Not captured'
  return new Intl.DateTimeFormat('en-GB', { day: '2-digit', month: 'short', year: 'numeric' }).format(new Date(value))
}

type PaletteProps = {
  open: boolean
  query: string
  companies: CompanyListItem[]
  onQueryChange: (value: string) => void
  onClose: () => void
  onOpenCompany: (companyId: string) => void
  onNavigate?: (page: WorkspacePage) => void
}

function DossierCommandPalette({ open, query, companies, onQueryChange, onClose, onOpenCompany, onNavigate }: PaletteProps) {
  const inputRef = useRef<HTMLInputElement>(null)
  useEffect(() => { if (open) window.requestAnimationFrame(() => inputRef.current?.focus()) }, [open])
  const routes: { page: WorkspacePage; label: string }[] = [
    { page: 'overview', label: 'Overview' },
    { page: 'companies', label: 'Companies' },
    { page: 'usage', label: 'Usage & costs' },
    { page: 'integrations', label: 'Integrations' },
  ]
  const term = query.trim().toLowerCase()
  const matchingRoutes = routes.filter((route) => route.label.toLowerCase().includes(term))
  const matchingCompanies = companies.filter((company) => !term || company.name.toLowerCase().includes(term) || company.register_id.toLowerCase().includes(term))
  function trapFocus(event: ReactKeyboardEvent<HTMLElement>) {
    if (event.key !== 'Tab') return
    const focusable = [...event.currentTarget.querySelectorAll<HTMLElement>('button:not(:disabled),input:not(:disabled)')]
    if (!focusable.length) return
    const first = focusable[0]
    const last = focusable.at(-1)
    if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus() }
    else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus() }
  }
  return <div className={`modalback${open ? ' open' : ''}`} aria-hidden={!open} onMouseDown={(event) => { if (event.target === event.currentTarget) onClose() }}>
    <section className="modal" role="dialog" aria-modal="true" aria-label="Quick find in CompanyScope" onKeyDown={trapFocus}>
      <div className="modal-top"><span className="kicker" style={{ margin: 0 }}>COMPANYSCOPE / QUICK FIND</span><button className="close" type="button" onClick={onClose} aria-label="Close quick find"><ExtravaganzaIcon name="icon-close" /></button></div>
      <h2>Find a saved dossier.</h2>
      <input ref={inputRef} value={query} onChange={(event) => onQueryChange(event.target.value)} placeholder="Type a name or number…" aria-label="Find company or page" />
      <div className="palette-list" aria-label="Matching pages and saved companies">
        {matchingRoutes.map((route) => <button type="button" key={route.page} onClick={() => { onClose(); onNavigate?.(route.page) }}>{route.label}<small>Open page</small></button>)}
        {matchingCompanies.map((company) => <button type="button" key={company.id} onClick={() => onOpenCompany(company.id)}>{company.name}<small>{company.register_id}</small></button>)}
        {!matchingRoutes.length && !matchingCompanies.length && <p>No matching pages or saved dossiers.</p>}
      </div>
    </section>
  </div>
}

export { ProfilePanel } from './CompanyProfileTabs'

export default function CompanyWorkspace({ token, workspaceId, mode, onStartResearch, onOpenGame, onProfileVisibilityChange, onNavigate }: Props) {
  const reducedMotion = useReducedMotion()
  const [companies, setCompanies] = useState<CompanyListItem[]>([])
  const [loading, setLoading] = useState(true)
  const [listError, setListError] = useState('')
  const [query, setQuery] = useState('')
  const [archiveFilter, setArchiveFilter] = useState('')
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
  const [reportNotice, setReportNotice] = useState('')
  const [profile, setProfile] = useState<CompanyProfile | null>(null)
  const [selectedDossierId, setSelectedDossierId] = useState<string | null>(null)
  const [commandOpen, setCommandOpen] = useState(false)
  const [commandQuery, setCommandQuery] = useState('')
  const companySearchRef = useRef<HTMLInputElement>(null)
  const paletteInputRef = useRef<HTMLInputElement>(null)

  const startResearchFromProfile = useCallback(() => {
    setProfile(null)
    onProfileVisibilityChange?.(false)
    if (mode === 'companies') {
      onStartResearch?.()
      return
    }
    window.requestAnimationFrame(() => companySearchRef.current?.focus())
  }, [mode, onProfileVisibilityChange, onStartResearch])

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
    if (!selectedDossierId || !companies.some((company) => company.id === selectedDossierId)) {
      setSelectedDossierId(companies[0]?.id ?? null)
    }
  }, [companies, selectedDossierId])

  useEffect(() => {
    const showPalette = () => { setCommandQuery(''); setCommandOpen(true) }
    const handleShortcut = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault()
        showPalette()
      } else if (event.key === 'Escape') {
        setCommandOpen(false)
      }
    }
    window.addEventListener('companyscope:command', showPalette)
    document.addEventListener('keydown', handleShortcut)
    return () => {
      window.removeEventListener('companyscope:command', showPalette)
      document.removeEventListener('keydown', handleShortcut)
    }
  }, [])

  useEffect(() => {
    if (commandOpen) window.requestAnimationFrame(() => paletteInputRef.current?.focus())
  }, [commandOpen])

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
      onProfileVisibilityChange?.(true)
      window.scrollTo({ top: 0, behavior: reducedMotion ? 'auto' : 'smooth' })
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
    if (jurisdiction !== 'GB' || !allowProviders || researching || !selectedCandidate) return
    setResearching(true)
    setProgress([])
    setResearchError('')
    setProfile(null)
    try {
      const result = await streamResearch(token, workspaceId, {
        company_name: selectedCandidate?.official_name || name.trim(),
        company_number: selectedCandidate?.registration_number,
        jurisdiction,
        confirm_external_request: true,
      }, (next) => setProgress((items) => [...items, next]))
      setReportNotice(
        result.intelligence.analysis_mode === 'registry_only_fallback'
          ? 'Registry-only fallback · AI analysis unavailable'
          : 'Your research report is ready.',
      )
      await refreshCompanies()
      await openProfile(result.company_id)
    } catch (error) {
      setResearchError(error instanceof Error ? error.message : 'Research could not be completed.')
    } finally {
      setResearching(false)
    }
  }

  const progressByStage = new Map(progress.map((item) => [item.stage, item]))
  const completedStageCount = progress.filter((item) => item.state === 'completed' || item.state === 'completed_with_fallback').length
  const statusRecords = companies.filter((company) => Boolean(company.status))
  const activeStatusCount = statusRecords.filter((company) => company.status?.toLowerCase() === 'active').length
  const latestSnapshotAt = companies.reduce<string | null>((latest, company) => {
    if (!company.latest_snapshot_at) return latest
    return !latest || new Date(company.latest_snapshot_at).getTime() > new Date(latest).getTime()
      ? company.latest_snapshot_at
      : latest
  }, null)
  const authorizationVisible = jurisdiction === 'GB' && Boolean(selectedCandidate)
  const orderedDossiers = [...companies].sort((a, b) => {
    const timeA = Date.parse(a.last_researched_at || a.latest_snapshot_at || '') || 0
    const timeB = Date.parse(b.last_researched_at || b.latest_snapshot_at || '') || 0
    return timeB - timeA
  })
  const filteredDossiers = orderedDossiers.filter((company) => {
    const search = archiveFilter.trim().toLowerCase()
    return !search || company.name.toLowerCase().includes(search) || company.register_id.toLowerCase().includes(search)
  })
  const selectedDossier = companies.find((company) => company.id === selectedDossierId) ?? null

  function chooseDossier(companyId: string, open = false) {
    setSelectedDossierId(companyId)
    if (open) void openProfile(companyId)
  }

  function handleDashboardSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (jurisdiction !== 'GB') return
    if (jurisdiction === 'GB' && !selectedCandidate) {
      setRegistryListOpen(true)
      companySearchRef.current?.focus()
      return
    }
    void submitResearch(event)
  }

  function closePalette() {
    setCommandOpen(false)
    setCommandQuery('')
  }

  if (mode === 'overview') {
    const jurisdictionName = jurisdiction === 'GB' ? 'United Kingdom' : 'Germany'
    const selectedForResearch = jurisdiction === 'GB' ? Boolean(selectedCandidate) : name.trim().length >= 2
    const tilePalette = [
      ['#312449', '#dfc4ff'], ['#2d2545', '#c9bcff'], ['#332249', '#d5b9ff'], ['#30243f', '#d9c7ef'], ['#2d2b4a', '#cbd1ff'],
    ]
    return <div className="xg-dashboard">
      {profile ? <ProfilePanel key={profile.id} profile={profile} onClose={() => { setProfile(null); onProfileVisibilityChange?.(false) }} onStartResearch={startResearchFromProfile} token={token} workspaceId={workspaceId} /> : <div className="content xg-content">
        <div className="preline"><span><b>01</b> / Corporate intelligence workspace</span><span className="date">{new Intl.DateTimeFormat('en-GB', { day: '2-digit', month: 'short', year: 'numeric' }).format(new Date()).toUpperCase()}</span></div>
        <section className="hero entrance" aria-label="Company research">
          <div className="hero-content">
            <div className="kicker"><i /> Evidence-led research</div>
            <h1>See beyond <span>the register.</span></h1>
            <p>Find the right legal entity. Explore its corporate intelligence, backed by traceable evidence.</p>
            <form className="search-wrap" onSubmit={handleDashboardSearch}>
              <div className="searchline">
                <ExtravaganzaIcon name="icon-search" className="icon" />
                <input
                  ref={companySearchRef}
                  id="company-query"
                  role={jurisdiction === 'GB' ? 'combobox' : undefined}
                  aria-label="Company name or registration number"
                  aria-autocomplete={jurisdiction === 'GB' ? 'list' : undefined}
                  aria-expanded={jurisdiction === 'GB' ? registryListOpen && !selectedCandidate && name.trim().length >= 2 : undefined}
                  aria-controls={jurisdiction === 'GB' ? 'registry-candidate-list' : undefined}
                  aria-activedescendant={activeCandidateIndex >= 0 ? `registry-candidate-${activeCandidateIndex}` : undefined}
                  autoComplete="organization"
                  placeholder={jurisdiction === 'GB' ? 'Company name or registration number' : 'Company search unavailable for Germany'}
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
                  disabled={researching || jurisdiction === 'DE'}
                  required
                  minLength={2}
                  maxLength={200}
                />
                {registryLoading && jurisdiction === 'GB' && <LoaderCircle size={15} className="spin" aria-label="Searching Companies House" />}
                <button type="submit" disabled={researching || jurisdiction === 'DE' || (selectedForResearch && !allowProviders)}>
                  {researching ? 'Researching' : jurisdiction === 'DE' ? 'Coming soon' : selectedForResearch ? 'Begin research' : 'Find company'}
                  <ExtravaganzaIcon name="arrow" />
                </button>
              </div>
              {jurisdiction === 'GB' && !selectedCandidate && registryListOpen && name.trim().length >= 2 && <div className={`results${registryListOpen ? ' open' : ''}`} role="region" aria-label="Companies House search results" onBlur={(event) => {
                if (!event.currentTarget.contains(event.relatedTarget as Node | null)) setRegistryListOpen(false)
              }}>
                {registryLoading && <p role="status">Searching Companies House…</p>}
                {!registryLoading && registryError && <p role="alert">{registryError}</p>}
                {!registryLoading && !registryError && registryCandidates.length === 0 && <p>No exact company matches. Check the legal name or registration number.</p>}
                <div id="registry-candidate-list" role="listbox" aria-label="Select the registered legal entity">
                  {registryCandidates.map((candidate, index) => <button key={`${candidate.jurisdiction}-${candidate.registration_number}`} type="button" role="option" aria-selected={activeCandidateIndex === index} id={`registry-candidate-${index}`} onMouseEnter={() => setActiveCandidateIndex(index)} onMouseDown={(event) => event.preventDefault()} onClick={() => chooseCandidate(candidate)}>
                    <span>{candidate.official_name}<small>{candidate.jurisdiction} · {candidate.registration_number}</small></span><small>{candidate.company_status || 'Status not reported'}</small>
                  </button>)}
                </div>
              </div>}
              <div className="searchmeta">
                <label className="gb"><b>{jurisdiction}</b><select aria-label="Research jurisdiction" value={jurisdiction} disabled={researching} onChange={(event) => {
                  const nextJurisdiction = event.target.value as 'GB' | 'DE'
                  setJurisdiction(nextJurisdiction)
                  setSelectedCandidate(null)
                  setRegistryCandidates([])
                  setRegistryLoading(false)
                  setRegistryError('')
                  setResearchError('')
                  setActiveCandidateIndex(-1)
                  setRegistryListOpen(false)
                  setAllowProviders(false)
                }}><option value="GB">United Kingdom · Companies House</option><option value="DE">Germany · OpenRegister · Coming soon</option></select>{jurisdiction === 'DE' && <i className="xg-jurisdiction-badge">Coming soon</i>}</label>
                {selectedCandidate ? <span><b>{selectedCandidate.official_name}</b> · No. {selectedCandidate.registration_number}</span> : <span>{jurisdiction === 'GB' ? 'Companies House · confirm entity before research' : 'OpenRegister integration planned for an upcoming release'}</span>}
              </div>
              {jurisdiction === 'DE' && <div className="xg-coming-soon" role="status" aria-live="polite"><Sparkles size={16} /><div><strong>German Corporate Intelligence — Coming Soon</strong><p>OpenRegister integration is planned for an upcoming release. CompanyScope currently supports UK corporate intelligence through Companies House.</p></div></div>}
              {authorizationVisible && <div className="xg-authorization">
                <label><input type="checkbox" checked={allowProviders} onChange={(event) => setAllowProviders(event.target.checked)} disabled={researching} /><span><b>Authorize external research</b><small>Uses configured registry, public-search and AI providers for this company.</small></span></label>
                {selectedCandidate && <button className="xg-change-entity" type="button" onClick={() => { setSelectedCandidate(null); setName(''); setAllowProviders(false); setRegistryListOpen(true); companySearchRef.current?.focus() }}>Change entity</button>}
              </div>}
            </form>
            {researchError && <div className="cs-inline-error" role="alert">{researchError}</div>}
            {listError && <div className="cs-inline-error" role="alert">{listError}</div>}
          </div>
          <IntelligenceLens savedCount={companies.length} />
        </section>

        <AnimatePresence initial={false}>{researching && <motion.section className="cs-progress" role="status" aria-live="polite" initial={reducedMotion ? false : { opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }} exit={reducedMotion ? undefined : { opacity: 0, height: 0 }}><div className="cs-progress-head"><span><Activity size={15} /> Research progress</span><span className="cs-progress-count">{completedStageCount} of 4 complete</span><button type="button" onClick={onOpenGame}>Take a recess</button></div><div className="cs-progress-stages">{['registry', 'public_sources', 'structured_analysis', 'persistence'].map((stage) => {
          const event = progressByStage.get(stage)
          const state = event?.state || 'waiting'
          return <div className={`cs-progress-stage ${state}`} key={stage}><i /><span>{stageNames[stage]}</span><b>{state === 'waiting' ? 'Waiting for backend' : state === 'running' ? 'In progress' : state === 'completed_with_fallback' ? 'Registry-only fallback' : state === 'completed' ? 'Complete' : 'Failed'}</b></div>
        })}</div></motion.section>}</AnimatePresence>

        <section className="metrics entrance" aria-label="Saved workspace summary">
          <div className="metric"><div className="micon"><ExtravaganzaIcon name="folder" /></div><div><strong>{loading ? '…' : String(companies.length).padStart(2, '0')}</strong><small>Saved companies</small></div><span className="trend">WORKSPACE</span></div>
          <div className="metric"><div className="micon is-status"><ExtravaganzaIcon name="check" /></div><div><strong>{statusRecords.length ? `${activeStatusCount} of ${statusRecords.length}` : '—'}</strong><small>Reported active</small></div><span className="trend">STATUS DATA</span></div>
          <div className="metric"><div className="micon is-snapshot"><ExtravaganzaIcon name="clock" /></div><div><strong>{loading ? '…' : latestSnapshotAt ? new Intl.DateTimeFormat('en-GB', { day: '2-digit', month: 'short' }).format(new Date(latestSnapshotAt)) : '—'}</strong><small>{latestSnapshotAt ? 'Latest saved snapshot' : 'No saved snapshot date'}</small></div><span className="trend">{latestSnapshotAt ? new Intl.DateTimeFormat('en-GB', { year: 'numeric' }).format(new Date(latestSnapshotAt)) : 'ARCHIVE'}</span></div>
        </section>

        <div className="lower entrance">
          <section id="archive" aria-labelledby="recent-dossiers-title">
            <div className="section-head"><div><h2 id="recent-dossiers-title">Recent dossiers</h2><p>Pick up your research where you left off.</p></div><label className="filter"><ExtravaganzaIcon name="icon-search" /><input value={archiveFilter} onChange={(event) => setArchiveFilter(event.target.value)} aria-label="Filter saved dossiers" placeholder="Filter archive" /></label></div>
            {loading ? <div className="empty" role="status">Loading saved dossiers…</div> : listError ? <div className="empty" role="alert">{listError}</div> : <div className="table">
              <div className="th"><span>Legal entity</span><span className="reg">Register no.</span><span>Status</span><span className="stamp">Last saved</span><span /></div>
              <div>{filteredDossiers.map((company, index) => {
                const palette = tilePalette[index % tilePalette.length]
                const active = company.status?.toLowerCase() === 'active'
                const capturedDate = company.latest_snapshot_at || company.last_researched_at
                return <button type="button" key={company.id} className={`dossier${selectedDossierId === company.id ? ' selected' : ''}`} aria-label={`Select ${company.name}`} aria-pressed={selectedDossierId === company.id} onClick={() => chooseDossier(company.id)}>
                  <span className="co"><span className="mono" style={{ '--tile': palette[0], '--fg': palette[1] } as React.CSSProperties}>{companyInitials(company.name)}</span><span className="name"><strong title={company.name}>{company.name}</strong><small>{company.jurisdiction} · {company.legal_form || 'Legal form not reported'}</small></span></span>
                  <span className="reg">{company.register_id}</span>
                  <span className={`status${active ? '' : ' status-other'}`}>{active && <i />} {company.status || 'Not reported'}</span>
                  <span className="stamp">{capturedDate ? new Intl.DateTimeFormat('en-GB', { day: '2-digit', month: 'short' }).format(new Date(capturedDate)) : '—'}<small>{capturedDate ? 'Saved capture' : 'Not captured'}</small></span>
                  <ExtravaganzaIcon name="arrow" className="arr icon" />
                </button>
              })}{!filteredDossiers.length && <div className="empty">{archiveFilter ? 'No saved dossiers match your filter.' : 'No saved dossiers yet. Search for a company to begin.'}</div>}</div>
            </div>}
          </section>

          <aside className="inspector" aria-labelledby="selected-dossier-title">
            <div className="inspector-head"><h2 id="selected-dossier-title">Selected dossier</h2><span>{selectedDossier ? 'SAVED PROFILE' : 'NO SELECTION'}</span></div>
            {selectedDossier ? <div className="focus-card">
              <div className="focus-kicker"><span className="dot" /> SAVED PROFILE</div>
              <div className="focus-name"><span className="mono" style={{ '--tile': tilePalette[0][0], '--fg': tilePalette[0][1] } as React.CSSProperties}>{companyInitials(selectedDossier.name)}</span><div><h3>{selectedDossier.name}</h3><small>{selectedDossier.register_id} · {selectedDossier.legal_form || 'Legal form not reported'}</small></div></div>
              <dl className="facts"><div><dt>Jurisdiction</dt><dd>{selectedDossier.jurisdiction === 'GB' ? 'United Kingdom' : selectedDossier.jurisdiction}</dd></div><div><dt>Register status</dt><dd className={selectedDossier.status?.toLowerCase() === 'active' ? 'xg-status-active' : ''}>{selectedDossier.status || 'Not reported'}</dd></div><div><dt>Last saved</dt><dd>{dateLabel(selectedDossier.latest_snapshot_at || selectedDossier.last_researched_at)}</dd></div></dl>
              <button type="button" className="openbtn" onClick={() => void openProfile(selectedDossier.id)}>Open dossier <ExtravaganzaIcon name="arrow" /></button>
              <p className="smallnote">Saved register status, not a live check or legal conclusion.</p>
            </div> : <div className="focus-card"><p className="smallnote">Select a saved company to inspect its captured identity and research date.</p></div>}
          </aside>
        </div>
        <footer className="footer"><span><ExtravaganzaIcon name="shield" />Evidence supports decisions. Human review remains essential.</span><span>{jurisdictionName} corporate registry and saved workspace information</span></footer>
      </div>}
      <DossierCommandPalette open={commandOpen} query={commandQuery} companies={orderedDossiers} onQueryChange={setCommandQuery} onClose={closePalette} onOpenCompany={(companyId) => { closePalette(); chooseDossier(companyId, true) }} onNavigate={onNavigate} />
      {reportNotice && <div className="cs-report-toast" role="status" aria-live="polite"><Sparkles size={14} /> {reportNotice}</div>}
    </div>
  }

  return (
    <motion.div className="cs-workspace content" layout>
      <motion.section className="cs-company-library extravaganza-library" hidden={Boolean(profile)} aria-labelledby="company-list-title" layout>
        <div className="cs-library-heading"><div><span className="cs-kicker"><span className="cs-kicker-dot" /> WORKSPACE RECORDS</span><h1 id="company-list-title">Company dossiers</h1><p>Saved corporate intelligence in this workspace.</p></div><label className="cs-list-search"><Search size={14} /><input aria-label="Search saved companies" placeholder="Search dossiers" value={query} onChange={(event) => setQuery(event.target.value)} /></label></div>
        {listError && <div className="cs-inline-error" role="alert">{listError}</div>}
        <AnimatePresence mode="wait" initial={false}>{loading ? <motion.div key="loading" className="cs-loading" initial={reducedMotion ? false : { opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}><LoaderCircle size={16} className="spin" /> Loading workspace records…</motion.div> : companies.length ? <motion.div key="company-list" layout className="cs-library-table-wrap"><div className="cs-library-table" aria-label="Saved company dossiers"><div className="cs-library-row cs-library-head"><span>Company</span><span>Registration</span><span>Status</span><span>Last researched</span><span aria-hidden="true" /></div>{companies.map((company, index) => <motion.button layout type="button" className="cs-library-row" key={company.id} aria-label={`Open ${company.name} dossier`} onClick={() => void openProfile(company.id)} initial={reducedMotion ? false : { opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} whileHover={reducedMotion ? undefined : { x: 3 }} whileTap={reducedMotion ? undefined : { scale: .998 }} transition={{ duration: reducedMotion ? 0 : .2, delay: reducedMotion ? 0 : Math.min(index * .02, .12), layout: { duration: .2 } }}>
          <span className="cs-library-company"><i>{companyInitials(company.name)}</i><b>{company.name}</b></span><span className="cs-library-registration">{company.jurisdiction} · {company.register_id}</span><span className={`cs-library-status${company.status?.toLowerCase() === 'active' ? ' is-active' : ''}`}>{company.status || 'Not reported'}</span><span className="cs-library-date"><Clock3 size={13} />{timeLabel(company.last_researched_at)}</span><span className="cs-library-open" aria-hidden="true">↗</span>
        </motion.button>)}</div></motion.div> : <motion.div key="empty" className="cs-empty-state" initial={reducedMotion ? false : { opacity: 0, y: 5 }} animate={{ opacity: 1, y: 0 }}><div className="cs-empty-emblem"><Building2 size={20} /></div><h3>{query ? 'No matching saved profiles' : 'Your workspace is ready'}</h3><p>{query ? 'Try another name or clear your search.' : 'Research a company to create the first persistent profile. This list only contains records saved in this workspace.'}</p>{onStartResearch && <button className="cs-quiet-button" onClick={onStartResearch}>Start research</button>}</motion.div>}</AnimatePresence>
      </motion.section>
      <AnimatePresence mode="wait" initial={false}>{profile && <ProfilePanel key={profile.id} profile={profile} onClose={() => { setProfile(null); onProfileVisibilityChange?.(false) }} onStartResearch={startResearchFromProfile} token={token} workspaceId={workspaceId} />}</AnimatePresence>
      {reportNotice && <div className="cs-report-toast" role="status" aria-live="polite"><Sparkles size={14} /> {reportNotice}</div>}
      <DossierCommandPalette open={commandOpen} query={commandQuery} companies={orderedDossiers} onQueryChange={setCommandQuery} onClose={closePalette} onOpenCompany={(companyId) => { closePalette(); void openProfile(companyId) }} onNavigate={onNavigate} />
      <footer className="cs-footer"><span>COMPANYSCOPE · OBSIDIAN</span><span>AI findings require qualified human verification.</span></footer>
    </motion.div>
  )
}
