import { useCallback, useEffect, useState, type FormEvent } from 'react'
import {
  admitMemory,
  buildContext,
  chat,
  deleteMemory,
  fetchHealth,
  getAuthToken,
  listMemories,
  setAuthToken as persistAuthToken,
  type AdmitResponse,
  type ChatResponse,
  type ContextResponse,
  type Memory,
} from './api'
import './App.css'

const DEFAULT_TENANT = 'demo-tenant'
const DEFAULT_USER = 'alice'

function App() {
  const [tenantId, setTenantId] = useState(DEFAULT_TENANT)
  const [userId, setUserId] = useState(DEFAULT_USER)
  const [authToken, setAuthToken] = useState(getAuthToken())
  const [health, setHealth] = useState<Record<string, string> | null>(null)
  const [memories, setMemories] = useState<Memory[]>([])
  const [admitContent, setAdmitContent] = useState('I prefer coffee every morning')
  const [query, setQuery] = useState('What do I drink in the morning?')
  const [context, setContext] = useState<ContextResponse | null>(null)
  const [chatResult, setChatResult] = useState<ChatResponse | null>(null)
  const [lastAdmit, setLastAdmit] = useState<AdmitResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const refresh = useCallback(async () => {
    setError(null)
    try {
      const [healthResult, memoryResult] = await Promise.all([
        fetchHealth(),
        listMemories(tenantId, userId),
      ])
      setHealth(healthResult)
      setMemories(memoryResult.memories)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load data')
    }
  }, [tenantId, userId])

  useEffect(() => {
    void refresh()
  }, [refresh])

  async function handleAdmit(event: FormEvent) {
    event.preventDefault()
    setLoading(true)
    setError(null)
    try {
      const result = await admitMemory(tenantId, userId, admitContent)
      setLastAdmit(result)
      setAdmitContent('')
      await refresh()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Admit failed')
    } finally {
      setLoading(false)
    }
  }

  async function handleQuery(event: FormEvent) {
    event.preventDefault()
    setLoading(true)
    setError(null)
    try {
      const result = await buildContext(tenantId, userId, query)
      setContext(result)
      setChatResult(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Context build failed')
    } finally {
      setLoading(false)
    }
  }

  async function handleChat(event: FormEvent) {
    event.preventDefault()
    setLoading(true)
    setError(null)
    try {
      const result = await chat(tenantId, userId, query)
      setChatResult(result)
      setContext(result.context)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Chat failed')
    } finally {
      setLoading(false)
    }
  }

  async function handleDelete(memoryId: string) {
    setLoading(true)
    setError(null)
    try {
      await deleteMemory(memoryId, tenantId, userId)
      await refresh()
      if (context) {
        const result = await buildContext(tenantId, userId, query)
        setContext(result)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Delete failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app">
      <header className="header">
        <div>
          <p className="eyebrow">Conversational Memory Intelligence System</p>
          <h1>CMIS Console</h1>
          <p className="subtitle">
            Admit memories, retrieve ranked context, and verify tenant-scoped isolation.
          </p>
        </div>
        <div className={`health ${health?.status === 'ok' ? 'ok' : 'warn'}`}>
          <span className="label">API health</span>
          <strong>{health?.status ?? 'checking…'}</strong>
          {health?.database && <span className="meta">db: {health.database}</span>}
        </div>
      </header>

      {error && <div className="banner error">{error}</div>}

      <section className="panel scope">
        <h2>Scope</h2>
        <div className="grid two">
          <label>
            Tenant ID
            <input value={tenantId} onChange={(e) => setTenantId(e.target.value)} />
          </label>
          <label>
            User ID
            <input value={userId} onChange={(e) => setUserId(e.target.value)} />
          </label>
        </div>
        <label>
          Bearer token (M6 JWT)
          <input
            type="password"
            value={authToken}
            onChange={(e) => setAuthToken(e.target.value)}
            placeholder="Paste token from scripts/mint_dev_token.py"
          />
        </label>
        <div className="grid two">
          <button
            type="button"
            className="secondary"
            onClick={() => {
              persistAuthToken(authToken)
              void refresh()
            }}
            disabled={loading}
          >
            Save token & refresh
          </button>
          <button
            type="button"
            className="secondary"
            onClick={() => {
              setAuthToken('')
              persistAuthToken('')
              void refresh()
            }}
            disabled={loading}
          >
            Clear token
          </button>
        </div>
        <button type="button" className="secondary" onClick={() => void refresh()} disabled={loading}>
          Refresh memories
        </button>
      </section>

      <div className="grid two main">
        <section className="panel">
          <h2>Admit memory</h2>
          <form onSubmit={(e) => void handleAdmit(e)}>
            <label>
              Content
              <textarea
                rows={4}
                value={admitContent}
                onChange={(e) => setAdmitContent(e.target.value)}
                placeholder="I switched to tea every morning"
              />
            </label>
            <button type="submit" disabled={loading || !admitContent.trim()}>
              Admit
            </button>
          </form>
          {lastAdmit && (
            <div className={`result ${lastAdmit.decision}`}>
              <strong>{lastAdmit.decision}</strong>
              <p>{lastAdmit.reason}</p>
            </div>
          )}
        </section>

        <section className="panel">
          <h2>Build context</h2>
          <form onSubmit={(e) => void handleQuery(e)}>
            <label>
              Query
              <input value={query} onChange={(e) => setQuery(e.target.value)} />
            </label>
            <div className="grid two">
              <button type="submit" disabled={loading || !query.trim()}>
                Retrieve context
              </button>
              <button
                type="button"
                className="secondary"
                disabled={loading || !query.trim()}
                onClick={(e) => void handleChat(e)}
              >
                Chat (M7)
              </button>
            </div>
          </form>
          {chatResult && (
            <div className="context-result chat-answer">
              <p>
                <strong>Answer</strong> ({chatResult.model})
              </p>
              <pre>{chatResult.answer}</pre>
              {chatResult.memory_ids.length > 0 && (
                <p className="meta">Cited memories: {chatResult.memory_ids.join(', ')}</p>
              )}
            </div>
          )}
          {context && (
            <div className="context-result">
              <div className="stats">
                <span>retrieved: {context.retrieval_count}</span>
                <span>injected: {context.injected_count}</span>
                <span>tokens: {context.total_tokens}</span>
              </div>
              {context.abstention_reason && (
                <p className="abstain">{context.abstention_reason}</p>
              )}
              <pre>{context.formatted_block || '(empty context block)'}</pre>
            </div>
          )}
        </section>
      </div>

      <section className="panel">
        <div className="panel-head">
          <h2>Active memories ({memories.length})</h2>
        </div>
        {memories.length === 0 ? (
          <p className="empty">No active memories for this tenant/user scope.</p>
        ) : (
          <ul className="memory-list">
            {memories.map((memory) => (
              <li key={memory.memory_id}>
                <div>
                  <div className="memory-meta">
                    <span className="chip">{memory.memory_type}</span>
                    <span className="chip subtle">importance {memory.importance.toFixed(2)}</span>
                    {memory.contains_pii && <span className="chip warn">PII</span>}
                  </div>
                  <p>{memory.content}</p>
                  <small>{new Date(memory.created_at).toLocaleString()}</small>
                </div>
                <button
                  type="button"
                  className="danger"
                  onClick={() => void handleDelete(memory.memory_id)}
                  disabled={loading}
                >
                  Delete
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}

export default App
