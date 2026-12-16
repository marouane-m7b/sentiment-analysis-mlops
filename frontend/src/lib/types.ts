export type Sentiment = 'positive' | 'negative'
export interface Prediction {
  sentiment: Sentiment
  confidence: number
  probabilities: Record<Sentiment, number>
  model_version: string
  latency_ms: number
}
export interface HistoryEntry extends Prediction {
  id: string
  text: string
  timestamp: string
}
export interface ModelInfo {
  id: string
  name: string
  version?: string
  type?: string
  status?: string
  metrics?: Record<string, number>
}
