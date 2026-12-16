import { useState } from 'react'
import { Icon, type IconName } from './Icon'
import { HeroArt } from './HeroArt'
import { PageHeading, SentimentBadge, type Page } from './Chrome'
import { formatTime, percent } from '../lib/data'
import type { HistoryEntry, ModelInfo } from '../lib/types'

export function HistoryTable({ entries }: { entries: HistoryEntry[] }) {
  if (!entries.length) return <div className="empty-state">No predictions yet. Analyze text to start your history.</div>
  return <div className="table-scroll"><table>
    <thead><tr><th>Input text</th><th>Sentiment</th><th>Confidence</th><th>Model version</th><th>Timestamp</th></tr></thead>
    <tbody>{entries.map(entry => <tr key={entry.id}>
      <td className="input-cell" title={entry.text}>{entry.text}</td>
      <td><SentimentBadge sentiment={entry.sentiment} /></td>
      <td className="numeric">{percent(entry.confidence)}</td>
      <td>{entry.model_version}</td><td className="muted nowrap">{formatTime(entry.timestamp)}</td>
    </tr>)}</tbody>
  </table></div>
}
function StatCard({ icon, tone, label, value, detail }: {
  icon: IconName; tone: string; label: string; value: string; detail: string
}) {
  return <div className="stat-card">
    <div className="stat-top"><span className={'stat-icon ' + tone}><Icon name={icon} size={21} /></span><span>{label}</span></div>
    <div className="stat-value">{value}</div><div className="stat-detail">{detail}</div>
  </div>
}
const demoVolumes = [180, 230, 210, 260, 245, 280, 210, 240, 310, 285, 370, 355, 440, 486]
function activityData(entries: HistoryEntry[], days: number, demo: boolean) {
  const today = new Date()
  return Array.from({ length: days }, (_, i) => {
    const date = new Date(today.getFullYear(), today.getMonth(), today.getDate() - days + 1 + i)
    const count = demo ? demoVolumes[demoVolumes.length - days + i] :
      entries.filter(e => new Date(e.timestamp).toDateString() === date.toDateString()).length
    return { label: date.toLocaleDateString('en', { weekday: 'short' }), count }
  })
}
function ActivityChart({ entries, demo }: { entries: HistoryEntry[]; demo: boolean }) {
  const [days, setDays] = useState(7)
  const data = activityData(entries, days, demo)
  const max = Math.max(4, Math.ceil(Math.max(...data.map(d => d.count)) / 4) * 4)
  const points = data.map((d, i) => [42 + i * 480 / (days - 1), 154 - d.count / max * 124])
  const line = points.map(([x, y], i) => i === 0 ? 'M ' + x + ' ' + y :
    'C ' + (points[i-1][0] + (x - points[i-1][0]) / 2) + ' ' + points[i-1][1] + ', ' +
    (x - (x - points[i-1][0]) / 2) + ' ' + y + ', ' + x + ' ' + y).join(' ')
  return <section className="panel activity-panel">
    <div className="panel-heading"><div><h2>Prediction activity</h2><p>Daily prediction volume</p></div>
      <select aria-label="Activity time range" value={days} onChange={e => setDays(Number(e.target.value))}>
        <option value={7}>Last 7 days</option><option value={14}>Last 14 days</option>
      </select>
    </div>
    <div className="chart-wrap">
      <svg viewBox="0 0 540 183" role="img" aria-label={'Prediction counts for the last ' + days + ' days: ' + data.map(d => d.count).join(', ')}>
        <defs><linearGradient id="area-fill" x1="0" x2="0" y1="0" y2="1"><stop stopColor="#20b9a8" stopOpacity=".29" /><stop offset="1" stopColor="#20b9a8" stopOpacity=".025" /></linearGradient></defs>
        {Array.from({ length: 5 }, (_, i) => <g key={i}>
          <line x1="42" x2="522" y1={30 + i * 31} y2={30 + i * 31} stroke="#e6ebf0" strokeDasharray="4 4" />
          <text x="32" y={34 + i * 31} textAnchor="end" className="chart-label">{max * (4-i) / 4}</text>
        </g>)}
        <path d={line + ' L 522 154 L 42 154 Z'} fill="url(#area-fill)" />
        <path d={line} fill="none" stroke="#0da894" strokeWidth="3" strokeLinecap="round" />
        {points.map(([x,y], i) => <g key={i}>
          {(days === 7 || i % 2 === 0) && <><circle cx={x} cy={y} r="3.5" fill="#fff" stroke="#0da894" strokeWidth="2" />
            <text x={x} y="177" textAnchor="middle" className="chart-label">{data[i].label}</text></>}
        </g>)}
      </svg>
    </div>
    <div className="chart-legend"><i className="dot teal" />Predictions</div>
  </section>
}
function Distribution({ entries }: { entries: HistoryEntry[] }) {
  const positive = entries.filter(e => e.sentiment === 'positive').length
  const pct = entries.length ? positive / entries.length * 100 : 0
  return <section className="panel distribution">
    <div className="panel-heading"><div><h2>Sentiment mix</h2><p>Recent prediction breakdown</p></div></div>
    <div className="donut" style={{ background: entries.length ? 'conic-gradient(#12ad99 0% ' + pct + '%, #f28b78 ' + pct + '% 100%)' : '#e6ebf0' }}>
      <div><strong>{entries.length ? pct.toFixed(0) + '%' : '—'}</strong><span>Positive</span></div>
    </div>
    <div className="mix-legend">
      <span><i className="dot teal" />Positive <b>{positive}</b></span>
      <span><i className="dot coral" />Negative <b>{entries.length - positive}</b></span>
    </div>
  </section>
}
export function Overview({ entries, model, demo, navigate }: {
  entries: HistoryEntry[]; model?: ModelInfo; demo: boolean; navigate: (p: Page) => void
}) {
  const avg = entries.length ? entries.reduce((sum,e) => sum + e.confidence, 0) / entries.length : undefined
  const latency = entries.length ? entries.reduce((sum,e) => sum + e.latency_ms, 0) / entries.length : undefined
  const accuracy = model?.metrics?.accuracy
  return <>
    <PageHeading title="Overview" description="Monitor your sentiment analysis workspace at a glance." />
    <section className="hero">
      <HeroArt />
      <div className="hero-content"><div className="hero-eyebrow"><Icon name="activity" size={15} /> AI ANALYTICS WORKSPACE</div>
        <h2>Sentiment at a glance</h2>
        <p>Explore predictions, track model performance and analyze text in one workspace.</p>
        <div className="hero-actions"><button className="hero-button" onClick={() => navigate('analyzer')}>Open analyzer <Icon name="arrow" size={17} /></button>{model && <span className="hero-status"><i className={model.available ? 'dot green' : 'dot amber'} />{model.name} · {model.available ? 'Available' : 'Unavailable'}</span>}</div>
      </div>
    </section>
    <div className="section-title"><h2>Workspace metrics</h2><span>{demo ? 'Illustrative data' : 'Saved history'}</span></div>
    <div className="stats-grid">
      <StatCard icon="bars" tone="mint" label="Predictions" value={demo ? '2,486' : String(entries.length)} detail={demo ? 'Last 7 days · demo' : 'This browser'} />
      <StatCard icon="target" tone="blue" label="Avg. confidence" value={demo ? '94.8%' : avg === undefined ? '—' : percent(avg)} detail={demo ? 'Demo aggregate' : 'Saved history average'} />
      <StatCard icon="layers" tone="violet" label="Model accuracy" value={typeof accuracy === 'number' ? percent(accuracy, demo ? 1 : 2) : '—'} detail={demo ? 'Evaluation score · demo' : 'Model evaluation'} />
      <StatCard icon="bolt" tone="peach" label="Avg. latency" value={demo ? '24 ms' : latency === undefined ? '—' : latency.toFixed(1) + ' ms'} detail={demo ? 'Demo aggregate' : 'Saved history average'} />
    </div>
    <div className="charts-grid"><ActivityChart entries={entries} demo={demo} /><Distribution entries={entries} /></div>
    <section className="panel recent-panel">
      <div className="panel-heading"><div><h2>Recent predictions</h2><p>Latest analyzed text in your workspace</p></div>
        <button className="text-button" onClick={() => navigate('history')}>View history <Icon name="arrow" size={16} /></button>
      </div>
      <HistoryTable entries={entries.slice(0, 5)} />
    </section>
  </>
}
