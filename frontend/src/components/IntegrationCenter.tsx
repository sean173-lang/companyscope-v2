import { useEffect, useMemo, useRef, useState, type FormEvent } from 'react'
import type { Session, SupabaseClient } from '@supabase/supabase-js'
import {
  Activity, ArrowUpRight, BadgeCheck, Building2, Check, CircleAlert, Clock3, Database,
  GitBranch, Landmark, LoaderCircle, Newspaper, Search, ShieldCheck, Sparkles, Workflow,
} from 'lucide-react'
import { motion, useReducedMotion } from 'motion/react'
import {
  getIntegrations, getWorkspaces, testIntegration,
  type ConnectionTestResponse, type ProviderStatus, type WorkspaceOption,
} from '../lib/integrations'

type IntegrationCenterProps = {
  session: Session | null
  supabaseClient: SupabaseClient | null
  selectedWorkspaceId?: string
  onWorkspaceChange?: (workspaceId: string) => void
}

const providerIcons = {
  sparkles: Sparkles,
  building: Building2,
  landmark: Landmark,
  search: Search,
  activity: Activity,
  workflow: Workflow,
  newspaper: Newspaper,
  database: Database,
} as const

const errorLabels: Record<string, string> = {
  authentication_failed: 'Credentials were rejected',
  rate_limited: 'Provider rate limit reached',
  provider_unavailable: 'Provider is temporarily unavailable',
  endpoint_not_found: 'Configured endpoint was not found',
  timeout: 'Connection test timed out',
  network_error: 'Network connection failed',
  invalid_provider_configuration: 'Provider endpoint configuration is invalid',
  request_rejected: 'Provider rejected the connection test',
  database_unavailable: 'Database connection is unavailable',
}

const stateLabels: Record<ProviderStatus['state'], string> = {
  not_configured: 'Not configured',
  untested: 'Not tested',
  connected: 'Connected',
  failed: 'Check required',
  rate_limited: 'Rate limited',
}

function formatDate(value: string | null) {
  if (!value) return null
  return new Intl.DateTimeFormat('en-GB', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value))
}

function AuthGate({ client }: { client: SupabaseClient | null }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!client) return
    setBusy(true)
    setMessage('')
    const { error } = await client.auth.signInWithPassword({ email, password })
    setBusy(false)
    setPassword('')
    if (error) setMessage('Sign-in was not successful. Check your details and try again.')
  }

  return (
    <section className="integration-auth-shell" aria-labelledby="integration-auth-title">
      <div className="integration-auth-emblem"><ShieldCheck size={22} /></div>
      <span className="integration-overline">WORKSPACE ACCESS</span>
      <h1 id="integration-auth-title">Your integrations,<br /><em>securely in view.</em></h1>
      {!client ? (
        <div className="integration-auth-note" role="status">
          <CircleAlert size={16} />
          <span>Configure the public Supabase URL and anon key in <code>frontend/.env</code> to enable sign-in. Provider credentials remain in the backend environment.</span>
        </div>
      ) : (
        <form className="integration-signin" onSubmit={signIn}>
          <label htmlFor="integration-email">Work email</label>
          <input id="integration-email" type="email" autoComplete="username" required value={email} onChange={(event) => setEmail(event.target.value)} />
          <label htmlFor="integration-password">Password</label>
          <input id="integration-password" type="password" autoComplete="current-password" required value={password} onChange={(event) => setPassword(event.target.value)} />
          {message && <p className="integration-form-error" role="alert">{message}</p>}
          <button className="integration-primary-button" type="submit" disabled={busy}>
            {busy ? <LoaderCircle size={15} className="spin" /> : <ShieldCheck size={15} />}
            {busy ? 'Verifying access' : 'Sign in securely'}
          </button>
          <p className="integration-auth-foot">Supabase verifies your session. The backend validates the signed access token before reading workspace integrations.</p>
        </form>
      )}
    </section>
  )
}

function UsagePanel({ provider }: { provider: ProviderStatus }) {
  const usage = provider.usage
  if (!usage) return <div className="provider-no-usage">No recorded provider activity for this workspace.</div>
  const tokens = usage.input_tokens === null && usage.output_tokens === null
    ? 'Not reported'
    : `${(usage.input_tokens ?? 0).toLocaleString()} in · ${(usage.output_tokens ?? 0).toLocaleString()} out`
  const cost = usage.unpriced_requests > 0
    ? `${usage.unpriced_requests} unpriced`
    : usage.estimated_cost_eur === null
      ? 'Not reported'
      : new Intl.NumberFormat('en-GB', { style: 'currency', currency: 'EUR', minimumFractionDigits: 2 }).format(Number(usage.estimated_cost_eur))

  return (
    <div className="provider-usage-grid" aria-label={`${provider.name} usage summary`}>
      <div><span>Requests</span><strong>{usage.request_count.toLocaleString()}</strong><small>{usage.success_count} successful · {usage.failed_count} failed</small></div>
      <div><span>Tokens</span><strong>{tokens}</strong><small>Reported by provider operations</small></div>
      <div><span>Estimated cost</span><strong>{cost}</strong><small>{usage.units && Object.entries(usage.units).length ? Object.entries(usage.units).map(([unit, quantity]) => `${quantity} ${unit}`).join(' · ') : 'No separate usage units recorded'}</small></div>
    </div>
  )
}

function ProviderCard({
  provider,
  onRequestTest,
  busy,
  recentResult,
  reducedMotion,
}: {
  provider: ProviderStatus
  onRequestTest: (provider: ProviderStatus) => void
  busy: boolean
  recentResult?: ConnectionTestResponse
  reducedMotion: boolean | null
}) {
  const [expanded, setExpanded] = useState(false)
  const Icon = providerIcons[provider.icon as keyof typeof providerIcons] ?? GitBranch
  const lastTest = formatDate(provider.last_test_at)
  const resultLabel = recentResult
    ? recentResult.message
    : provider.id === 'supabase' && provider.state === 'connected'
      ? 'Live database request succeeded'
    : provider.last_test_error_code
      ? errorLabels[provider.last_test_error_code] ?? 'Connection test failed'
      : lastTest
        ? `Last checked ${lastTest}`
        : 'No connection test recorded'

  return (
    <motion.article className={`provider-card state-${provider.state}`} layout={reducedMotion === false}>
      <div className="provider-card-top">
        <div className={`provider-icon icon-${provider.icon}`}><Icon size={19} strokeWidth={1.7} /></div>
        <div className={`provider-state state-${provider.state}`}>
          <i aria-hidden="true" />{stateLabels[provider.state]}
        </div>
        {provider.id === 'gnews' && <span className="provider-optional">OPTIONAL</span>}
      </div>
      <div className="provider-heading">
        <div className="provider-category">{provider.category}</div>
        <h2>{provider.name}</h2>
        <p>{provider.description}</p>
      </div>
      <div className="provider-last-test" role="status" aria-live="polite">
        {provider.state === 'connected' ? <BadgeCheck size={14} /> : provider.state === 'failed' || provider.state === 'rate_limited' ? <CircleAlert size={14} /> : <Clock3 size={14} />}
        <span>{resultLabel}</span>
        {recentResult && <b>{recentResult.latency_ms} ms</b>}
      </div>
      <div className="provider-card-actions">
        <button className="provider-test-button" type="button" disabled={!provider.configured || busy} onClick={() => onRequestTest(provider)}>
          {busy ? <LoaderCircle size={14} className="spin" /> : <Activity size={14} />}
          {busy ? 'Testing' : provider.configured ? 'Test connection' : 'Add credentials'}
        </button>
        <button className="provider-details-button" type="button" aria-expanded={expanded} onClick={() => setExpanded((value) => !value)}>
          {expanded ? 'Hide details' : 'Setup'} <ArrowUpRight size={13} />
        </button>
      </div>
      {expanded && (
        <motion.div
          className="provider-details"
          initial={reducedMotion === false ? { opacity: 0, height: 0 } : false}
          animate={{ opacity: 1, height: 'auto' }}
          transition={reducedMotion === false ? { duration: 0.22 } : { duration: 0 }}
        >
          <div className="provider-detail-title">Configuration</div>
          <ol>{provider.setup_instructions.map((instruction) => <li key={instruction}>{instruction}</li>)}</ol>
          <div className="provider-detail-title">Connection check</div>
          <p>{provider.connection_test}</p>
          <UsagePanel provider={provider} />
          {provider.usage?.last_request_at && <small className="provider-last-usage">Latest recorded usage · {formatDate(provider.usage.last_request_at)}</small>}
        </motion.div>
      )}
    </motion.article>
  )
}

export default function IntegrationCenter({ session, supabaseClient, selectedWorkspaceId, onWorkspaceChange }: IntegrationCenterProps) {
  const reducedMotion = useReducedMotion()
  const [workspaces, setWorkspaces] = useState<WorkspaceOption[]>([])
  const [workspaceId, setWorkspaceId] = useState('')
  const [providers, setProviders] = useState<ProviderStatus[]>([])
  const [loading, setLoading] = useState(false)
  const [pageError, setPageError] = useState('')
  const [testingId, setTestingId] = useState<string | null>(null)
  const [confirmProvider, setConfirmProvider] = useState<ProviderStatus | null>(null)
  const [recentResults, setRecentResults] = useState<Record<string, ConnectionTestResponse>>({})
  const dialogRef = useRef<HTMLDialogElement>(null)
  const token = session?.access_token

  useEffect(() => {
    if (!token) {
      setWorkspaces([])
      setWorkspaceId('')
      setProviders([])
      return
    }
    let active = true
    void getWorkspaces(token).then((result) => {
      if (!active) return
      setWorkspaces(result)
      const next = result.some((workspace) => workspace.id === selectedWorkspaceId)
        ? selectedWorkspaceId ?? ''
        : result.length === 1 ? result[0].id : ''
      setWorkspaceId(next)
      if (next) onWorkspaceChange?.(next)
      setPageError('')
    }).catch((error: Error) => {
      if (active) setPageError(error.message)
    })
    return () => { active = false }
  }, [token, selectedWorkspaceId, onWorkspaceChange])

  useEffect(() => {
    if (selectedWorkspaceId && selectedWorkspaceId !== workspaceId) setWorkspaceId(selectedWorkspaceId)
  }, [selectedWorkspaceId, workspaceId])

  function chooseWorkspace(id: string) {
    setWorkspaceId(id)
    onWorkspaceChange?.(id)
  }

  useEffect(() => {
    if (!token || !workspaceId) {
      setProviders([])
      return
    }
    let active = true
    setLoading(true)
    void getIntegrations(token, workspaceId).then((result) => {
      if (active) {
        setProviders(result.providers)
        setPageError('')
      }
    }).catch((error: Error) => {
      if (active) setPageError(error.message)
    }).finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [token, workspaceId])

  useEffect(() => {
    const dialog = dialogRef.current
    if (!dialog) return
    if (confirmProvider && !dialog.open) dialog.showModal()
    if (!confirmProvider && dialog.open) dialog.close()
  }, [confirmProvider])

  const configuredCount = useMemo(() => providers.filter((provider) => provider.configured).length, [providers])
  const successfulChecks = useMemo(() => providers.filter((provider) => provider.state === 'connected').length, [providers])
  const enterAnimation = reducedMotion === false ? { initial: { opacity: 0, y: 12 }, animate: { opacity: 1, y: 0 } } : {}

  async function runTest() {
    if (!token || !workspaceId || !confirmProvider) return
    const provider = confirmProvider
    setConfirmProvider(null)
    setTestingId(provider.id)
    setPageError('')
    try {
      const result = await testIntegration(token, workspaceId, provider.id)
      setRecentResults((current) => ({ ...current, [provider.id]: result }))
      const updated = await getIntegrations(token, workspaceId)
      setProviders(updated.providers)
    } catch (error) {
      setPageError(error instanceof Error ? error.message : 'The connection test could not be completed.')
    } finally {
      setTestingId(null)
    }
  }

  if (!session) return <AuthGate client={supabaseClient} />

  return (
    <div className="integration-page">
      <motion.header className="integration-page-heading" {...enterAnimation} transition={reducedMotion === false ? { duration: 0.38 } : undefined}>
        <div>
          <div className="integration-overline"><span className="integration-overline-dot" /> SECURE INTEGRATION CENTER</div>
          <h1>Everything connected.<br /><em>Nothing assumed.</em></h1>
          <p>Provider credentials stay in the backend environment. Connection state and usage below come from this workspace's recorded checks and API calls.</p>
        </div>
        <div className="integration-header-mark"><span>CS</span><i /><i /><i /></div>
      </motion.header>

      {workspaces.length > 0 && (
        <div className="integration-toolbar">
          <label htmlFor="integration-workspace">Workspace</label>
          <select id="integration-workspace" value={workspaceId} onChange={(event) => chooseWorkspace(event.target.value)}>
            <option value="" disabled>Select a workspace</option>
            {workspaces.map((workspace) => <option value={workspace.id} key={workspace.id}>{workspace.name}</option>)}
          </select>
          <span className="integration-trust-note"><ShieldCheck size={14} /> Verified session · server-side credentials</span>
          <button className="integration-signout" type="button" onClick={() => void supabaseClient?.auth.signOut()}>Sign out</button>
        </div>
      )}

      {pageError && <div className="integration-alert" role="alert"><CircleAlert size={16} />{pageError}</div>}

      {workspaces.length === 0 && !pageError && (
        <section className="integration-empty" aria-live="polite">
          <div className="integration-empty-mark"><ShieldCheck size={20} /></div>
          <h2>No active workspace membership</h2>
          <p>This signed-in account is not currently a member of an active CompanyScope workspace. Provider status and usage remain private to workspace members.</p>
        </section>
      )}

      {workspaces.length > 0 && !workspaceId && (
        <section className="integration-empty"><h2>Choose a workspace</h2><p>Integration status and usage are scoped to the workspace you select.</p></section>
      )}

      {workspaceId && (
        <>
          <section className="integration-summary" aria-label="Integration overview">
            <div className="integration-summary-copy"><span>WORKSPACE CONNECTIONS</span><strong>{loading ? '…' : `${configuredCount} of ${providers.length}`}</strong><small>Configured from backend environment</small></div>
            <div className="integration-summary-divider" />
            <div className="integration-summary-copy"><span>LAST VERIFIED</span><strong>{loading ? '…' : `${successfulChecks} connected`}</strong><small>Live database check · latest provider tests</small></div>
            <div className="integration-summary-tail"><ShieldCheck size={17} /><span>Secrets never leave the server</span></div>
          </section>

          <div className="integration-section-heading">
            <div><span className="integration-overline">YOUR PROVIDERS</span><h2>Connections</h2></div>
            <span className="integration-live-label"><i /> Live configuration · {providers.length} providers</span>
          </div>

          {loading && providers.length === 0 ? (
            <div className="integration-loading" role="status"><LoaderCircle size={18} className="spin" /> Reading secure provider configuration…</div>
          ) : (
            <motion.div className="provider-grid" initial={reducedMotion === false ? 'hidden' : false} animate="visible" variants={{ hidden: {}, visible: { transition: { staggerChildren: 0.055 } } }}>
              {providers.map((provider) => (
                <motion.div key={provider.id} variants={reducedMotion === false ? { hidden: { opacity: 0, y: 9 }, visible: { opacity: 1, y: 0 } } : undefined}>
                  <ProviderCard
                    provider={provider}
                    busy={testingId === provider.id}
                    recentResult={recentResults[provider.id]}
                    onRequestTest={setConfirmProvider}
                    reducedMotion={reducedMotion}
                  />
                </motion.div>
              ))}
            </motion.div>
          )}

          <div className="integration-security-foot"><ShieldCheck size={15} /><p>Tests make one minimal request. Some providers may consume quota or credits; review the test detail and confirm before each request. No test runs automatically.</p><span>SUPABASE JWT VERIFIED</span></div>
        </>
      )}

      <dialog
        ref={dialogRef}
        className="integration-confirm-dialog"
        aria-labelledby="connection-confirm-title"
        onCancel={(event) => { event.preventDefault(); setConfirmProvider(null) }}
        onClose={() => setConfirmProvider(null)}
      >
        {confirmProvider && (
          <>
            <div className="confirm-icon"><Activity size={17} /></div>
            <span className="integration-overline">ONE-TIME CONNECTION CHECK</span>
            <h2 id="connection-confirm-title">Test {confirmProvider.name}?</h2>
            <p>{confirmProvider.connection_test}</p>
            <div className="confirm-cost-note"><CircleAlert size={15} /><span>{confirmProvider.may_consume_quota ? 'This sends one live request and may consume provider quota or credits.' : 'This sends one local database check and does not call an external provider.'} Raw response details are never returned or stored.</span></div>
            <div className="confirm-actions">
              <button type="button" className="provider-details-button" onClick={() => setConfirmProvider(null)}>Cancel</button>
              <button type="button" className="integration-primary-button" onClick={() => void runTest()}><Check size={14} /> Run test</button>
            </div>
          </>
        )}
      </dialog>
    </div>
  )
}
