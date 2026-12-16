import { Icon, type IconName } from './Icon'
export type Page = 'overview' | 'analyzer' | 'history' | 'models'
const links: { id: Page; label: string; icon: IconName }[] = [
  { id: 'overview', label: 'Overview', icon: 'grid' },
  { id: 'analyzer', label: 'Sentiment analyzer', icon: 'scan' },
  { id: 'history', label: 'Prediction history', icon: 'history' },
  { id: 'models', label: 'Model overview', icon: 'layers' },
]
export function Sidebar({ page, navigate, open, close, demo }: {
  page: Page; navigate: (page: Page) => void; open: boolean; close: () => void; demo: boolean
}) {
  return <>
    {open && <button className="nav-backdrop" aria-label="Close navigation" onClick={close} />}
    <aside className={'sidebar' + (open ? ' sidebar-open' : '')}>
      <div className="brand">
        <div className="brand-mark"><Icon name="activity" size={27} /></div>
        <div><strong>Sentiment<span>Studio</span></strong><small>ML ANALYTICS</small></div>
        <button className="mobile-close" onClick={close} aria-label="Close navigation">×</button>
      </div>
      <div className="nav-label">WORKSPACE</div>
      <nav aria-label="Workspace navigation">
        {links.map(link => <button key={link.id} className={'nav-link' + (page === link.id ? ' selected' : '')}
          aria-current={page === link.id ? 'page' : undefined} onClick={() => { navigate(link.id); close() }}>
          <Icon name={link.icon} size={20} /><span>{link.label}</span>
          {page === link.id && <span className="nav-indicator" />}
        </button>)}
      </nav>
      <div className="sidebar-bottom">
        <div className="environment">
          <div className="environment-icon"><Icon name="activity" size={19} /></div>
          <div><strong>Environment</strong><small><i className={'dot ' + (demo ? 'amber' : 'green')} />{demo ? 'Demo workspace' : 'Live workspace'}</small></div>
        </div>
        <div className="sidebar-foot">Sentiment Studio <span>v1.0</span></div>
      </div>
    </aside>
  </>
}
export function Topbar({ page, demo, toggleMode, busy, openNav }: {
  page: Page; demo: boolean; toggleMode: () => void; busy: boolean; openNav: () => void
}) {
  return <header className="topbar">
    <button className="menu-button" aria-label="Open navigation" onClick={openNav}><Icon name="menu" /></button>
    <div className="breadcrumbs"><span>Workspace</span><Icon name="chevron" size={15} /><strong>{links.find(l => l.id === page)?.label}</strong></div>
    <div className="top-actions">
      <span className="mode-pill"><i className={'dot ' + (demo ? 'amber' : 'green')} />{demo ? 'Demo data' : 'Live data'}</span>
      <button className="mode-button" disabled={busy} onClick={toggleMode}>
        <Icon name={demo ? 'activity' : 'layers'} size={16} />{busy ? 'Connecting…' : demo ? 'Connect API' : 'View demo'}
      </button>
    </div>
  </header>
}
export function PageHeading({ title, description }: { title: string; description: string }) {
  return <div className="page-heading"><h1>{title}</h1><p>{description}</p></div>
}
export function SentimentBadge({ sentiment }: { sentiment: 'positive' | 'negative' }) {
  return <span className={'sentiment-badge ' + sentiment}><i className="dot" />{sentiment === 'positive' ? 'Positive' : 'Negative'}</span>
}
