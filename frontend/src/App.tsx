import { useEffect, useState } from 'react'
import { Sidebar, Topbar, PageHeading, type Page } from './components/Chrome'
import { Overview, HistoryTable } from './components/Overview'
import { Analyzer } from './components/Analyzer'
import { Models } from './components/Models'
import { health, models as fetchModels, predict } from './lib/api'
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
  const [demo, setDemo] = useState(true)
  const [samples] = useState(() => demoHistory())
  const [entries, setEntries] = useState<HistoryEntry[]>([])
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
    setConnecting(true); setConnectionError('')
    try {
      await health()
      const available = await fetchModels()
      setModels(available); setDemo(false)
    } catch (error) { setConnectionError(errorText(error)) }
    finally { setConnecting(false) }
  }
  function toggleMode() {
    setConnectionError(''); setAnalysisError(''); setResult(undefined)
    if (demo) void connect()
    else setDemo(true)
  }
  async function analyze(text: string, model: string) {
    setAnalyzing(true); setAnalysisError(''); setResult(undefined)
    try {
      const prediction = await predict(text, model)
      setResult(prediction)
      setEntries(old => [{ ...prediction, text: text.trim(), id: crypto.randomUUID(), timestamp: new Date().toISOString() }, ...old].slice(0, 200))
      setDemo(false)
      if (!models.length) {
        try { setModels(await fetchModels()) } catch { /* Prediction remains valid if metadata is unavailable. */ }
      }
    } catch (error) { setAnalysisError(errorText(error)) }
    finally { setAnalyzing(false) }
  }
  const visible = demo ? samples : entries
  const visibleModels = demo ? [demoModel] : models
  return <div className="app-shell">
    <Sidebar page={page} navigate={navigate} open={navOpen} close={() => setNavOpen(false)} demo={demo} />
    <div className="main-shell">
      <Topbar page={page} demo={demo} toggleMode={toggleMode} busy={connecting || analyzing} openNav={() => setNavOpen(true)} />
      <main className="content">
        {connectionError && <div className="error-message" role="alert">{connectionError} <button onClick={() => setConnectionError('')}>Dismiss</button></div>}
        {page === 'overview' && <Overview entries={visible} model={visibleModels[0]} demo={demo} navigate={navigate} />}
        {page === 'analyzer' && <Analyzer models={visibleModels} analyze={(text, model) => void analyze(text, model)}
          busy={analyzing} error={analysisError} result={result} demo={demo} />}
        {page === 'history' && <>
          <PageHeading title="Prediction history" description={demo ? 'Illustrative predictions for the demo workspace.' : 'Predictions from this browser session, up to 200 records.'} />
          <section className="panel recent-panel"><div className="panel-heading"><div><h2>Recent predictions</h2><p>{visible.length} records</p></div></div>
            <HistoryTable entries={visible} /></section>
        </>}
        {page === 'models' && <Models models={visibleModels} demo={demo} />}
      </main>
    </div>
  </div>
}
