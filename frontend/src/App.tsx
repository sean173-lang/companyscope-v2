import { useCallback, useEffect, useState } from 'react'
import { ArrowRight, Building2, Cable, Check, CircleAlert, Menu, Radio, ShieldCheck, X } from 'lucide-react'
import { motion, useReducedMotion } from 'motion/react'
import type { Session } from '@supabase/supabase-js'
import IntegrationCenter from './components/IntegrationCenter'
import { supabase } from './lib/supabase'

type HealthState = 'loading' | 'online' | 'offline'
type DatabaseState = 'loading' | 'connected' | 'unavailable' | 'not_configured' | 'unknown'

const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8011/api/v1').replace(/\/$/, '')

export default function App() {
  const [health, setHealth] = useState<HealthState>('loading')
  const [database, setDatabase] = useState<DatabaseState>('loading')
  const [checkedAt, setCheckedAt] = useState<Date | null>(null)
  const [menuOpen, setMenuOpen] = useState(false)
  const [activePage, setActivePage] = useState<'overview' | 'integrations'>('overview')
  const [session, setSession] = useState<Session | null>(null)
  const reducedMotion = useReducedMotion()

  useEffect(() => {
    if (!supabase) return
    void supabase.auth.getSession().then(({ data }) => setSession(data.session))
    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, nextSession) => setSession(nextSession))
    return () => subscription.unsubscribe()
  }, [])

  const checkHealth = useCallback(async (signal?: AbortSignal) => {
    const controller = new AbortController()
    const abortFromParent = () => controller.abort()
    signal?.addEventListener('abort', abortFromParent, { once: true })
    const timeout = window.setTimeout(() => controller.abort(), 8_000)
    try {
      const response = await fetch(`${apiBaseUrl}/health`, {
        method: 'GET',
        headers: { Accept: 'application/json' },
        cache: 'no-store',
        signal: controller.signal,
      })
      if (!response.ok) throw new Error(`Health request failed (${response.status})`)
      const result: unknown = await response.json()
      if (!result || typeof result !== 'object' || !('status' in result) || result.status !== 'ok') {
        throw new Error('Unexpected health response')
      }
      setHealth('online')
      const reportedDatabase = 'database_status' in result ? result.database_status : undefined
      setDatabase(
        reportedDatabase === 'connected' || reportedDatabase === 'unavailable' || reportedDatabase === 'not_configured'
          ? reportedDatabase
          : 'unknown',
      )
    } catch {
      if (signal?.aborted) return
      setHealth('offline')
      setDatabase('unknown')
    } finally {
      window.clearTimeout(timeout)
      signal?.removeEventListener('abort', abortFromParent)
      if (!signal?.aborted) setCheckedAt(new Date())
    }
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    void checkHealth(controller.signal)
    const interval = window.setInterval(() => void checkHealth(), 30_000)
    return () => {
      controller.abort()
      window.clearInterval(interval)
    }
  }, [checkHealth])

  useEffect(() => {
    if (!menuOpen) return
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setMenuOpen(false)
    }
    window.addEventListener('keydown', closeOnEscape)
    return () => window.removeEventListener('keydown', closeOnEscape)
  }, [menuOpen])

  const refresh = () => {
    setHealth('loading')
    setDatabase('loading')
    void checkHealth()
  }

  const date = new Intl.DateTimeFormat('en-GB', {
    weekday: 'long', day: '2-digit', month: 'long', year: 'numeric',
  }).format(new Date()).toUpperCase()
  const hour = new Date().getHours()
  const greeting = hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening'
  const animation = reducedMotion === false ? { initial: { opacity: 0, y: 8 }, animate: { opacity: 1, y: 0 } } : {}

  return (
    <main className="app-shell" id="overview">
      <aside className={`sidebar${menuOpen ? ' sidebar-open' : ''}`} aria-label="Workspace navigation">
        <a className="brand" href="#overview" onClick={() => setMenuOpen(false)} aria-label="CompanyScope overview">
          <span className="brand-mark" aria-hidden="true"><span /></span>
          <span>company<span className="brand-light">scope</span></span>
        </a>
        <div className="workspace-label">WORKSPACE</div>
        <div className="workspace-picker"><span className="workspace-avatar">W</span><span>Your workspace</span><span className="chevron" aria-hidden="true">⌄</span></div>
        <nav className="nav-list" id="mobile-navigation">
          <a className={`nav-item${activePage === 'overview' ? ' active' : ''}`} href="#overview" aria-current={activePage === 'overview' ? 'page' : undefined} onClick={() => { setActivePage('overview'); setMenuOpen(false) }}><span className="nav-glyph"><Radio size={16} /></span>Overview</a>
          <a className={`nav-item${activePage === 'overview' ? '' : ' active'}`} href="#companies" onClick={() => { setActivePage('overview'); setMenuOpen(false) }}><span className="nav-glyph"><Building2 size={16} /></span>Companies</a>
          <a className={`nav-item${activePage === 'integrations' ? ' active' : ''}`} href="#integrations" aria-current={activePage === 'integrations' ? 'page' : undefined} onClick={(event) => { event.preventDefault(); setActivePage('integrations'); setMenuOpen(false) }}><span className="nav-glyph"><Cable size={16} /></span>Integrations</a>
        </nav>
        <div className="sidebar-bottom">
          <div className="security-note"><ShieldCheck size={15} /><span>Local preview</span></div>
          <div className="profile"><div className="profile-avatar">W</div><div><strong>Your workspace</strong><span>Local preview</span></div></div>
        </div>
      </aside>

      <section className="main-panel">
        <header className="topbar">
          <div className="breadcrumbs"><span>Workspace</span><span className="slash">/</span><strong>{activePage === 'overview' ? 'Overview' : 'Integrations'}</strong></div>
          <div className="top-actions">
            <div className={`connection-pill ${health}`} role="status" aria-live="polite">
              <span className="connection-dot" />
              {health === 'loading' ? 'Connecting' : health === 'online' ? 'API connected' : 'API unavailable'}
            </div>
            <button className="mobile-menu" aria-label={menuOpen ? 'Close navigation' : 'Open navigation'} aria-expanded={menuOpen} aria-controls="mobile-navigation" onClick={() => setMenuOpen((open) => !open)}>
              {menuOpen ? <X size={18} /> : <Menu size={18} />}
            </button>
          </div>
        </header>

        {activePage === 'overview' ? <div className="content">
          <motion.div className="welcome-row" {...animation} transition={reducedMotion === false ? { duration: 0.35 } : undefined}>
            <div>
              <div className="eyebrow"><span className="live-dot" />{date}</div>
              <h1>{greeting}<span className="period">.</span></h1>
              <p className="subtitle">A clearer view of the companies that matter.</p>
            </div>
            <span className="workspace-tag"><span /> LOCAL PREVIEW</span>
          </motion.div>

          <motion.section className="welcome-card" {...animation} transition={reducedMotion === false ? { delay: 0.06, duration: 0.4 } : undefined} aria-labelledby="welcome-title">
            <div className="welcome-card-copy">
              <span className="section-kicker">CORPORATE INTELLIGENCE</span>
              <h2 id="welcome-title">Know what changed.<br /><em>Understand why it matters.</em></h2>
              <p>CompanyScope brings evidence-backed company research and ongoing monitoring into one considered workspace.</p>
            </div>
            <div className="orbit-art" aria-hidden="true"><div className="orbit orbit-one" /><div className="orbit orbit-two" /><div className="orbit-core"><span className="brand-mark"><span /></span></div><i className="orbit-point point-one" /><i className="orbit-point point-two" /><i className="orbit-point point-three" /></div>
            <div className="welcome-card-bottom"><span><ShieldCheck size={14} /> Evidence-first by design</span></div>
          </motion.section>

          <section className="company-section" id="companies" aria-labelledby="companies-title">
            <div className="section-heading"><div><div className="section-kicker">YOUR PORTFOLIO</div><h2 id="companies-title">Companies</h2></div><span className="count-label">No companies yet</span></div>
            <div className="empty-state">
              <div className="empty-icon"><Building2 size={20} strokeWidth={1.5} /></div>
              <h3>Your portfolio starts here</h3>
              <p>Companies you choose to research and monitor will appear here, with source-backed profiles and a clear history of changes.</p>
              <span className="empty-foot"><Check size={13} /> No sample data in this workspace</span>
            </div>
          </section>

          <section className={`api-status-card ${health}`} aria-labelledby="api-status-title">
            <div className="api-status-icon">{health === 'online' ? <Check size={16} /> : health === 'offline' ? <CircleAlert size={16} /> : <Radio size={16} />}</div>
            <div className="api-status-copy">
              <strong id="api-status-title">System status</strong>
              <div className="service-statuses" role="status" aria-live="polite">
                <span><i className={`service-dot ${health}`} />Backend API <b>{health === 'online' ? 'Connected' : health === 'offline' ? 'Unavailable' : 'Connecting'}</b></span>
                <span><i className={`service-dot ${database}`} />Database <b>{database === 'not_configured' ? 'Not configured' : database === 'connected' ? 'Connected' : database === 'unavailable' ? 'Unavailable' : database === 'unknown' ? 'Unknown' : 'Checking'}</b></span>
              </div>
              <span>{health === 'online' ? 'Status comes from the live health endpoint.' : health === 'offline' ? 'Check that the backend is running, then try again.' : 'Checking the live health endpoint.'}{checkedAt ? ` Last checked ${checkedAt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}.` : ''}</span>
            </div>
            {health === 'offline' && <button className="retry-button" onClick={refresh}>Retry <ArrowRight size={13} /></button>}
          </section>

          <footer>COMPANYSCOPE <span>·</span> CORPORATE INTELLIGENCE <span className="footer-right">{health === 'online' ? 'Connected to API' : health === 'offline' ? 'Waiting for API' : 'Checking connection'} <i className={health} /></span></footer>
        </div> : <IntegrationCenter session={session} supabaseClient={supabase} />}
      </section>
      <button className="mobile-scrim" aria-label="Close navigation" tabIndex={menuOpen ? 0 : -1} onClick={() => setMenuOpen(false)} />
    </main>
  )
}
