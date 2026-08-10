import { useEffect, useMemo, useRef, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Search, CornerDownLeft } from 'lucide-react'

/**
 * ⌘K / Ctrl-K command palette for jumping between views.
 * Keeps navigation fast in a data-dense app without changing the sidebar.
 */
export default function CommandPalette({ open, onClose, nav, onSelect }) {
  const [q, setQ] = useState('')
  const [idx, setIdx] = useState(0)
  const inputRef = useRef(null)

  const results = useMemo(() => {
    const t = q.trim().toLowerCase()
    if (!t) return nav
    return nav.filter((n) =>
      n.label.toLowerCase().includes(t) || n.group.toLowerCase().includes(t))
  }, [q, nav])

  useEffect(() => { if (open) { setQ(''); setIdx(0); setTimeout(() => inputRef.current?.focus(), 20) } }, [open])
  useEffect(() => { setIdx(0) }, [q])

  const choose = (item) => { if (!item) return; onSelect(item.id); onClose() }

  const onKey = (e) => {
    if (e.key === 'ArrowDown') { e.preventDefault(); setIdx((i) => Math.min(i + 1, results.length - 1)) }
    else if (e.key === 'ArrowUp') { e.preventDefault(); setIdx((i) => Math.max(i - 1, 0)) }
    else if (e.key === 'Enter') { e.preventDefault(); choose(results[idx]) }
    else if (e.key === 'Escape') { e.preventDefault(); onClose() }
  }

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          className="cmdk-overlay"
          initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
          transition={{ duration: 0.14 }}
          onMouseDown={onClose}
        >
          <motion.div
            className="cmdk"
            initial={{ opacity: 0, scale: 0.97, y: -8 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.98, y: -6 }}
            transition={{ duration: 0.16, ease: [0.22, 1, 0.36, 1] }}
            onMouseDown={(e) => e.stopPropagation()}
            role="dialog" aria-modal="true" aria-label="Command menu"
          >
            <div className="cmdk-input-row">
              <Search size={18} />
              <input
                ref={inputRef}
                className="cmdk-input"
                style={{ flex: 1 }}
                placeholder="Jump to a view…"
                value={q}
                onChange={(e) => setQ(e.target.value)}
                onKeyDown={onKey}
              />
            </div>

            <div className="cmdk-list">
              {results.length === 0 && <div className="cmdk-empty">No views match “{q}”.</div>}
              {results.map((item, i) => {
                const Icon = item.icon
                return (
                  <div
                    key={item.id}
                    className="cmdk-item"
                    data-active={i === idx}
                    onMouseEnter={() => setIdx(i)}
                    onClick={() => choose(item)}
                  >
                    <Icon size={17} />
                    <span className="cmdk-item-name">{item.label}</span>
                    <span className="cmdk-item-group">{item.group}</span>
                  </div>
                )
              })}
            </div>

            <div className="cmdk-foot">
              <span><span className="kbd">↑↓</span>navigate</span>
              <span><span className="kbd"><CornerDownLeft size={9} style={{ verticalAlign: 'middle' }} /></span>open</span>
              <span><span className="kbd">esc</span>close</span>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
