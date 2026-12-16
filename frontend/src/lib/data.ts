import type { HistoryEntry, ModelInfo } from './types.ts'

// Illustrative records for the explicitly labeled demo workspace only.
const examples = [
  ['The new experience is intuitive and beautifully designed.', 'positive', .97],
  ['Setup took longer than I expected.', 'negative', .89],
  ['The support team resolved my issue quickly.', 'positive', .94],
  ['The latest update feels slower than before.', 'negative', .86],
  ['Everything worked smoothly from the start.', 'positive', .96],
]
export function demoHistory(now = Date.now()): HistoryEntry[] {
  return examples.map(([text, label, confidence], index) => {
    const sentiment = label as 'positive' | 'negative'
    const score = confidence as number
    return {
      id: 'demo-' + index, text: text as string, sentiment, confidence: score,
      probabilities: { positive: sentiment === 'positive' ? score : 1 - score,
        negative: sentiment === 'negative' ? score : 1 - score },
      model_version: 'baseline-v1', latency_ms: 24,
      timestamp: new Date(now - (index + 1) * 17 * 60000).toISOString(),
    }
  })
}
export const demoModel: ModelInfo = {
  id: 'baseline', name: 'Baseline classifier', version: 'v1.0.0',
  type: 'TF-IDF + Logistic Regression', status: 'ready',
  metrics: { accuracy: .962, precision: .951, recall: .943, f1: .947 },
}
export function percent(value: number): string { return (value * 100).toFixed(1) + '%' }
export function formatTime(value: string): string {
  return new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' }).format(new Date(value))
}
