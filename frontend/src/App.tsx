import { useEffect, useRef, useState } from 'react'
import { Sidebar, Topbar, PageHeading, type Page } from './components/Chrome'
import { Overview, HistoryTable } from './components/Overview'
import { Analyzer } from './components/Analyzer'
import { Models } from './components/Models'
import { restoreHistory, saveHistory, clearHistory, limit } from './lib/history'
import { ApiError, health, models as fetchModels, predict } from './lib/api'
import { demoHistory, demoModel } from './lib/data'
import type { HistoryEntry, ModelInfo, Prediction } from './lib/types'

const pages: Page[] = ['overview', 'analyzer', 'history', 'models']
function currentPage(): Page {
  const hash = window.location.hash.slice(1) as Page
  return pages.includes(hash) ? hash : 'overview'
}
function errorText(error: unknown): string {
  return error instanceof Error ? error.message : 'An unexpected error occurred.'
}
export function App() {
  const [page, setPage] = useState<Page>(currentPage)
  const [navOpen, setNavOpen] = useState(false)
  const [demo, setDemo] = useState(false)
  const [samples] = useState(() => demoHistory())
  const [initial] = useState(restoreHistory)
  const [entries, setEntries] = useState<HistoryEntry[]>(initial.entries)
  const [warning, setWarning] = useState(initial.warning)
  function clear() {
    try {
      if (!clearHistory(() => window.confirm('Delete all saved predictions from this browser?'))) return
      setEntries([]); setWarning(''); setResult(undefined)
    } catch { setWarning('Could not clear browser storage. Allow storage access and retry.') }
  }
  const [models, setModels] = useState<ModelInfo[]>([])
  const [connecting, setConnecting] = useState(false)
  const [analyzing, setAnalyzing] = useState(false)
  const [connectionError, setConnectionError] = useState('')
  const [analysisError, setAnalysisError] = useState('')
  const [result, setResult] = useState<Prediction>()
  useEffect(() => {
    const update = () => { setPage(currentPage()); setNavOpen(false) }
    window.addEventListener('hashchange', update)
    return () => window.removeEventListener('hashchange', update)
  }, [])
  function navigate(next: Page) { window.location.hash = next; setPage(next) }
  async function connect() {
    setModels([]); setConnecting(true); setConnectionError('')
    try {
      await health()
      const available = await fetchModels()
      setModels(available); setAnalysisError('')
    } catch (error) { setConnectionError(errorText(error)) }
    finally { setConnecting(false) }
  }
  const started = useRef(false)
  useEffect(() => {
    if (started.current) return
    started.current = true
    void connect()
  }, [])
  function toggleMode() {
    setConnectionError(''); setAnalysisError(''); setResult(undefined)
    if (demo) { setDemo(false); void connect() }
    else setDemo(true)
  }
  async function analyze(text: string, model: string) {
    setAnalyzing(true); setAnalysisError(''); setResult(undefined)
    try {
      const prediction = await predict(text, model)
      setResult(prediction)
      const next = [{ ...prediction, text: text.trim(), id: crypto.randomUUID(), timestamp: new Date().toISOString() }, ...entries].slice(0, limit)
      setEntries(next); setWarning(saveHistory(next))
    } catch (error) {
      if (error instanceof ApiError && error.status === 503) {
        setModels(items => items.map(m => m.name === model ? { ...m, available: false } : m))
      }
      setAnalysisError(errorText(error))
    }
    finally { setAnalyzing(false) }
  }
  const visible = demo ? samples : entries
  const visibleModels = demo ? [demoModel] : models
  return <div className="app-shell">
    <Sidebar page={page} navigate={navigate} open={navOpen} close={() => setNavOpen(false)} demo={demo} />
    <div className="main-shell">
      <Topbar page={page} demo={demo} toggleMode={toggleMode} busy={connecting || analyzing} openNav={() => setNavOpen(true)} />
      <main className="content">
        {!demo && <div className="sync">
          <span role="status">{connecting ? 'Checking API…' : connectionError ? 'API unavailable' :
            models.length ? models.filter(m => m.available).length + ' of ' + models.length + ' models available' : 'No models returned'}</span>
          <button className="mode-button" disabled={connecting || analyzing} onClick={connect}>Refresh models</button>
        </div>}
        {!demo && warning && <p role="status" className="notice">{warning}</p>}
        {connectionError && <div className="error-message" role="alert">{connectionError}</div>}
        {page === 'overview' && <Overview entries={visible} model={visibleModels[0]} demo={demo} navigate={navigate} />}
        {page === 'analyzer' && <Analyzer models={visibleModels} analyze={(text, model) => void analyze(text, model)}
          busy={analyzing} error={analysisError} result={result} demo={demo} />}
        {page === 'history' && <>
          <PageHeading title="Prediction history" description={demo ? 'Illustrative predictions for the demo workspace.' : 'Up to 200 predictions saved in this browser, including input text.'} />
          <section className="panel recent-panel"><div className="panel-heading"><div><h2>Recent predictions</h2><p>{visible.length} records</p></div>
            {!demo && <button className="mode-button" disabled={analyzing || (!entries.length && !warning)} onClick={clear}>Clear history</button>}</div>
            <HistoryTable entries={visible} /></section>
        </>}
        {page === 'models' && <Models models={visibleModels} demo={demo} />}
      </main>
    </div>
  </div>
}
