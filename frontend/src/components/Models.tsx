import { PageHeading } from './Chrome'
import { Icon } from './Icon'
import { percent } from '../lib/data'
import type { ModelInfo } from '../lib/types'

export function Models({ models, demo }: { models: ModelInfo[]; demo: boolean }) {
  return <>
    <PageHeading title="Model overview" description="Inspect available models and their reported evaluation metrics." />
    {demo && <p className="notice">Demo model information is illustrative.</p>}
    {!models.length && <div className="panel empty-state">No models returned. Connect the API to load available models.</div>}
    <div className="model-list">{models.map(model => <section className="panel model-card" key={model.name}>
      <div className="panel-heading"><div className="model-title"><span className="stat-icon violet"><Icon name="layers" /></span>
        <div><h2>{model.name}</h2><p>{model.version || 'Version not reported'}</p></div></div>
        <span className="mode-pill"><i className={'dot ' + (model.available ? 'green' : 'amber')} />{model.available ? 'Available' : 'Unavailable'}</span>
      </div>
      <div className="model-details"><span>Model type</span><strong>{model.type || 'Not reported'}</strong></div>
      <h3>Evaluation metrics</h3>
      {model.metrics && Object.keys(model.metrics).length ? <div className="metric-list">
        {Object.entries(model.metrics).filter(([,v]) => Number.isFinite(v)).map(([key,value]) => <div key={key}>
          <span>{key.replaceAll('_',' ')}</span><strong>{value >= 0 && value <= 1 ? percent(value) : value}</strong>
        </div>)}
      </div> : <p className="muted">No evaluation metrics reported.</p>}
    </section>)}</div>
  </>
}
