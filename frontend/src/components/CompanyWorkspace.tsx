import { useCallback, useEffect, useState, type FormEvent, type KeyboardEvent as ReactKeyboardEvent } from 'react'
import { Activity, ArrowUpRight, Building2, Clock3, LoaderCircle, Search, ShieldAlert, Sparkles } from 'lucide-react'
import { motion, useReducedMotion } from 'motion/react'
import { getCompanies, getCompany, getRegistryCandidates, streamResearch, type CompanyListItem, type CompanyProfile, type RegistryCandidate, type ResearchProgress } from '../lib/company'
import { ProfilePanel } from './CompanyProfileTabs'


type Props = { token: string; workspaceId: string; mode: 'overview' | 'companies'; onStartResearch?: () => void; onOpenGame: () => void }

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

export { ProfilePanel } from './CompanyProfileTabs'

export default function CompanyWorkspace({ token, workspaceId, mode, onStartResearch, onOpenGame }: Props) {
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
  const [reportNotice, setReportNotice] = useState('')
  const [profile, setProfile] = useState<CompanyProfile | null>(null)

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
        {researching && <div className="cs-progress" role="status" aria-live="polite"><div className="cs-progress-head"><span><Activity size={15} /> Live backend events</span><button type="button" onClick={onOpenGame}>Take a billable break <ArrowUpRight size={12} /></button></div><div className="cs-progress-stages">{['registry', 'public_sources', 'structured_analysis', 'persistence'].map((stage) => {
          const event = progressByStage.get(stage)
          const state = event?.state || 'waiting'
          return <div className={`cs-progress-stage ${state}`} key={stage}><i /> <span>{stageNames[stage]}</span><b>{state === 'waiting' ? 'Waiting for backend' : state === 'running' ? 'In progress' : state === 'completed_with_fallback' ? 'AI unavailable · registry-only fallback' : state === 'completed' ? 'Complete' : 'Failed'}{event?.result_count !== undefined ? ` · ${event.result_count} items` : ''}{event?.finding_count !== undefined ? ` · ${event.finding_count} claims` : ''}</b></div>
        })}</div></div>}
        {researchError && <div className="cs-inline-error" role="alert">{researchError}</div>}
        {summary && <div className="cs-result-summary" role="status" aria-live="polite"><span className="cs-kicker">{reportNotice || 'SAVED RESEARCH SUMMARY'}</span><p>{summary}</p></div>}
      </section>}

      <section className="cs-company-library" aria-labelledby="company-list-title">
        <div className="cs-section-title"><div><span className="cs-kicker">WORKSPACE RECORDS</span><h2 id="company-list-title">{mode === 'overview' ? 'Saved companies' : 'Company profiles'}</h2></div><label className="cs-list-search"><Search size={14} /><input aria-label="Search saved companies" placeholder="Search saved profiles" value={query} onChange={(event) => setQuery(event.target.value)} /></label></div>
        {listError && <div className="cs-inline-error" role="alert">{listError}</div>}
        {loading ? <div className="cs-loading"><LoaderCircle size={16} className="spin" /> Loading workspace records…</div> : companies.length ? <div className="cs-company-grid">{companies.map((company) => <button className="cs-company-tile" key={company.id} onClick={() => void openProfile(company.id)}>
          <span className="cs-company-tile-icon"><Building2 size={17} /></span><span className="cs-company-jurisdiction">{company.jurisdiction} · {company.status || 'Status not reported'}</span><strong>{company.name}</strong><small>{company.legal_form || 'Legal form unavailable'} · {company.register_id}</small><span className="cs-company-researched"><Clock3 size={12} /> {timeLabel(company.last_researched_at)}</span>
        </button>)}</div> : <div className="cs-empty-state"><div className="cs-empty-emblem"><Building2 size={20} /></div><h3>{query ? 'No matching saved profiles' : 'Your workspace is ready'}</h3><p>{query ? 'Try another name or clear your search.' : 'Research a company to create the first persistent profile. This list only contains records saved in this workspace.'}</p>{mode !== 'overview' && <button className="cs-quiet-button" onClick={onStartResearch}>Start research</button>}</div>}
      </section>

      {profile && <ProfilePanel profile={profile} onClose={() => setProfile(null)} token={token} workspaceId={workspaceId} />}

      {reportNotice && <div className="cs-report-toast" role="status" aria-live="polite"><Sparkles size={14} /> {reportNotice}</div>}

      <footer className="cs-footer"><span>COMPANYSCOPE · OBSIDIAN</span><span>AI findings require qualified human verification.</span></footer>

    </div>
  )
}
