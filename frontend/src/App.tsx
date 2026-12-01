import { lazy, Suspense, useCallback, useEffect, useState, type FormEvent } from 'react'
import { ArrowRight, Building2, CircleAlert, LoaderCircle, LogOut, Menu, ShieldCheck, X } from 'lucide-react'
import { AnimatePresence, motion, useReducedMotion } from 'motion/react'
import type { Session } from '@supabase/supabase-js'
import { getWorkspaces, type WorkspaceOption } from './lib/integrations'
import { supabase } from './lib/supabase'
import SnakeEsqModal from './components/SnakeEsqModal'
import { ExtravaganzaIcon, ExtravaganzaIconSprite } from './components/ExtravaganzaIconSprite'

const CompanyWorkspace = lazy(() => import('./components/CompanyWorkspace'))
const IntegrationCenter = lazy(() => import('./components/IntegrationCenter'))
const UsageDashboard = lazy(() => import('./components/UsageDashboard'))

type HealthState = 'loading' | 'online' | 'offline'
type Page = 'overview' | 'companies' | 'usage' | 'integrations'

const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8011/api/v1').replace(/\/$/, '')

function SignInGate({ client }: { client: typeof supabase }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const reducedMotion = useReducedMotion()

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!client || busy) return
    setBusy(true)
    setMessage('')
    const { error } = await client.auth.signInWithPassword({ email: email.trim(), password })
    setPassword('')
    setBusy(false)
    if (error) setMessage('Sign-in was unsuccessful. Check your details and try again.')
  }

  return <main className="auth-screen"><motion.section className="auth-card" initial={reducedMotion === false ? { opacity: 0, y: 12 } : false} animate={{ opacity: 1, y: 0 }}>
    <div className="auth-brand"><span className="brand-mark"><span /></span>company<span>scope</span></div>
    <span className="cs-kicker"><span className="cs-kicker-dot" /> PRIVATE WORKSPACE ACCESS</span>
    <h1>Corporate intelligence,<br /><em>within your workspace.</em></h1>
    {!client ? <div className="auth-notice" role="status"><CircleAlert size={16} /> Configure the Supabase project URL and public publishable key in frontend/.env. Provider credentials remain server-side.</div> : <form className="auth-form" onSubmit={signIn}>
      <label htmlFor="signin-email">Work email</label><input id="signin-email" type="email" autoComplete="username" required value={email} onChange={(event) => setEmail(event.target.value)} />
      <label htmlFor="signin-password">Password</label><input id="signin-password" type="password" autoComplete="current-password" required value={password} onChange={(event) => setPassword(event.target.value)} />
      {message && <p className="auth-error" role="alert">{message}</p>}
      <button className="cs-primary-button" disabled={busy}>{busy ? <LoaderCircle size={15} className="spin" /> : <ShieldCheck size={15} />}{busy ? 'Verifying session' : 'Sign in securely'}<ArrowRight size={14} /></button>
      <p>Your signed Supabase session is validated by FastAPI for every workspace request.</p>
    </form>}
  </motion.section></main>
}

export default function App() {
  const reducedMotion = useReducedMotion()
  const [health, setHealth] = useState<HealthState>('loading')
  const [menuOpen, setMenuOpen] = useState(false)
  const [activePage, setActivePage] = useState<Page>('overview')
  const [session, setSession] = useState<Session | null>(null)
  const [authLoading, setAuthLoading] = useState(true)
  const [workspaces, setWorkspaces] = useState<WorkspaceOption[]>([])
  const [workspaceId, setWorkspaceId] = useState('')
  const [workspaceLoading, setWorkspaceLoading] = useState(false)
  const [workspaceError, setWorkspaceError] = useState('')
  const [gameOpen, setGameOpen] = useState(false)

  useEffect(() => {
    if (!supabase) { setAuthLoading(false); return }
    void supabase.auth.getSession().then(({ data }) => {
      setSession(data.session)
      setAuthLoading(false)
    }).catch(() => setAuthLoading(false))
    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, nextSession) => setSession(nextSession))
    return () => subscription.unsubscribe()
  }, [])

  useEffect(() => {
    if (!session?.access_token) {
      setWorkspaces([])
      setWorkspaceId('')
      setWorkspaceError('')
      return
    }
    let active = true
    setWorkspaceLoading(true)
    void getWorkspaces(session.access_token).then((result) => {
      if (!active) return
      setWorkspaces(result)
      setWorkspaceId((current) => result.some((workspace) => workspace.id === current) ? current : result.length === 1 ? result[0].id : '')
      setWorkspaceError('')
    }).catch((error: Error) => {
      if (active) setWorkspaceError(error.message)
    }).finally(() => { if (active) setWorkspaceLoading(false) })
    return () => { active = false }
  }, [session?.access_token])

  const checkHealth = useCallback(async (signal?: AbortSignal) => {
    const controller = new AbortController()
    const abortFromParent = () => controller.abort()
    signal?.addEventListener('abort', abortFromParent, { once: true })
    const timeout = window.setTimeout(() => controller.abort(), 8_000)
    try {
      const response = await fetch(`${apiBaseUrl}/health`, { headers: { Accept: 'application/json' }, cache: 'no-store', signal: controller.signal })
      if (!response.ok) throw new Error('Backend unavailable')
      const result: unknown = await response.json()
      if (!result || typeof result !== 'object' || !('status' in result) || result.status !== 'ok') throw new Error('Invalid health response')
      setHealth('online')
    } catch {
      if (!signal?.aborted) setHealth('offline')
    } finally {
      window.clearTimeout(timeout)
      signal?.removeEventListener('abort', abortFromParent)
    }
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    void checkHealth(controller.signal)
    const interval = window.setInterval(() => void checkHealth(), 30_000)
    return () => { controller.abort(); window.clearInterval(interval) }
  }, [checkHealth])

  useEffect(() => {
    if (!menuOpen) return
    const close = (event: KeyboardEvent) => { if (event.key === 'Escape') setMenuOpen(false) }
    window.addEventListener('keydown', close)
    return () => window.removeEventListener('keydown', close)
  }, [menuOpen])

  const navigate = (page: Page) => { setActivePage(page); setMenuOpen(false) }
  const openCompanySearch = () => window.dispatchEvent(new Event('companyscope:command'))
  const currentWorkspace = workspaces.find((workspace) => workspace.id === workspaceId)
  const navItems: { id: Page; label: string; icon: string }[] = [
    { id: 'overview', label: 'Overview', icon: 'home' },
    { id: 'companies', label: 'Companies', icon: 'folder' },
    { id: 'usage', label: 'Usage & costs', icon: 'chart' },
    { id: 'integrations', label: 'Integrations', icon: 'plug' },
  ]

  if (authLoading) return <main className="auth-screen"><div className="cs-loading"><LoaderCircle size={16} className="spin" /> Restoring secure session…</div></main>
  if (!session) return <SignInGate client={supabase} />

  return (
    <main className="app-shell shell xg-app-frame" id="overview">
      <ExtravaganzaIconSprite />
      <aside className={`sidebar rail${menuOpen ? ' sidebar-open' : ''}`} aria-label="Workspace navigation">
        <a className="brand" href="#overview" onClick={() => navigate('overview')} aria-label="CompanyScope overview"><span className="brandmark"><ExtravaganzaIcon name="logo" /></span><span><b>CompanyScope</b><small>OBSIDIAN / 02</small></span></a>
        <div className="workspace"><span className="avatar">{currentWorkspace?.name.slice(0, 1) || 'W'}</span><div><b>{currentWorkspace?.name || 'Workspace'}</b><select id="workspace-select" value={workspaceId} disabled={workspaceLoading || workspaces.length === 0} onChange={(event) => setWorkspaceId(event.target.value)} aria-label="Select active workspace"><option value="">{workspaceLoading ? 'Loading…' : workspaces.length ? 'Select workspace' : 'No workspace access'}</option>{workspaces.map((workspace) => <option key={workspace.id} value={workspace.id}>{workspace.name}</option>)}</select></div></div>
        <div><div className="navlabel">WORKSPACE</div><nav className="nav" id="mobile-navigation" aria-label="Workspace navigation">{navItems.filter((item) => item.id === 'overview' || item.id === 'companies').map(({ id, label, icon }) => <motion.button type="button" key={id} className={activePage === id ? 'active' : ''} aria-label={label} aria-current={activePage === id ? 'page' : undefined} onClick={() => navigate(id)} whileHover={reducedMotion ? undefined : { x: 2 }} whileTap={reducedMotion ? undefined : { scale: .985 }} transition={{ duration: .16 }}><ExtravaganzaIcon name={icon} /><span>{label}</span>{activePage === id && <motion.i className="xg-nav-indicator" layoutId="primary-navigation-indicator" transition={reducedMotion ? { duration: 0 } : { type: 'spring', stiffness: 440, damping: 36 }} />}</motion.button>)}</nav></div>
        <div><div className="navlabel">SYSTEM</div><nav className="nav" aria-label="System navigation">{navItems.filter((item) => item.id === 'usage' || item.id === 'integrations').map(({ id, label, icon }) => <motion.button type="button" key={id} className={activePage === id ? 'active' : ''} aria-label={label} aria-current={activePage === id ? 'page' : undefined} onClick={() => navigate(id)} whileHover={reducedMotion ? undefined : { x: 2 }} whileTap={reducedMotion ? undefined : { scale: .985 }} transition={{ duration: .16 }}><ExtravaganzaIcon name={icon} /><span>{label}</span>{activePage === id && <motion.i className="xg-nav-indicator" layoutId="primary-navigation-indicator" transition={reducedMotion ? { duration: 0 } : { type: 'spring', stiffness: 440, damping: 36 }} />}</motion.button>)}</nav></div>
        <div className="railbottom"><button type="button" className="recess" aria-label="Need a recess? The Billable Hour" title="Need a recess? The Billable Hour" onClick={() => setGameOpen(true)}><ExtravaganzaIcon name="game" /><span><b>Need a recess?</b><small>The Billable Hour</small></span></button><div className="railfoot">{session.user.email || 'PRIVATE WORKSPACE'}</div><button className="xg-signout" aria-label="Sign out" title="Sign out" onClick={() => void supabase?.auth.signOut()}><LogOut size={13} /> Sign out</button></div>
      </aside>

      <section className="main-panel main">
        <header className="topbar"><div className="breadcrumb"><span>{currentWorkspace?.name || 'Workspace'}</span><span>/</span><strong>{navItems.find((item) => item.id === activePage)?.label}</strong></div><div className="topright"><label className="xg-topbar-workspace"><span className="sr-only">Select active workspace</span><select value={workspaceId} disabled={workspaceLoading || workspaces.length === 0} onChange={(event) => setWorkspaceId(event.target.value)} aria-label="Select active workspace">{workspaces.map((workspace) => <option key={workspace.id} value={workspace.id}>{workspace.name}</option>)}</select></label><motion.span layout className={`preview ${health}`} role="status" aria-live="polite">{health === 'loading' ? 'CONNECTING' : health === 'online' ? 'API CONNECTED' : 'API UNAVAILABLE'}</motion.span><button className="command" type="button" onClick={openCompanySearch} aria-label="Quick find company"><ExtravaganzaIcon name="icon-search" /><span className="cmdtext">Quick find</span><kbd>⌘ K</kbd></button><button className="mobile-menu" aria-label={menuOpen ? 'Close navigation' : 'Open navigation'} aria-expanded={menuOpen} aria-controls="mobile-navigation" onClick={() => setMenuOpen((open) => !open)}>{menuOpen ? <X size={18} /> : <Menu size={18} />}</button></div></header>
        {workspaceError && <div className="workspace-error" role="alert"><CircleAlert size={15} />{workspaceError}<button onClick={() => void supabase?.auth.signOut()}>Sign out</button></div>}
        {workspaces.length === 0 && !workspaceLoading && !workspaceError ? <div className="cs-workspace content"><div className="cs-empty-state"><div className="cs-empty-emblem"><ShieldCheck size={19} /></div><h2>No active workspace membership</h2><p>This authenticated user is not currently a member of an active CompanyScope workspace. Ask a workspace owner to provision access.</p></div></div> : !workspaceId ? <div className="cs-workspace content"><div className="cs-empty-state"><div className="cs-empty-emblem"><Building2 size={19} /></div><h2>Select a workspace</h2><p>Company profiles, reports and provider usage are isolated by workspace. Choose the workspace you are authorized to access.</p></div></div> : <Suspense fallback={<div className="cs-loading" role="status"><LoaderCircle size={16} className="spin" /> Loading workspace tools…</div>}>
          <AnimatePresence mode="wait" initial={false}>
            <motion.div key={activePage} className="route-stage" initial={reducedMotion ? false : { opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={reducedMotion ? undefined : { opacity: 0, y: -4 }} transition={{ duration: reducedMotion ? 0 : .2, ease: [.22, 1, .36, 1] }}>
          {activePage === 'overview' && <CompanyWorkspace token={session.access_token} workspaceId={workspaceId} mode="overview" onOpenGame={() => setGameOpen(true)} onNavigate={navigate} />}
          {activePage === 'companies' && <CompanyWorkspace token={session.access_token} workspaceId={workspaceId} mode="companies" onStartResearch={() => navigate('overview')} onOpenGame={() => setGameOpen(true)} onNavigate={navigate} />}
          {activePage === 'usage' && <UsageDashboard token={session.access_token} workspaceId={workspaceId} />}
          {activePage === 'integrations' && <IntegrationCenter session={session} supabaseClient={supabase} selectedWorkspaceId={workspaceId} onWorkspaceChange={setWorkspaceId} />}
            </motion.div>
          </AnimatePresence>
        </Suspense>}
      </section>
      <button className="mobile-scrim" aria-label="Close navigation" tabIndex={menuOpen ? 0 : -1} onClick={() => setMenuOpen(false)} />
      {gameOpen && <SnakeEsqModal onClose={() => setGameOpen(false)} />}
    </main>
  )
}
