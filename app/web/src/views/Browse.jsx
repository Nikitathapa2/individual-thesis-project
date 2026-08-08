import { useEffect, useState } from 'react'
import { Download, Search } from 'lucide-react'
import { getComments } from '../api'
import DataTable from '../components/DataTable'
import { useRegisterExport, downloadCsv } from '../lib/export'

const toRows = (comments) => comments.map((c) => ({
  text: c.text,
  label: c.pred === 1 ? 'protest' : 'non-protest',
  protest_prob: c.protest_prob,
  like_count: c.like_count,
  published_at: c.published_at,
}))

export default function Browse() {
  const [kind, setKind] = useState('all')
  const [sort, setSort] = useState('prob')
  const [q, setQ] = useState('')
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)

  const load = () => {
    setLoading(true)
    getComments(kind, q, sort).then(setData).finally(() => setLoading(false))
  }
  useEffect(load, [kind, sort])           // refetch on filter/sort change

  const comments = data?.comments ?? []
  useRegisterExport('comments', toRows(comments))

  return (
    <>
      <header className="page-head">
        <h1 className="page-title">Browse comments</h1>
        <p className="page-sub">Every classified comment — filter, search, sort, and export.</p>
      </header>

      <div className="card">
        <div className="row" style={{ marginBottom: 'var(--s4)' }}>
          <select value={kind} onChange={(e) => setKind(e.target.value)} style={{ maxWidth: 180 }}>
            <option value="all">All comments</option>
            <option value="protest">Protest only</option>
            <option value="non">Non-protest only</option>
          </select>
          <select value={sort} onChange={(e) => setSort(e.target.value)} style={{ maxWidth: 210 }}>
            <option value="prob">Rank by protest probability</option>
            <option value="likes">Rank by likes</option>
          </select>
          <div style={{ position: 'relative', flex: 1, minWidth: 200 }}>
            <Search size={15} style={{ position: 'absolute', left: 11, top: 11, color: 'var(--text-3)' }} />
            <input type="text" placeholder="Search comment text…" value={q}
              onChange={(e) => setQ(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && load()}
              style={{ paddingLeft: 33 }} />
          </div>
          <button className="btn btn-ghost" onClick={() => downloadCsv('comments', toRows(comments))} disabled={!comments.length}>
            <Download size={16} /> Export CSV
          </button>
        </div>

        <div className="muted" style={{ marginBottom: 'var(--s3)', fontSize: 13 }}>
          {loading ? 'Loading…' : data ? `${data.count.toLocaleString()} matching (showing up to 200)` : ''}
        </div>

        <DataTable
          data={comments}
          pageSize={12}
          empty={loading ? 'Loading…' : 'No comments match your filters.'}
          columns={[
            { key: 'text', header: 'Comment', cellClass: 'cell-text', render: (c) => c.text },
            {
              key: 'pred', header: 'Label', sortable: true, width: 120,
              sortValue: (c) => c.pred,
              render: (c) => (
                <span className={`badge ${c.pred === 1 ? 'badge-protest' : 'badge-non'}`}>
                  {c.pred === 1 ? 'Protest' : 'Non'}
                </span>
              ),
            },
            {
              key: 'protest_prob', header: 'Prob.', sortable: true, align: 'right', width: 90, cellClass: 'tnum',
              render: (c) => `${Math.round(c.protest_prob * 100)}%`,
            },
            {
              key: 'like_count', header: 'Likes', sortable: true, align: 'right', width: 90, cellClass: 'tnum',
              render: (c) => (c.like_count ?? 0).toLocaleString(),
            },
          ]}
        />
      </div>
    </>
  )
}
