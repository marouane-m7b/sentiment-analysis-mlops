import type { ModelInfo, Prediction } from './types.ts'

export class ApiError extends Error {
  status: number
  constructor(message: string, status = 0) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

const base = (import.meta.env?.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

async function request(path: string, options?: RequestInit): Promise<unknown> {
  let response: Response
  try {
    response = await fetch(base + path, {
      ...options,
      signal: AbortSignal.timeout(12000),
      headers: { 'Content-Type': 'application/json', ...options?.headers },
    })
  } catch {
    throw new ApiError('Cannot reach the API. Check that the backend is running and try again.')
  }
  let body: unknown
  try { body = await response.json() } catch { body = null }
  if (!response.ok) {
    if (response.status === 503 && path === '/api/v1/predict') {
      throw new ApiError('No trained model is available right now. Refresh the model list before trying again.', 503)
    }
    if (response.status === 422 || response.status === 400) {
      throw new ApiError('The API rejected the input. Check the text and selected model.', response.status)
    }
    throw new ApiError('The API returned an error (' + response.status + '). Please try again.', response.status)
  }
  if (body === null) throw new ApiError('The API returned an invalid response.', response.status)
  return body
}

function probability(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value) && value >= 0 && value <= 1
}
export function isPrediction(value: unknown): value is Prediction {
  if (!value || typeof value !== 'object') return false
  const p = value as Partial<Prediction>
  return (p.sentiment === 'positive' || p.sentiment === 'negative')
    && probability(p.confidence) && !!p.probabilities
    && probability(p.probabilities.positive) && probability(p.probabilities.negative)
    && typeof p.model_version === 'string' && typeof p.latency_ms === 'number'
    && Number.isFinite(p.latency_ms) && p.latency_ms >= 0
}

export async function predict(text: string, model: string): Promise<Prediction> {
  if (!text.trim()) throw new ApiError('Enter some text to analyze.', 400)
  const data = await request('/api/v1/predict', {
    method: 'POST', body: JSON.stringify({ text: text.trim(), model }),
  })
  if (!isPrediction(data)) throw new ApiError('The API returned an unexpected prediction format.')
  return data
}

export async function health(): Promise<void> { await request('/health') }

export async function models(): Promise<ModelInfo[]> {
  const data = await request('/api/v1/models')
  const list = (data as { models?: unknown } | null)?.models
  const invalid = () => new ApiError('The API returned an unexpected model list.')
  if (!Array.isArray(list)) throw invalid()
  return list.map((item: unknown) => {
    if (!item || typeof item !== 'object') throw invalid()
    const { name, version, available } = item as Partial<ModelInfo>
    if (typeof name !== 'string' || !name.trim() || typeof available !== 'boolean'
      || (version !== null && typeof version !== 'string')) throw invalid()
    const raw = (item as { metrics?: unknown }).metrics
    const model: ModelInfo = { name, version, available }
    if (raw && typeof raw === 'object' && !Array.isArray(raw)) {
      for (const key of ['accuracy', 'precision', 'recall', 'f1'] as const) {
        const value = (raw as Record<string, unknown>)[key]
        if (probability(value)) (model.metrics ??= {})[key] = value
      }
    }
    return model
  })
}
