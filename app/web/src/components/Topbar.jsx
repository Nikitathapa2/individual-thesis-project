import { useEffect, useRef, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Search, Bell, Download, Sun, Moon, ChevronRight,
  User, LogOut, CheckCheck,
} from 'lucide-react'
import { useExporter } from '../lib/export'
import { useAuth } from '../lib/auth'

function useOutside(onClose) {
  const ref = useRef(null)
  useEffect(() => {
    const h = (e) => { if (ref.current && !ref.current.contains(e.target)) onClose() }
    document.addEventListener('mousedown', h)
    return () => document.removeEventListener('mousedown', h)
  }, [onClose])
  return ref
}

function Dropdown({ children }) {
  return (
    <motion.div
      className="menu"
      initial={{ opacity: 0, y: -6, scale: 0.98 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, y: -6, scale: 0.98 }}
      transition={{ duration: 0.14, ease: [0.22, 1, 0.36, 1] }}
    >
      {children}
    </motion.div>
  )
}

export default function Topbar({ active, nav, onOpenPalette, onOpenProfile, theme, onToggleTheme }) {
  const item = active === 'profile'
    ? { group: 'Account', label: 'Profile' }
    : nav.find((n) => n.id === active)
  const exporter = useExporter()
  const { account, initials, logout } = useAuth()
  const [menu, setMenu] = useState(null) // 'notif' | 'user' | null

  const openProfile = () => { setMenu(null); onOpenProfile() }

  const notifRef = useOutside(() => setMenu((m) => (m === 'notif' ? null : m)))
  const userRef = useOutside(() => setMenu((m) => (m === 'user' ? null : m)))

  return (
    <header className="topbar">
      <div className="crumb">
        <span className="crumb-eyebrow">{item?.group}</span>
        <ChevronRight size={14} className="crumb-sep" />
        <span className="crumb-page">{item?.label}</span>
      </div>

      <div className="topbar-spacer" />

      <button className="searchbtn" onClick={onOpenPalette} aria-label="Search">
        <Search size={15} />
        <span className="searchbtn-text">Search views…</span>
        <span className="kbd">⌘K</span>
      </button>

      <div ref={notifRef} style={{ position: 'relative' }}>
        <button
          className="icon-btn"
          onClick={() => setMenu((m) => (m === 'notif' ? null : 'notif'))}
          aria-label="Notifications"
        >
          <Bell size={18} />
        </button>
        <AnimatePresence>
          {menu === 'notif' && (
            <Dropdown>
              <div className="menu-head">
                Notifications
                <span style={{ fontSize: 11, color: 'var(--text-3)', fontWeight: 500 }}>
                  <CheckCheck size={12} style={{ verticalAlign: 'middle', marginRight: 3 }} />
                  caught up
                </span>
              </div>
              <div className="menu-empty">No new alerts.<br />Pipeline errors and spikes will appear here.</div>
            </Dropdown>
          )}
        </AnimatePresence>
      </div>

      <button
        className="icon-btn"
        onClick={() => exporter?.run()}
        disabled={!exporter}
        aria-label="Export current view"
        title={exporter ? `Export ${exporter.name} as CSV` : 'Nothing to export on this view'}
      >
        <Download size={18} />
      </button>

      <button className="icon-btn" onClick={onToggleTheme} aria-label="Toggle theme">
        {theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
      </button>

      <div className="topbar-divider" />

      <div ref={userRef} style={{ position: 'relative' }}>
        <button className="userchip" onClick={() => setMenu((m) => (m === 'user' ? null : 'user'))}>
          <span className="avatar">{initials}</span>
          <span style={{ textAlign: 'left' }}>
            <span className="userchip-name" style={{ display: 'block' }}>{account.name}</span>
            <span className="userchip-role">{account.role}</span>
          </span>
        </button>
        <AnimatePresence>
          {menu === 'user' && (
            <Dropdown>
              <div className="menu-head" style={{ flexDirection: 'column', alignItems: 'flex-start', gap: 2 }}>
                <span>{account.name}</span>
                <span style={{ fontSize: 11, color: 'var(--text-3)', fontWeight: 500 }}>{account.email}</span>
              </div>
              <div className="menu-sep" />
              <button className="menu-item" onClick={openProfile}><User size={15} /> Profile</button>
              <div className="menu-sep" />
              <button className="menu-item" onClick={logout}><LogOut size={15} /> Sign out</button>
            </Dropdown>
          )}
        </AnimatePresence>
      </div>
    </header>
  )
}
