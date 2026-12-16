import { PageHeading } from './Chrome'
import { Icon } from './Icon'
import { percent } from '../lib/data'
import type { ModelInfo } from '../lib/types'

export function Models({ models, demo }: { models: ModelInfo[]; demo: boolean }) {
  return <>
    <PageHeading title="Model overview" description="Inspect available models and their reported evaluation metrics." />
    {demo && <p className="notice">Demo model information is illustrative.</p>}
    {!models.length && <div className="panel empty-state">No model information available. Refresh models to check again.</div>}
    <div className="model-list">{models.map(model => <section className="panel model-card" key={model.name}>
      <div className="panel-heading"><div className="model-title"><span className="stat-icon violet"><Icon name="layers" /></span>
        <div><h2>{model.name}</h2><p>{model.version || 'Version not reported'}</p></div></div>
        <span className="mode-pill"><i className={'dot ' + (model.available ? 'green' : 'amber')} />{model.available ? 'Available' : 'Unavailable'}</span>
      </div>
      <div className="model-details"><span>Model type</span><strong>{model.type || 'Not reported'}</strong></div>
       {!model.available && <p className="notice">This model cannot accept predictions. Refresh after deployment.</p>}
      <h3>{demo ? 'Illustrative metrics' : 'Model evaluation'}</h3>
      {model.metrics && Object.keys(model.metrics).length ? <div className="metric-list">
        {(['accuracy', 'precision', 'recall', 'f1'] as const).map(key => {
          const value = model.metrics?.[key]
          return <div key={key}><span>{key === 'f1' ? 'F1' : key}</span>
            <strong>{value === undefined ? 'Not reported' : percent(value, demo ? 1 : 2)}</strong></div>
        })}
      </div> : <p className="muted">No evaluation metrics reported.</p>}
    </section>)}</div>
  </>
}
