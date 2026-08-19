export type Memory = {
  memory_id: string
  tenant_id: string
  user_id: string
  content: string
  memory_type: string
  status: string
  importance: number
  confidence: number
  contains_pii: boolean
  sensitivity_level: string
  created_at: string
  updated_at: string | null
  similarity: number | null
}

export type AdmitResponse = {
  decision: 'admitted' | 'rejected'
  reason: string
  memory?: Memory
}

export type RankedMemory = {
  memory: Memory
  similarity_score: number
  recency_score: number
  combined_rank: number
  estimated_tokens: number
}

export type ContextResponse = {
  formatted_block: string
  total_tokens: number
  overflow_truncated: boolean
  abstention_reason: string | null
  retrieval_count: number
  ranking_count: number
  injected_count: number
  dropped_count: number
  memories: RankedMemory[]
}

export type ChatResponse = {
  answer: string
  memory_ids: string[]
  trace_id: string
  model: string
  abstained: boolean
  abstention_reason: string | null
  context: ContextResponse
}

export type MemoryListResponse = {
  count: number
  memories: Memory[]
}

const AUTH_TOKEN_KEY = 'cmis_auth_token'

export function getAuthToken(): string {
  const fromEnv = import.meta.env.VITE_CMIS_AUTH_TOKEN
  if (typeof fromEnv === 'string' && fromEnv.trim()) {
    return fromEnv.trim()
  }
  if (typeof window !== 'undefined') {
    return window.localStorage.getItem(AUTH_TOKEN_KEY) ?? ''
  }
  return ''
}

export function setAuthToken(token: string): void {
  if (typeof window !== 'undefined') {
    if (token.trim()) {
      window.localStorage.setItem(AUTH_TOKEN_KEY, token.trim())
    } else {
      window.localStorage.removeItem(AUTH_TOKEN_KEY)
    }
  }
}

function authHeaders(): Record<string, string> {
  const token = getAuthToken()
  if (!token) {
    return {}
  }
  return { Authorization: `Bearer ${token}` }
}

function scopeQuery(tenantId: string, userId: string): URLSearchParams {
  const params = new URLSearchParams()
  if (!getAuthToken()) {
    params.set('tenant_id', tenantId)
    params.set('user_id', userId)
  }
  return params
}

function scopeBody(tenantId: string, userId: string): Record<string, string> {
  if (getAuthToken()) {
    return {}
  }
  return { tenant_id: tenantId, user_id: userId }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders(),
      ...(init?.headers ?? {}),
    },
    ...init,
  })

  if (!response.ok) {
    let message = `${response.status} ${response.statusText}`
    try {
      const body = await response.json()
      message = body?.error?.message ?? body?.detail?.error?.message ?? message
    } catch {
      // ignore parse errors
    }
    throw new Error(message)
  }

  return response.json() as Promise<T>
}

export async function fetchHealth(): Promise<Record<string, string>> {
  return request('/health')
}

export async function listMemories(tenantId: string, userId: string): Promise<MemoryListResponse> {
  const params = scopeQuery(tenantId, userId)
  const suffix = params.toString() ? `?${params}` : ''
  return request(`/api/memories${suffix}`)
}

export async function admitMemory(
  tenantId: string,
  userId: string,
  content: string,
): Promise<AdmitResponse> {
  return request('/api/memories', {
    method: 'POST',
    body: JSON.stringify({ ...scopeBody(tenantId, userId), content }),
  })
}

export async function buildContext(
  tenantId: string,
  userId: string,
  query: string,
): Promise<ContextResponse> {
  return request('/api/context', {
    method: 'POST',
    body: JSON.stringify({ ...scopeBody(tenantId, userId), query }),
  })
}

export async function chat(
  tenantId: string,
  userId: string,
  query: string,
): Promise<ChatResponse> {
  return request('/api/chat', {
    method: 'POST',
    body: JSON.stringify({ ...scopeBody(tenantId, userId), query }),
  })
}

export async function deleteMemory(
  memoryId: string,
  tenantId: string,
  userId: string,
): Promise<void> {
  const params = scopeQuery(tenantId, userId)
  const suffix = params.toString() ? `?${params}` : ''
  await request(`/api/memories/${memoryId}${suffix}`, { method: 'DELETE' })
}
