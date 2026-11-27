export type ConnectionState = 'not_configured' | 'untested' | 'connected' | 'failed' | 'rate_limited'

export type ProviderUsage = {
  request_count: number
  success_count: number
  failed_count: number
  input_tokens: number | null
  output_tokens: number | null
  estimated_cost_eur: number | string | null
  unpriced_requests: number
  units: Record<string, number | string>
  last_request_at: string
}

export type ProviderStatus = {
  id: string
  name: string
  description: string
  category: string
  icon: string
  configured: boolean
  state: ConnectionState
  setup_instructions: string[]
  connection_test: string
  may_consume_quota: boolean
  last_test_at: string | null
  last_test_error_code: string | null
  usage: ProviderUsage | null
}

export type WorkspaceOption = { id: string; name: string }

export type IntegrationsResponse = { workspace_id: string; providers: ProviderStatus[] }

export type ConnectionTestResponse = {
  provider: string
  succeeded: boolean
  state: ConnectionState
  latency_ms: number
  error_code: string | null
  retry_after_seconds: number | null
  usage_unit: string
  usage_quantity: number
  estimated_cost_eur: number | string | null
  message: string
}

const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8011/api/v1').replace(/\/$/, '')

async function request<T>(path: string, token: string, workspaceId?: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers)
  headers.set('Accept', 'application/json')
  headers.set('Authorization', `Bearer ${token}`)
  if (workspaceId) headers.set('X-Workspace-ID', workspaceId)
  const response = await fetch(`${apiBaseUrl}${path}`, { ...init, headers, cache: 'no-store' })
  if (response.status === 401) throw new Error('Your session has expired. Sign in again.')
  if (!response.ok) throw new Error('The Integration Center could not complete that request.')
  return (await response.json()) as T
}

export function getWorkspaces(token: string): Promise<WorkspaceOption[]> {
  return request('/integrations/workspaces', token)
}

export function getIntegrations(token: string, workspaceId: string): Promise<IntegrationsResponse> {
  return request('/integrations', token, workspaceId)
}

export function testIntegration(
  token: string,
  workspaceId: string,
  provider: string,
): Promise<ConnectionTestResponse> {
  return request(`/integrations/${provider}/test`, token, workspaceId, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ confirm_external_request: true }),
  })
}
