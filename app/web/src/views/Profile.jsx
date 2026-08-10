import { useState } from 'react'
import {
  User, Mail, BadgeCheck, Lock, Save, Check, ArrowLeft, LogOut,
} from 'lucide-react'
import { useAuth, initials } from '../lib/auth'

function Toast({ show, text }) {
  if (!show) return null
  return (
    <div className="profile-toast">
      <Check size={15} /> {text}
    </div>
  )
}

export default function Profile({ onBack }) {
  const { account, updateProfile, changePassword, logout } = useAuth()

  // Editable profile fields.
  const [name, setName] = useState(account.name)
  const [email, setEmail] = useState(account.email)
  const [role, setRole] = useState(account.role)
  const [saved, setSaved] = useState(false)
  const [saveError, setSaveError] = useState('')
  const [savingProfile, setSavingProfile] = useState(false)

  // Password change fields.
  const [curPw, setCurPw] = useState('')
  const [newPw, setNewPw] = useState('')
  const [confirmPw, setConfirmPw] = useState('')
  const [pwError, setPwError] = useState('')
  const [pwSaved, setPwSaved] = useState(false)
  const [savingPw, setSavingPw] = useState(false)

  const saveProfile = async (e) => {
    e.preventDefault()
    setSaveError('')
    if (!name.trim() || !email.trim()) {
      setSaveError('Name and email are required.')
      return
    }
    setSavingProfile(true)
    const res = await updateProfile({ name: name.trim(), email: email.trim(), role: role.trim() })
    setSavingProfile(false)
    if (!res.ok) {
      setSaveError(res.error)
      return
    }
    setSaved(true)
    setTimeout(() => setSaved(false), 2200)
  }

  const savePassword = async (e) => {
    e.preventDefault()
    setPwError('')
    if (newPw !== confirmPw) {
      setPwError('New passwords do not match.')
      return
    }
    setSavingPw(true)
    const res = await changePassword(curPw, newPw)
    setSavingPw(false)
    if (!res.ok) {
      setPwError(res.error)
      return
    }
    setCurPw(''); setNewPw(''); setConfirmPw('')
    setPwSaved(true)
    setTimeout(() => setPwSaved(false), 2200)
  }

  return (
    <div className="profile">
      <div className="profile-topline">
        <button className="btn-ghost profile-back" onClick={onBack}>
          <ArrowLeft size={16} /> Back to dashboard
        </button>
        <button className="btn-ghost profile-signout" onClick={logout}>
          <LogOut size={16} /> Sign out
        </button>
      </div>

      {/* Identity header */}
      <div className="card profile-hero">
        <div className="profile-avatar">{initials(name)}</div>
        <div className="profile-hero-text">
          <h2>{name || 'Unnamed user'}</h2>
          <div className="profile-hero-meta">
            <span><Mail size={13} /> {email}</span>
            <span className="badge badge-non no-dot">{role || 'Member'}</span>
          </div>
        </div>
      </div>

      <div className="profile-grid">
        {/* Account details */}
        <form className="card profile-panel" onSubmit={saveProfile}>
          <div className="profile-panel-head">
            <h3>Account details</h3>
            <p>Update the name and email shown across the dashboard.</p>
          </div>

          <label className="profile-field">
            <span>Full name</span>
            <div className="auth-input">
              <User size={16} />
              <input type="text" value={name} onChange={(e) => setName(e.target.value)} />
            </div>
          </label>

          <label className="profile-field">
            <span>Email address</span>
            <div className="auth-input">
              <Mail size={16} />
              <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
            </div>
          </label>

          <label className="profile-field">
            <span>Role</span>
            <div className="auth-input">
              <BadgeCheck size={16} />
              <input type="text" value={role} onChange={(e) => setRole(e.target.value)} />
            </div>
          </label>

          {saveError && <div className="auth-error">{saveError}</div>}

          <div className="profile-actions">
            <button type="submit" className="btn" disabled={savingProfile}>
              <Save size={15} /> {savingProfile ? 'Saving…' : 'Save changes'}
            </button>
            <Toast show={saved} text="Profile updated" />
          </div>
        </form>

        {/* Password */}
        <form className="card profile-panel" onSubmit={savePassword}>
          <div className="profile-panel-head">
            <h3>Password</h3>
            <p>Choose a strong password of at least 6 characters.</p>
          </div>

          <label className="profile-field">
            <span>Current password</span>
            <div className="auth-input">
              <Lock size={16} />
              <input type="password" autoComplete="current-password"
                value={curPw} onChange={(e) => setCurPw(e.target.value)} />
            </div>
          </label>

          <label className="profile-field">
            <span>New password</span>
            <div className="auth-input">
              <Lock size={16} />
              <input type="password" autoComplete="new-password"
                value={newPw} onChange={(e) => setNewPw(e.target.value)} />
            </div>
          </label>

          <label className="profile-field">
            <span>Confirm new password</span>
            <div className="auth-input">
              <Lock size={16} />
              <input type="password" autoComplete="new-password"
                value={confirmPw} onChange={(e) => setConfirmPw(e.target.value)} />
            </div>
          </label>

          {pwError && <div className="auth-error">{pwError}</div>}

          <div className="profile-actions">
            <button type="submit" className="btn" disabled={savingPw}>
              <Save size={15} /> {savingPw ? 'Saving…' : 'Update password'}
            </button>
            <Toast show={pwSaved} text="Password changed" />
          </div>
        </form>
      </div>
    </div>
  )
}
