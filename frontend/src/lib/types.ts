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
  name: string
  version: string | null
  available: boolean
  type?: string
  metrics?: Partial<Record<'accuracy' | 'precision' | 'recall' | 'f1', number>>
}
