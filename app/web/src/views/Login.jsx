import { useState } from 'react'
import { motion } from 'framer-motion'
import { Mail, Lock, Eye, EyeOff, LogIn, Sun, Moon, ShieldCheck } from 'lucide-react'
import { LogoMark } from '../components/Logo'
import { useAuth } from '../lib/auth'

export default function Login({ theme, onToggleTheme, onSwitch }) {
  const { login } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [show, setShow] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    if (!email.trim() || !password) {
      setError('Please enter your email and password.')
      return
    }
    setBusy(true)
    const res = await login(email, password)
    if (!res.ok) {
      setError(res.error)
      setBusy(false)
    }
    // On success the app re-renders into the dashboard; nothing else to do.
  }

  return (
    <div className="auth">
      <button
        className="icon-btn auth-theme"
        onClick={onToggleTheme}
        aria-label="Toggle theme"
      >
        {theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
      </button>

      <div className="auth-split">
        {/* Brand / marketing panel */}
        <aside className="auth-aside">
          <div className="auth-brand">
            <div className="auth-brand-mark"><LogoMark size={26} /></div>
            <div>
              <div className="auth-brand-title">Sentira</div>
              <div className="auth-brand-sub">Civic Signal Intelligence</div>
            </div>
          </div>
          <h1 className="auth-tagline">
            Detect and monitor protest signals in code-mixed Nepali discourse.
          </h1>
          <p className="auth-lede">
            A live dashboard over the trained MuRIL classifier — comment study,
            news monitoring, protest maps and model evidence in one place.
          </p>
          <ul className="auth-points">
            <li><ShieldCheck size={16} /> Leakage-safe evaluation on a held-out test set</li>
            <li><ShieldCheck size={16} /> MuRIL + lexicon news pipeline, refreshed every 20 min</li>
            <li><ShieldCheck size={16} /> Transparent model comparison with confidence intervals</li>
          </ul>
        </aside>

        {/* Sign-in form */}
        <motion.div
          className="auth-card"
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.28, ease: [0.22, 1, 0.36, 1] }}
        >
          <div className="auth-card-head">
            <h2>Sign in</h2>
            <p>Welcome back. Enter your credentials to continue.</p>
          </div>

          <form onSubmit={submit} className="auth-form" noValidate>
            <label className="auth-field">
              <span>Email</span>
              <div className="auth-input">
                <Mail size={16} />
                <input
                  type="email"
                  autoComplete="username"
                  placeholder="you@example.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  autoFocus
                />
              </div>
            </label>

            <label className="auth-field">
              <span>Password</span>
              <div className="auth-input">
                <Lock size={16} />
                <input
                  type={show ? 'text' : 'password'}
                  autoComplete="current-password"
                  placeholder="••••••••"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
                <button
                  type="button"
                  className="auth-eye"
                  onClick={() => setShow((s) => !s)}
                  aria-label={show ? 'Hide password' : 'Show password'}
                >
                  {show ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </label>

            {error && <div className="auth-error">{error}</div>}

            <button type="submit" className="btn auth-submit" disabled={busy}>
              <LogIn size={16} />
              {busy ? 'Signing in…' : 'Sign in'}
            </button>
          </form>

          <p className="auth-switch">
            Don&apos;t have an account?{' '}
            <button type="button" className="auth-link" onClick={onSwitch}>Create one</button>
          </p>

          
        </motion.div>
      </div>
    </div>
  )
}
