import { isPrediction } from './api.ts'
import type { HistoryEntry } from './types.ts'

const key = 'sentiment-studio.live.v1'
export const limit = 200

function valid(value: unknown): value is HistoryEntry {
  if (!isPrediction(value)) return false
  const { id, text, timestamp, model_version } = value as HistoryEntry
  return typeof id === 'string' && !!id.trim() && !id.startsWith('demo-')
    && typeof text === 'string' && !!text.trim() && text.length <= 10000
    && !!model_version.trim() && typeof timestamp === 'string'
    && Number.isFinite(Date.parse(timestamp))
}

export function restoreHistory(): { entries: HistoryEntry[]; warning: string } {
  try {
    const raw = localStorage.getItem(key)
    const data: unknown = raw === null ? [] : JSON.parse(raw)
    if (!Array.isArray(data)) throw new Error()
    const entries = data.filter(valid).slice(0, limit)
    return { entries, warning: entries.length === data.length ? '' : 'Some saved records were skipped.' }
  } catch {
    return { entries: [], warning: 'Saved history could not be read. New results are visible in this session.' }
  }
}

export function saveHistory(entries: HistoryEntry[]) {
  try {
    localStorage.setItem(key, JSON.stringify(entries.slice(0, limit)))
    return ''
  } catch {
    return 'Browser storage unavailable. New predictions are only in memory.'
  }
}

export function clearHistory(confirmDelete: () => boolean) {
  if (!confirmDelete()) return false
  localStorage.removeItem(key)
  return true
}
