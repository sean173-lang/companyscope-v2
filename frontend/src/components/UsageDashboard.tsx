import { useEffect, useMemo, useState } from 'react'
import { Activity, CircleAlert, Coins, LoaderCircle, RefreshCw, Timer } from 'lucide-react'
import { motion, useReducedMotion } from 'motion/react'
import { getIntegrations, type ProviderStatus } from '../lib/integrations'

export default function UsageDashboard({ token, workspaceId }: { token: string; workspaceId: string }) {
  const [providers, setProviders] = useState<ProviderStatus[]>([])
  const [busy, setBusy] = useState(true)
  const [error, setError] = useState('')
  const reducedMotion = useReducedMotion()

  async function refresh() {
    setBusy(true)
    try {
      const result = await getIntegrations(token, workspaceId)
      setProviders(result.providers)
      setError('')
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Usage could not be loaded.')
    } finally {
      setBusy(false)
    }
  }

  useEffect(() => { void refresh() }, [token, workspaceId])
  const usage = providers.flatMap((provider) => provider.usage ? [{ provider, usage: provider.usage }] : [])
  const totals = useMemo(() => usage.reduce((sum, item) => ({
    requests: sum.requests + item.usage.request_count,
    successes: sum.successes + item.usage.success_count,
    input: sum.input + (item.usage.input_tokens ?? 0),
    output: sum.output + (item.usage.output_tokens ?? 0),
    cost: sum.cost + Number(item.usage.estimated_cost_eur ?? 0),
    unpriced: sum.unpriced + item.usage.unpriced_requests,
    tokenRecords: sum.tokenRecords + (item.usage.input_tokens !== null || item.usage.output_tokens !== null ? 1 : 0),
    costRecords: sum.costRecords + (item.usage.estimated_cost_eur !== null ? 1 : 0),
  }), { requests: 0, successes: 0, input: 0, output: 0, cost: 0, unpriced: 0, tokenRecords: 0, costRecords: 0 }), [usage])
  const anim = reducedMotion === false ? { initial: { opacity: 0, y: 10 }, animate: { opacity: 1, y: 0 } } : {}
  const money = new Intl.NumberFormat('en-GB', { style: 'currency', currency: 'EUR', minimumFractionDigits: 2 }).format(totals.cost)

  return (
    <div className="cs-workspace content">
      <motion.div className="cs-hero" {...anim}><div><span className="cs-kicker"><span className="cs-kicker-dot" /> WORKSPACE OPERATIONS</span><h1>Usage with<br /><em>nothing estimated away.</em></h1><p>Recorded provider calls, token counts and costs where the provider returned measurable usage.</p></div><div className="cs-hero-mark"><Activity size={30} /><span>LIVE RECORDS</span></div></motion.div>
      {error && <div className="cs-inline-error" role="alert"><CircleAlert size={15} />{error}<button onClick={() => void refresh()}>Retry</button></div>}
      {busy ? <div className="cs-loading"><LoaderCircle size={17} className="spin" /> Loading workspace usage…</div> : <>
        <section className="usage-kpis" aria-label="Recorded usage totals">
          <article><span><Activity size={14} /> RECORDED REQUESTS</span><strong>{totals.requests.toLocaleString()}</strong><small>{totals.successes.toLocaleString()} succeeded</small></article>
          <article><span><Timer size={14} /> TOKENS REPORTED</span><strong>{totals.tokenRecords ? (totals.input + totals.output).toLocaleString() : 'Not reported'}</strong><small>{totals.tokenRecords ? `${totals.input.toLocaleString()} input · ${totals.output.toLocaleString()} output` : 'No provider token counts recorded'}</small></article>
          <article><span><Coins size={14} /> RECORDED COST</span><strong>{totals.costRecords === 0 ? 'Not reported' : totals.unpriced ? `${money} known` : money}</strong><small>{totals.unpriced ? `${totals.unpriced} request${totals.unpriced === 1 ? '' : 's'} unpriced` : totals.costRecords ? 'All recorded requests priced' : 'No cost values recorded'}</small></article>
        </section>
        <section className="usage-provider-section"><div className="cs-section-title"><div><span className="cs-kicker">PROVIDER LEDGER</span><h2>Workspace activity</h2></div><button className="cs-quiet-button" onClick={() => void refresh()}><RefreshCw size={13} /> Refresh</button></div>
          {usage.length ? <div className="usage-table-wrap"><table className="usage-table"><thead><tr><th>Provider</th><th>Requests</th><th>Successful</th><th>Failed</th><th>Tokens</th><th>Cost</th><th>Last recorded</th></tr></thead><tbody>{usage.map(({ provider, usage: record }) => <tr key={provider.id}><th scope="row"><span className="usage-provider-name"><i className={`usage-dot ${provider.state}`} />{provider.name}</span></th><td>{record.request_count}</td><td>{record.success_count}</td><td>{record.failed_count}</td><td>{record.input_tokens === null && record.output_tokens === null ? 'Not reported' : `${(record.input_tokens ?? 0).toLocaleString()} / ${(record.output_tokens ?? 0).toLocaleString()}`}</td><td>{record.unpriced_requests ? <span className="usage-unpriced">{record.unpriced_requests} unpriced</span> : record.estimated_cost_eur === null ? 'Not reported' : new Intl.NumberFormat('en-GB', { style: 'currency', currency: 'EUR', minimumFractionDigits: 2 }).format(Number(record.estimated_cost_eur))}</td><td>{record.last_request_at ? new Intl.DateTimeFormat('en-GB', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(record.last_request_at)) : '—'}</td></tr>)}</tbody></table></div> : <div className="cs-empty-state"><div className="cs-empty-emblem"><Coins size={18} /></div><h3>No provider usage recorded</h3><p>Usage appears here only after real provider requests are recorded for this workspace. No sample numbers are shown.</p></div>}
        </section>
        <p className="usage-footnote">Cost values are the recorded estimates returned or assigned by the backend. “Not reported” and “unpriced” are preserved as such; they are not treated as zero-cost calls.</p>
      </>}
    </div>
  )
}
