import { useEffect, useState } from 'react'
import { Loader2, Search, RefreshCw, ExternalLink, MapPin } from 'lucide-react'
import { searchNews, refreshNews } from '../api'
import { useRegisterExport } from '../lib/export'

const KINDS = [
  { id: '', label: 'All news' },
  { id: 'protest', label: 'Protest only' },
  { id: 'non-protest', label: 'Non-protest' },
]

function Pct({ value }) {
  if (value == null) return <span className="muted">—</span>
  return `${Math.round(value * 100)}%`
}

export default function NewsFeed() {
  const [kind, setKind] = useState('')
  const [q, setQ] = useState('')
  const [location, setLocation] = useState('')
  const [source, setSource] = useState('')
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [refreshing, setRefreshing] = useState(false)

  const load = () => {
    setLoading(true)
    searchNews({ kind, q, location, source, limit: 100 })
      .then(setData).catch(() => setData({ articles: [] }))
      .finally(() => setLoading(false))
  }
  useEffect(load, [kind])   // eslint-disable-line react-hooks/exhaustive-deps

  const triggerRefresh = async () => {
    setRefreshing(true)
    try { await refreshNews() } catch { /* ignore */ }
    // give the background pass a moment, then reload
    setTimeout(() => { setRefreshing(false); load() }, 4000)
  }

  const articles = data?.articles ?? []

  useRegisterExport('news-feed', articles.map((a) => ({
    title: a.title,
    source: a.source_name || '',
    published_at: a.published_at || '',
    label: a.classification?.label || 'pending',
    protest_prob: a.classification?.protest_prob ?? '',
    location: a.event?.location || '',
    url: a.url,
  })))

  return (
    <>
      <header className="page-head">
        <h1 className="page-title">News feed</h1>
        <p className="page-sub">
          Auto-ingested Nepal news, classified Protest / Non-protest by MuRIL + lexicon.
        </p>
      </header>

      <div className="card">
        <div className="row" style={{ marginBottom: 'var(--s4)', flexWrap: 'wrap' }}>
          <select value={kind} onChange={(e) => setKind(e.target.value)} style={{ maxWidth: 160 }}>
            {KINDS.map((k) => <option key={k.id} value={k.id}>{k.label}</option>)}
          </select>
          <div style={{ position: 'relative', flex: 1, minWidth: 180 }}>
            <Search size={15} style={{ position: 'absolute', left: 10, top: 11, color: 'var(--faint)' }} />
            <input type="text" placeholder="Search headline / text…" value={q}
              onChange={(e) => setQ(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && load()} style={{ paddingLeft: 32 }} />
          </div>
          <input type="text" placeholder="Location" value={location}
            onChange={(e) => setLocation(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && load()} style={{ maxWidth: 130 }} />
          <input type="text" placeholder="Source" value={source}
            onChange={(e) => setSource(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && load()} style={{ maxWidth: 130 }} />
          <button className="btn btn-ghost" onClick={load}>Apply</button>
          <button className="btn btn-ghost" onClick={triggerRefresh} disabled={refreshing}>
            <RefreshCw size={16} className={refreshing ? 'spin' : ''} /> Refresh
          </button>
        </div>

        <div className="muted" style={{ marginBottom: 'var(--s3)', fontSize: 13 }}>
          {loading ? 'Loading…'
            : refreshing ? 'Fetching fresh news in the background…'
            : `${articles.length} article(s)`}
        </div>

        <div className="news-list">
          {articles.map((a) => {
            const c = a.classification
            const isProtest = c?.label === 'protest'
            return (
              <article key={a.id} className="news-item">
                <div className="news-main">
                  <div className="news-top">
                    <span className={`badge ${isProtest ? 'badge-protest' : 'badge-non'}`}>
                      {isProtest ? 'Protest' : c ? 'Non-protest' : 'Pending'}
                    </span>
                    <span className="news-source">{a.source_name || 'Unknown'}</span>
                    <span className="news-date">{(a.published_at || '').slice(0, 10)}</span>
                    {c && <span className="news-conf">conf {Math.round(c.confidence * 100)}%</span>}
                  </div>
                  <a href={a.url} target="_blank" rel="noreferrer" className="news-title">
                    {a.title} <ExternalLink size={13} />
                  </a>
                  <p className="news-desc">{a.description}</p>
                  {a.event && (
                    <div className="news-tags">
                      {a.event.location && <span className="tag"><MapPin size={11} /> {a.event.location}</span>}
                      {a.event.protest_type && <span className="tag">{a.event.protest_type}</span>}
                      {a.event.violence_level && a.event.violence_level !== 'unknown' &&
                        <span className={`tag tag-${a.event.violence_level}`}>{a.event.violence_level}</span>}
                      {a.event.main_issue && <span className="tag">{a.event.main_issue}</span>}
                      {(a.event.parties || []).slice(0, 2).map((p) => <span key={p} className="tag">{p}</span>)}
                    </div>
                  )}
                  {c?.keywords?.length > 0 && (
                    <div className="news-kw">keywords: {c.keywords.slice(0, 6).join(', ')}</div>
                  )}
                </div>
                <div className="news-prob">
                  <div className="news-prob-val"><Pct value={c?.protest_prob} /></div>
                  <div className="news-prob-lbl">protest</div>
                </div>
              </article>
            )
          })}
          {!loading && articles.length === 0 && (
            <div className="center muted" style={{ padding: 'var(--s6)' }}>
              No articles yet. Hit <b style={{ margin: '0 4px' }}>Refresh</b> to run the pipeline,
              or start the backend so the scheduler fills the feed.
            </div>
          )}
        </div>
      </div>
    </>
  )
}
