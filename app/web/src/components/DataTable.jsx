import { useMemo, useState } from 'react'
import { ChevronsUpDown, ChevronUp, ChevronDown, ChevronLeft, ChevronRight } from 'lucide-react'

/**
 * Reusable data table with client-side sorting, sticky header and pagination.
 *
 *   columns: [{
 *     key, header, align?, sortable?, width?,
 *     render?: (row) => node,           // custom cell
 *     sortValue?: (row) => number|string // value used for sorting
 *   }]
 *   data:      array of row objects
 *   pageSize:  rows per page (default 10; 0 = no pagination)
 *   initial:   { key, dir } starting sort
 *   maxHeight: scroll container height
 */
export default function DataTable({ columns, data, pageSize = 10, initial, empty = 'No rows.', maxHeight = 560 }) {
  const [sort, setSort] = useState(initial ?? null)
  const [page, setPage] = useState(0)

  const sorted = useMemo(() => {
    if (!sort) return data
    const col = columns.find((c) => c.key === sort.key)
    if (!col) return data
    const val = col.sortValue ?? ((r) => r[col.key])
    const dir = sort.dir === 'asc' ? 1 : -1
    return [...data].sort((a, b) => {
      const av = val(a), bv = val(b)
      if (av == null) return 1
      if (bv == null) return -1
      if (typeof av === 'number' && typeof bv === 'number') return (av - bv) * dir
      return String(av).localeCompare(String(bv)) * dir
    })
  }, [data, sort, columns])

  const pages = pageSize > 0 ? Math.max(1, Math.ceil(sorted.length / pageSize)) : 1
  const cur = Math.min(page, pages - 1)
  const rows = pageSize > 0 ? sorted.slice(cur * pageSize, cur * pageSize + pageSize) : sorted

  const toggleSort = (key) =>
    setSort((s) => (s?.key === key ? { key, dir: s.dir === 'asc' ? 'desc' : 'asc' } : { key, dir: 'desc' }))

  return (
    <>
      <div className="table-wrap" style={{ maxHeight }}>
        <table className="table">
          <thead>
            <tr>
              {columns.map((c) => {
                const isSorted = sort?.key === c.key
                const Arrow = !isSorted ? ChevronsUpDown : sort.dir === 'asc' ? ChevronUp : ChevronDown
                return (
                  <th
                    key={c.key}
                    className={c.sortable ? `th-sort ${isSorted ? 'sorted' : ''}` : ''}
                    style={{ width: c.width, textAlign: c.align || 'left' }}
                    onClick={c.sortable ? () => toggleSort(c.key) : undefined}
                    aria-sort={isSorted ? (sort.dir === 'asc' ? 'ascending' : 'descending') : undefined}
                  >
                    <span className="th-inner" style={{ justifyContent: c.align === 'right' ? 'flex-end' : 'flex-start' }}>
                      {c.header}
                      {c.sortable && <Arrow size={13} />}
                    </span>
                  </th>
                )
              })}
            </tr>
          </thead>
          <tbody>
            {rows.map((row, i) => (
              <tr key={row.id ?? i}>
                {columns.map((c) => (
                  <td key={c.key} style={{ textAlign: c.align || 'left' }} className={c.cellClass}>
                    {c.render ? c.render(row) : row[c.key]}
                  </td>
                ))}
              </tr>
            ))}
            {rows.length === 0 && (
              <tr><td colSpan={columns.length} className="muted" style={{ textAlign: 'center', padding: 28 }}>{empty}</td></tr>
            )}
          </tbody>
        </table>
      </div>

      {pageSize > 0 && sorted.length > pageSize && (
        <div className="pager">
          <span className="pager-info">
            {cur * pageSize + 1}–{Math.min((cur + 1) * pageSize, sorted.length)} of {sorted.length.toLocaleString()}
          </span>
          <div className="pager-ctrl">
            <button className="pager-btn" onClick={() => setPage(cur - 1)} disabled={cur === 0} aria-label="Previous page">
              <ChevronLeft size={15} />
            </button>
            {pageWindow(cur, pages).map((p, i) =>
              p === '…'
                ? <span key={`e${i}`} className="pager-info" style={{ padding: '0 2px' }}>…</span>
                : <button key={p} className={`pager-btn ${p === cur ? 'active' : ''}`} onClick={() => setPage(p)}>{p + 1}</button>,
            )}
            <button className="pager-btn" onClick={() => setPage(cur + 1)} disabled={cur >= pages - 1} aria-label="Next page">
              <ChevronRight size={15} />
            </button>
          </div>
        </div>
      )}
    </>
  )
}

// Compact page list: 0 1 2 … last
function pageWindow(cur, pages) {
  if (pages <= 7) return [...Array(pages).keys()]
  const out = new Set([0, pages - 1, cur, cur - 1, cur + 1])
  const list = [...out].filter((p) => p >= 0 && p < pages).sort((a, b) => a - b)
  const res = []
  for (let i = 0; i < list.length; i++) {
    res.push(list[i])
    if (i < list.length - 1 && list[i + 1] - list[i] > 1) res.push('…')
  }
  return res
}
