export type CompanyListItem = {
  id: string
  name: string
  jurisdiction: string
  register_id: string
  legal_form: string | null
  status: string | null
  incorporation_date: string | null
  last_researched_at: string | null
  latest_snapshot_version: number | null
  latest_snapshot_at: string | null
}

export type CompanyProfile = CompanyListItem & {
  registered_address: Record<string, unknown> | null
  snapshots: { id: string; version: number; captured_at: string; data: Record<string, unknown> }[]
  research_runs: { id: string; status: string; trigger: string; started_at: string; finished_at: string | null; error_code: string | null }[]
  sources: { id: string; research_run_id: string | null; canonical_url: string; title: string | null; publisher: string | null; source_type: string; retrieved_at: string; published_at: string | null }[]
  findings: { id: string; research_run_id: string; claim: string; category: string; verification_state: 'supported' | 'conflicting' | 'unverified' | 'inference'; confidence: number | null; reasoning: string | null; evidence: { source_id: string; locator: string | null }[] }[]
  reports: { id: string; research_run_id: string | null; report_type: string; title: string; version: number; body: string; generated_at: string }[]
  changes: { id: string; from_snapshot_id: string; to_snapshot_id: string; change_type: string; summary: string; details: Record<string, unknown>; detected_at: string }[]
}

export type ResearchResponse = {
  company_id: string
  research_run_id: string
  snapshot_id: string
  report_id: string
  report_version: number
  summary: string
  sources: { id: string; canonical_url: string; title: string; publisher: string | null; source_type: string; retrieved_at: string }[]
  findings: { id: string; claim: string; category: string; verification_state: 'supported' | 'conflicting' | 'unverified' | 'inference'; confidence: number | null; reasoning: string | null; evidence: { source_id: string; canonical_url: string; title: string; locator: string | null }[] }[]
  usage: { provider: string; operation: string; succeeded: boolean; latency_ms: number; usage_unit: string | null; usage_quantity: number | null; input_tokens: number | null; output_tokens: number | null; estimated_cost: number | null; error_code: string | null }[]
  langsmith_trace_submitted: boolean
  langsmith_trace_id: string | null
  human_review_required: true
  legal_reliance_permitted: false
  review_notice: string
}

export type ResearchProgress = { stage: string; state: 'running' | 'completed' | 'failed'; result_count?: number; finding_count?: number }

const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8011/api/v1').replace(/\/$/, '')

async function jsonRequest<T>(path: string, token: string, workspaceId: string): Promise<T> {
  const response = await fetch(`${apiBaseUrl}${path}`, {
    headers: { Accept: 'application/json', Authorization: `Bearer ${token}`, 'X-Workspace-ID': workspaceId },
    cache: 'no-store',
  })
  if (response.status === 401) throw new Error('Your sign-in expired. Sign in again to continue.')
  if (!response.ok) throw new Error('CompanyScope could not load this workspace data. Try again shortly.')
  return (await response.json()) as T
}

export function getCompanies(token: string, workspaceId: string, query = ''): Promise<CompanyListItem[]> {
  const suffix = query.trim() ? `?q=${encodeURIComponent(query.trim())}` : ''
  return jsonRequest(`/companies${suffix}`, token, workspaceId)
}

export function getCompany(token: string, workspaceId: string, companyId: string): Promise<CompanyProfile> {
  return jsonRequest(`/companies/${encodeURIComponent(companyId)}`, token, workspaceId)
}

export async function streamResearch(
  token: string,
  workspaceId: string,
  request: { company_name: string; jurisdiction: 'GB' | 'DE'; confirm_external_request: true },
  onProgress: (progress: ResearchProgress) => void,
): Promise<ResearchResponse> {
  const response = await fetch(`${apiBaseUrl}/research/stream`, {
    method: 'POST',
    headers: {
      Accept: 'text/event-stream',
      Authorization: `Bearer ${token}`,
      'X-Workspace-ID': workspaceId,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(request),
  })
  if (response.status === 401) throw new Error('Your sign-in expired. Sign in again to continue.')
  if (!response.ok || !response.body) {
    if (response.status === 429) throw new Error('Research is temporarily rate limited. Please wait before trying again.')
    throw new Error('The research request could not be started. Check your providers and workspace access.')
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let result: ResearchResponse | null = null
  const handleBlock = (block: string) => {
    const event = block.match(/^event:\s*(\w+)/m)?.[1]
    const data = block.match(/^data:\s*(.+)$/m)?.[1]
    if (!event || !data) return
    const payload = JSON.parse(data) as ResearchProgress | ResearchResponse | { message?: string }
    if (event === 'stage') onProgress(payload as ResearchProgress)
    if (event === 'result') result = payload as ResearchResponse
    if (event === 'error') throw new Error((payload as { message?: string }).message || 'Research could not be completed.')
  }
  try {
    while (true) {
      const chunk = await reader.read()
      buffer += decoder.decode(chunk.value, { stream: !chunk.done })
      const blocks = buffer.split('\n\n')
      buffer = blocks.pop() ?? ''
      for (const block of blocks) handleBlock(block)
      if (chunk.done) break
    }
    if (buffer.trim()) handleBlock(buffer)
  } finally {
    reader.releaseLock()
  }
  if (!result) throw new Error('The connection ended before CompanyScope returned a research result.')
  return result
}
