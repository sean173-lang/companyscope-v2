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

export function companyInitials(name: string): string {
  return name.trim().split(/\s+/).slice(0, 2).map((part) => part[0] ?? '').join('').toUpperCase()
}

export type CompanyProfile = CompanyListItem & {
  registered_address: Record<string, unknown> | null
  insolvency_request_failure?: { provider: string; operation: string; error_code: string | null; created_at: string } | null
  snapshots: { id: string; version: number; captured_at: string; data: Record<string, unknown> }[]
  research_runs: { id: string; status: string; trigger: string; started_at: string; finished_at: string | null; error_code: string | null }[]
  sources: { id: string; research_run_id: string | null; canonical_url: string; title: string | null; publisher: string | null; source_type: string; retrieved_at: string; published_at: string | null; content_sha256: string | null; availability_status: 'accessible_at_retrieval' | 'unavailable' | 'unchecked' }[]
  findings: { id: string; research_run_id: string; claim: string; category: string; verification_state: 'supported' | 'conflicting' | 'unverified' | 'inference'; confidence: number | null; reasoning: string | null; evidence_quality?: Record<string, string | number> | null; evidence: { source_id: string; locator: string | null }[] }[]
  reports: { id: string; research_run_id: string | null; report_type: string; title: string; version: number; body: string; generated_at: string }[]
  changes: { id: string; from_snapshot_id: string; to_snapshot_id: string; change_type: string; summary: string; details: Record<string, unknown>; detected_at: string }[]
}

export type RegistryCandidate = {
  official_name: string
  registration_number: string
  jurisdiction: 'GB'
  registered_address: string | null
  company_status: string | null
  incorporation_date: string | null
}

export type RegistrySearchResponse = {
  query: string
  candidates: RegistryCandidate[]
  source: 'Companies House'
}

export type ResearchResponse = {
  company_id: string
  research_run_id: string
  snapshot_id: string
  report_id: string
  report_version: number
  summary: string
  summary_semantic_support: 'not_assessed'
  intelligence: Record<string, unknown>
  sources: { id: string; canonical_url: string; title: string; publisher: string | null; source_type: string; retrieved_at: string }[]
  findings: { id: string; claim: string; category: string; verification_state: 'supported' | 'conflicting' | 'unverified' | 'inference'; confidence: number | null; reasoning: string | null; evidence_quality?: Record<string, string | number> | null; evidence: { source_id: string; canonical_url: string; title: string; locator: string | null }[] }[]
  usage: { provider: string; operation: string; succeeded: boolean; latency_ms: number; usage_unit: string | null; usage_quantity: number | null; input_tokens: number | null; output_tokens: number | null; estimated_cost: number | null; error_code: string | null }[]
  langsmith_trace_submitted: boolean
  langsmith_trace_id: string | null
  human_review_required: true
  legal_reliance_permitted: false
  review_notice: string
}

export type ResearchProgress = { stage: string; state: 'running' | 'completed' | 'completed_with_fallback' | 'failed'; result_count?: number; finding_count?: number; analysis_mode?: string }

export type AskConversationTurn = { role: 'user' | 'assistant'; content: string }
export type AskReference = { id: string; kind: string; title: string; date: string | null; event_date: string | null; captured_at: string | null; snapshot_version: number | null; url: string | null; excerpt: string | null; historical: boolean; related_source_ids: string[] }
export type AskAnswerPoint = { text: string; kind: 'observation' | 'interpretation' | 'limitation'; reference_ids: string[]; event_date: string | null; captured_at: string | null }
export type AskAnswerSection = { heading: string; points: AskAnswerPoint[] }
export type AskAnswer = { company_id: string; answer: string; sections: AskAnswerSection[]; summary_reference_ids: string[]; question_intent: string; context_characters: number; follow_up_questions: string[]; references: AskReference[]; retrieval_count: number; analysis_status: 'completed' | 'knowledge_unavailable' | 'provider_unavailable' | 'unverified'; usage: { input_tokens: number | null; output_tokens: number | null } | null; limitations: string[] }
export type AskProgress = { stage: 'retrieval' | 'analysis'; state: 'running' | 'completed'; record_count?: number; analysis_status?: AskAnswer['analysis_status'] }

const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8011/api/v1').replace(/\/$/, '')

async function apiFetch(input: RequestInfo | URL, init?: RequestInit): Promise<Response> {
  try {
    return await fetch(input, init)
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error('CompanyScope could not reach the backend. Check the API connection and try again.')
    }
    throw error
  }
}

function explainResearchFailure(message: string): string {
  if (message.includes('registry_match_not_found')) {
    return 'No unique Companies House match was found. Check the spelling and try the full registered company name, including PLC or Limited.'
  }
  if (message.includes('registry_match_ambiguous')) {
    return 'Companies House found more than one matching company. Add more of the registered legal name to distinguish the company.'
  }
  if (message.includes('registry_candidate_not_found')) {
    return 'The selected registration number was not found. Search Companies House again and select a current result.'
  }
  if (message.includes('registry_candidate_mismatch')) {
    return 'Companies House returned a different registration number than the selected result. Search again before continuing.'
  }
  if (message.includes('openai_rate_limited_429')) {
    return 'OpenAI is temporarily rate-limited. Wait a moment before retrying the analysis.'
  }
  if (message.includes('openai_authentication_failed')) {
    return 'OpenAI could not authorize the analysis request. Ask the workspace administrator to check provider configuration.'
  }
  if (message.includes('openai_provider_unavailable')) {
    return 'OpenAI is temporarily unavailable. Wait a moment before retrying the analysis.'
  }
  if (message.includes('invalid_structured_response')) {
    return 'The analysis provider returned a response CompanyScope could not verify. No report was saved; try again later.'
  }
  if (message.includes('companies_house_authentication_failed')) {
    return 'Companies House rejected the registry request. Ask the workspace administrator to check provider configuration.'
  }
  if (message.includes('required_provider_not_configured')) {
    return 'A required research provider is not configured. Ask the workspace administrator to check the Integration Center.'
  }
  if (message.includes('invalid_registry_record')) {
    return 'Companies House returned an incomplete registry record. Check the company name and try again later.'
  }
  if (message.includes('Research completed but its results could not be saved')) {
    return 'Research finished, but CompanyScope could not save the results. No report is available yet; contact the workspace administrator before retrying.'
  }
  if (message.includes('workspace access')) {
    return 'Workspace access changed during research. Refresh your workspace and try again.'
  }
  if (message.includes('research_execution_failed') || message.includes('internal_error')) {
    return 'CompanyScope could not complete this research run. Try again later; no successful result was saved.'
  }
  return message || 'Company research could not be completed. Check the company details and try again.'
}

async function jsonRequest<T>(path: string, token: string, workspaceId: string): Promise<T> {
  const response = await apiFetch(`${apiBaseUrl}${path}`, {
    headers: { Accept: 'application/json', Authorization: `Bearer ${token}`, 'X-Workspace-ID': workspaceId },
    cache: 'no-store',
  })
  if (response.status === 401) throw new Error('Your sign-in expired. Sign in again to continue.')
  if (response.status === 403) throw new Error('You do not have access to this workspace. Select an active workspace and try again.')
  if (response.status === 404) throw new Error('This saved company profile is no longer available in the selected workspace.')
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

export async function askCompanyScope(
  token: string,
  workspaceId: string,
  companyId: string,
  question: string,
  conversation: AskConversationTurn[],
  onProgress?: (progress: AskProgress) => void,
): Promise<AskAnswer> {
  const response = await apiFetch(`${apiBaseUrl}/companies/${encodeURIComponent(companyId)}/ask/stream`, {
    method: 'POST',
    headers: { Accept: 'text/event-stream', 'Content-Type': 'application/json', Authorization: `Bearer ${token}`, 'X-Workspace-ID': workspaceId },
    cache: 'no-store',
    body: JSON.stringify({ question, conversation: conversation.slice(-8) }),
  })
  if (response.status === 401) throw new Error('Your sign-in expired. Sign in again to continue.')
  if (response.status === 403) throw new Error('You do not have access to this workspace.')
  if (!response.ok || !response.body) throw new Error('Ask CompanyScope could not reach the intelligence service.')

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let result: AskAnswer | null = null
  let streamError = ''
  const consume = (block: string) => {
    const event = block.split('\n').find((line) => line.startsWith('event: '))?.slice(7)
    const dataLine = block.split('\n').find((line) => line.startsWith('data: '))?.slice(6)
    if (!event || !dataLine) return
    let data: unknown
    try { data = JSON.parse(dataLine) } catch { return }
    if (event === 'progress' && data && typeof data === 'object') onProgress?.(data as AskProgress)
    if (event === 'result' && data && typeof data === 'object') result = data as AskAnswer
    if (event === 'error' && data && typeof data === 'object' && 'message' in data && typeof data.message === 'string') streamError = data.message
  }
  while (true) {
    const { done, value } = await reader.read()
    buffer += decoder.decode(value || new Uint8Array(), { stream: !done })
    const blocks = buffer.split('\n\n')
    buffer = blocks.pop() || ''
    blocks.forEach(consume)
    if (done) break
  }
  if (buffer.trim()) consume(buffer)
  if (streamError) throw new Error(streamError)
  if (!result) throw new Error('Ask CompanyScope returned no answer. Try again later.')
  return result
}

export async function getRegistryCandidates(
  token: string,
  workspaceId: string,
  query: string,
  signal?: AbortSignal,
): Promise<RegistrySearchResponse> {
  const response = await apiFetch(`${apiBaseUrl}/registry/companies?query=${encodeURIComponent(query.trim())}`, {
    headers: { Accept: 'application/json', Authorization: `Bearer ${token}`, 'X-Workspace-ID': workspaceId },
    cache: 'no-store',
    signal,
  })
  if (response.status === 401) throw new Error('Your sign-in expired. Sign in again to continue.')
  if (response.status === 403) throw new Error('You do not have access to search this workspace.')
  if (response.status === 429) throw new Error('Registry search is rate limited. Wait a moment, then continue typing.')
  if (!response.ok) throw new Error('Companies House search is temporarily unavailable. Try again shortly.')
  return (await response.json()) as RegistrySearchResponse
}

export async function streamResearch(
  token: string,
  workspaceId: string,
  request: { company_name: string; company_number?: string; jurisdiction: 'GB' | 'DE'; confirm_external_request: true },
  onProgress: (progress: ResearchProgress) => void,
): Promise<ResearchResponse> {
  const response = await apiFetch(`${apiBaseUrl}/research/stream`, {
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
    if (event === 'error') {
      throw new Error(explainResearchFailure((payload as { message?: string }).message || ''))
    }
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
