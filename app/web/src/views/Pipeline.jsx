import { useEffect, useState } from 'react'
import { Loader2, RefreshCw, Play } from 'lucide-react'
import { getNewsSources, getNewsRuns, getNewsLogs, refreshNews } from '../api'
import DataTable from '../components/DataTable'
import { useRegisterExport } from '../lib/export'

export default function Pipeline() {
  const [sources, setSources] = useState([])
  const [runs, setRuns] = useState([])
  const [logs, setLogs] = useState([])
  const [loading, setLoading] = useState(true)
  const [running, setRunning] = useState(false)

  const load = () => {
    setLoading(true)
    Promise.all([
      getNewsSources().then((d) => setSources(d.sources)).catch(() => {}),
      getNewsRuns(30).then((d) => setRuns(d.runs)).catch(() => {}),
      getNewsLogs(120).then((d) => setLogs(d.logs)).catch(() => {}),
    ]).finally(() => setLoading(false))
  }
  useEffect(load, [])

  useRegisterExport('pipeline-runs', runs)

  const runNow = async () => {
    setRunning(true)
    try { await refreshNews() } catch { /* ignore */ }
    setTimeout(() => { setRunning(false); load() }, 5000)
  }

  if (loading) return <div className="center"><Loader2 className="spin" /> Loading pipeline…</div>

  return (
    <>
      <header className="page-head">
        <h1 className="page-title">Pipeline</h1>
        <p className="page-sub">
          Sources, scheduled runs, and the processing audit log. The backend fetches on a
          timer; trigger a pass now with the button.
        </p>
      </header>

      <div className="row" style={{ marginBottom: 'var(--s4)' }}>
        <button className="btn" onClick={runNow} disabled={running}>
          {running ? <><RefreshCw size={16} className="spin" /> Running…</>
            : <><Play size={16} /> Run pipeline now</>}
        </button>
        <button className="btn btn-ghost" onClick={load}>Reload</button>
      </div>

      <div className="card">
        <h3 className="card-title">Sources</h3>
        <DataTable
          data={sources}
          pageSize={8}
          empty="No sources configured."
          initial={{ key: 'article_count', dir: 'desc' }}
          columns={[
            { key: 'name', header: 'Name', sortable: true, cellClass: 'cell-text' },
            { key: 'kind', header: 'Kind', width: 130, render: (s) => <span className="badge badge-neutral no-dot">{s.kind}</span> },
            { key: 'language', header: 'Lang', width: 90, render: (s) => s.language || '—' },
            { key: 'article_count', header: 'Articles', sortable: true, align: 'right', width: 110, cellClass: 'tnum' },
          ]}
        />
      </div>

      <div className="card" style={{ marginTop: 'var(--s5)' }}>
        <h3 className="card-title">Recent pipeline runs</h3>
        <DataTable
          data={runs}
          pageSize={8}
          empty="No runs yet."
          columns={[
            { key: 'started_at', header: 'Started (UTC)', sortable: true, render: (r) => (r.started_at || '').slice(0, 16).replace('T', ' ') },
            { key: 'trigger', header: 'Trigger', width: 110 },
            { key: 'fetched', header: 'Fetched', sortable: true, align: 'right', width: 90, cellClass: 'tnum' },
            { key: 'new_articles', header: 'New', sortable: true, align: 'right', width: 80, cellClass: 'tnum' },
            { key: 'classified', header: 'Classified', sortable: true, align: 'right', width: 100, cellClass: 'tnum' },
            { key: 'protest_found', header: 'Protest', sortable: true, align: 'right', width: 90, cellClass: 'tnum' },
            {
              key: 'errors', header: 'Errors', sortable: true, align: 'right', width: 90,
              render: (r) => (r.errors > 0 ? <span className="badge badge-protest">{r.errors}</span> : <span className="tnum">0</span>),
            },
          ]}
        />
      </div>

      <div className="card" style={{ marginTop: 'var(--s5)' }}>
        <h3 className="card-title">Processing log</h3>
        <DataTable
          data={logs}
          pageSize={12}
          empty="No log entries."
          maxHeight={360}
          columns={[
            { key: 'created_at', header: 'Time', width: 90, render: (l) => (l.created_at || '').slice(11, 19) },
            { key: 'stage', header: 'Stage', sortable: true, width: 140 },
            {
              key: 'status', header: 'Status', width: 120,
              render: (l) => <span className={`badge ${l.status === 'failed' ? 'badge-protest' : 'badge-non'}`}>{l.status}</span>,
            },
            { key: 'message', header: 'Message', cellClass: 'cell-text' },
          ]}
        />
      </div>
    </>
  )
}
