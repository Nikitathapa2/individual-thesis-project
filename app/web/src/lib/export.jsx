import { createContext, useCallback, useContext, useEffect, useState } from 'react'

/**
 * A tiny registry so the global "Export" button in the topbar can export
 * whatever the currently visible view chooses to expose. A view calls
 * useRegisterExport({ label, rows }) and the button downloads it as CSV.
 */
const ExportContext = createContext(null)

export function ExportProvider({ children }) {
  const [handler, setHandler] = useState(null)
  return (
    <ExportContext.Provider value={{ handler, setHandler }}>
      {children}
    </ExportContext.Provider>
  )
}

export function useExporter() {
  const ctx = useContext(ExportContext)
  return ctx?.handler ?? null
}

/**
 * Register the active view's export payload.
 *   name  — file name stem, e.g. "news-feed"
 *   rows  — array of flat objects (keys become CSV columns)
 * Pass an empty/null rows to disable the button for this view.
 */
export function useRegisterExport(name, rows) {
  const ctx = useContext(ExportContext)
  const setHandler = ctx?.setHandler

  const len = rows?.length ?? 0
  useEffect(() => {
    if (!setHandler) return undefined
    if (len === 0) { setHandler(null); return () => setHandler(null) }
    setHandler({ name, run: () => downloadCsv(name, rows) })
    return () => setHandler(null)
    // rows is intentionally excluded: we re-register on count/name changes only.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [setHandler, name, len])
}

export function downloadCsv(name, rows) {
  if (!rows || rows.length === 0) return
  const cols = Object.keys(rows[0])
  const esc = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`
  const csv = [cols.join(','), ...rows.map((r) => cols.map((c) => esc(r[c])).join(','))].join('\n')
  const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }))
  const a = document.createElement('a')
  a.href = url
  a.download = `sentira-${name}-${new Date().toISOString().slice(0, 10)}.csv`
  a.click()
  URL.revokeObjectURL(url)
}
