import { useState } from 'react'
import { motion } from 'framer-motion'
import { User, Mail, Lock, Eye, EyeOff, UserPlus, Sun, Moon, ShieldCheck } from 'lucide-react'
import { LogoMark } from '../components/Logo'
import { useAuth } from '../lib/auth'

export default function Signup({ theme, onToggleTheme, onSwitch }) {
  const { signup } = useAuth()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [role, setRole] = useState('Analyst')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [show, setShow] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    if (!name.trim() || !email.trim() || !password) {
      setError('Please fill in your name, email and password.')
      return
    }
    if (password.length < 6) {
      setError('Password must be at least 6 characters.')
      return
    }
    if (password !== confirm) {
      setError('Passwords do not match.')
      return
    }
    setBusy(true)
    const res = await signup({ name, email, role, password })
    if (!res.ok) {
      setError(res.error)
      setBusy(false)
    }
    // On success the app re-renders into the dashboard.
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
        <aside className="auth-aside">
          <div className="auth-brand">
            <div className="auth-brand-mark"><LogoMark size={26} /></div>
            <div>
              <div className="auth-brand-title">Sentira</div>
              <div className="auth-brand-sub">Civic Signal Intelligence</div>
            </div>
          </div>
          <h1 className="auth-tagline">
            Create an account to explore the protest intelligence dashboard.
          </h1>
          <p className="auth-lede">
            Your account is stored securely in the project&apos;s local database
            with a hashed password — nothing leaves your machine.
          </p>
          <ul className="auth-points">
            <li><ShieldCheck size={16} /> Passwords hashed with bcrypt, never stored in plain text</li>
            <li><ShieldCheck size={16} /> Sessions backed by MongoDB and a bearer token</li>
            <li><ShieldCheck size={16} /> Edit your profile any time from the dashboard</li>
          </ul>
        </aside>

        <motion.div
          className="auth-card"
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.28, ease: [0.22, 1, 0.36, 1] }}
        >
          <div className="auth-card-head">
            <h2>Create account</h2>
            <p>Just a few details to get you started.</p>
          </div>

          <form onSubmit={submit} className="auth-form" noValidate>
            <label className="auth-field">
              <span>Full name</span>
              <div className="auth-input">
                <User size={16} />
                <input
                  type="text"
                  placeholder="Nikita Thapa"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  autoFocus
                />
              </div>
            </label>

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
                />
              </div>
            </label>

            <label className="auth-field">
              <span>Role</span>
              <div className="auth-input">
                <ShieldCheck size={16} />
                <input
                  type="text"
                  placeholder="Analyst"
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                />
              </div>
            </label>

            <label className="auth-field">
              <span>Password</span>
              <div className="auth-input">
                <Lock size={16} />
                <input
                  type={show ? 'text' : 'password'}
                  autoComplete="new-password"
                  placeholder="At least 6 characters"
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

            <label className="auth-field">
              <span>Confirm password</span>
              <div className="auth-input">
                <Lock size={16} />
                <input
                  type={show ? 'text' : 'password'}
                  autoComplete="new-password"
                  placeholder="Re-enter your password"
                  value={confirm}
                  onChange={(e) => setConfirm(e.target.value)}
                />
              </div>
            </label>

            {error && <div className="auth-error">{error}</div>}

            <button type="submit" className="btn auth-submit" disabled={busy}>
              <UserPlus size={16} />
              {busy ? 'Creating account…' : 'Create account'}
            </button>
          </form>

          <p className="auth-switch">
            Already have an account?{' '}
            <button type="button" className="auth-link" onClick={onSwitch}>Sign in</button>
          </p>
        </motion.div>
      </div>
    </div>
  )
}
