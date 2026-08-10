import { useEffect, useState } from 'react'
import {
  ScanSearch, LayoutDashboard, ListFilter, Clapperboard, Cpu,
} from 'lucide-react'

import Sidebar from './components/Sidebar'
import Topbar from './components/Topbar'
import CommandPalette from './components/CommandPalette'
import { ExportProvider } from './lib/export'
import { useTheme } from './lib/theme'
import { AuthProvider, useAuth } from './lib/auth'

import LiveClassifier from './views/LiveClassifier'
import Overview from './views/Overview'
import Browse from './views/Browse'
import Insights from './views/Insights'
import Models from './views/Models'
import Login from './views/Login'
import Signup from './views/Signup'
import Profile from './views/Profile'

const NAV = [
  { id: 'classify', label: 'Live classifier', icon: ScanSearch, view: LiveClassifier, group: 'Comment study' },
  { id: 'overview', label: 'Overview', icon: LayoutDashboard, view: Overview, group: 'Comment study' },
  { id: 'browse', label: 'Browse comments', icon: ListFilter, view: Browse, group: 'Comment study' },
  { id: 'insights', label: 'Insights', icon: Clapperboard, view: Insights, group: 'Comment study' },
  { id: 'models', label: 'Models', icon: Cpu, view: Models, group: 'Comment study' },
]

function Dashboard() {
  const [active, setActive] = useState('overview')
  const [paletteOpen, setPaletteOpen] = useState(false)
  const { theme, toggle } = useTheme()

  const isProfile = active === 'profile'
  const View = isProfile ? Profile : NAV.find((n) => n.id === active).view

  // Global ⌘K / Ctrl-K to open the command palette.
  useEffect(() => {
    const onKey = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setPaletteOpen((o) => !o)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  return (
    <ExportProvider>
      <div className="layout">
        <Sidebar nav={NAV} active={active} onSelect={setActive} />

        <div className="main">
          <Topbar
            active={active}
            nav={NAV}
            onOpenPalette={() => setPaletteOpen(true)}
            onOpenProfile={() => setActive('profile')}
            theme={theme}
            onToggleTheme={toggle}
          />

          <div className="viewport">
            <div className="view-wrap" key={active}>
              <View onBack={() => setActive('overview')} />
            </div>
          </div>
        </div>

        <CommandPalette
          open={paletteOpen}
          onClose={() => setPaletteOpen(false)}
          nav={NAV}
          onSelect={setActive}
        />
      </div>
    </ExportProvider>
  )
}

function Root() {
  const { authed, loading } = useAuth()
  const { theme, toggle } = useTheme()
  const [authView, setAuthView] = useState('login')

  if (loading) {
    return (
      <div className="auth">
        <div className="auth-loading">Loading…</div>
      </div>
    )
  }

  if (!authed) {
    return authView === 'signup'
      ? <Signup theme={theme} onToggleTheme={toggle} onSwitch={() => setAuthView('login')} />
      : <Login theme={theme} onToggleTheme={toggle} onSwitch={() => setAuthView('signup')} />
  }
  return <Dashboard />
}

export default function App() {
  return (
    <AuthProvider>
      <Root />
    </AuthProvider>
  )
}
