import { useState, type FormEvent } from 'react'
import { Icon } from './Icon'
import { PageHeading, SentimentBadge } from './Chrome'
import { percent } from '../lib/data'
import type { ModelInfo, Prediction } from '../lib/types'

export function Analyzer({ models, analyze, busy, error, result, demo }: {
  models: ModelInfo[]; analyze: (text: string, model: string) => void
  busy: boolean; error: string; result?: Prediction; demo: boolean
}) {
  const [text, setText] = useState('')
  const [preferred, setSelected] = useState('baseline')
  const selected = models.find(m => m.available && m.name === preferred)?.name
    ?? models.find(m => m.available)?.name ?? ''
  const limit = 5000
  function submit(event: FormEvent) {
    event.preventDefault()
    if (text.trim() && selected && !busy) analyze(text, selected)
  }
  return <>
    <PageHeading title="Sentiment analyzer" description="Analyze a piece of text with a connected sentiment model." />
    <div className="analyzer-grid">
      <form className="panel form-panel" onSubmit={submit}>
        <div className="panel-heading"><div><h2>Text input</h2><p>Enter the text you want to classify.</p></div></div>
        <label htmlFor="model">Model</label>
        <select id="model" value={selected || models[0]?.name || ''} disabled={!selected} onChange={e => setSelected(e.target.value)}>
          {!models.length && <option value="">No models returned</option>}
          {models.map(m => <option key={m.name} value={m.name} disabled={!m.available}>
            {m.name}{m.available ? '' : ' — Unavailable'}
          </option>)}
        </select>
        <label htmlFor="input-text">Text to analyze</label>
        <textarea id="input-text" value={text} onChange={e => setText(e.target.value)} maxLength={limit}
          placeholder="Enter a review, comment or message…" rows={9} />
        <div className="character-count">{text.length.toLocaleString()} / {limit.toLocaleString()} characters</div>
        {!selected && <p className="notice">No model is available for analysis.</p>}
        {demo && <p className="notice">Analysis requires the live API. Demo data is illustrative only.</p>}
        {error && <p role="alert" className="error-message">{error}</p>}
        <button className="primary-button" type="submit" disabled={!text.trim() || !selected || busy}>
          <Icon name="scan" size={18} />{busy ? 'Analyzing…' : 'Analyze text'}
        </button>
      </form>
      <section className="panel form-panel" aria-live="polite">
        <div className="panel-heading"><div><h2>Analysis result</h2><p>Prediction from the connected model</p></div></div>
        {result ? <div className="result-content">
          <SentimentBadge sentiment={result.sentiment} />
          <div className="result-score">{percent(result.confidence)}</div>
          <p className="muted">Prediction confidence</p>
          <div className="progress-track"><div style={{ width: percent(result.confidence) }} /></div>
          <h3>Probability breakdown</h3>
          {(['positive','negative'] as const).map(s => <div className="prob-row" key={s}>
            <div><span>{s === 'positive' ? 'Positive' : 'Negative'}</span><b>{percent(result.probabilities[s])}</b></div>
            <div className={'progress-track ' + s}><div style={{ width: percent(result.probabilities[s]) }} /></div>
          </div>)}
          <p className="muted">{result.model_version} · {result.latency_ms.toFixed(1)} ms</p>
        </div> : <div className="empty-state"><Icon name="scan" size={32} /><p>Your result will appear here after analysis.</p></div>}
      </section>
    </div>
  </>
}
