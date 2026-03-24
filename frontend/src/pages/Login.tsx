import { useState, FormEvent } from 'react'
import authService from '../services/authService'
import api from '../services/api'
import '../styles/Login.css'

type Mode = 'login' | 'signup' | 'forgot' | 'reset'

function Login() {
  const [mode, setMode] = useState<Mode>('login')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [resetToken, setResetToken] = useState('')
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [loading, setLoading] = useState(false)

  const switchMode = (m: Mode) => {
    setMode(m)
    setError('')
    setSuccess('')
    setName('')
    setPassword('')
    setConfirm('')
    setResetToken('')
  }

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setError('')
    setSuccess('')

    if (mode === 'signup') {
      if (password !== confirm) { setError('Passwords do not match'); return }
      if (password.length < 6) { setError('Password must be at least 6 characters'); return }
    }

    if (mode === 'reset') {
      if (password.length < 6) { setError('Password must be at least 6 characters'); return }
      if (password !== confirm) { setError('Passwords do not match'); return }
    }

    setLoading(true)
    try {
      if (mode === 'login') {
        await authService.login(email, password)
        window.location.href = '/'
      } else if (mode === 'signup') {
        await authService.register(email, password, name)
        await authService.login(email, password)
        window.location.href = '/'
      } else if (mode === 'forgot') {
        const r = await api.post('/api/auth/forgot-password', { email })
        setSuccess(r.data.message + (r.data.dev_token ? ` (dev token: ${r.data.dev_token})` : ''))
      } else if (mode === 'reset') {
        await api.post('/api/auth/reset-password', { token: resetToken, new_password: password })
        setSuccess('Password reset! You can now sign in.')
        setTimeout(() => switchMode('login'), 2000)
      }
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Something went wrong. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="login-page">
      <div className="login-card">
        {/* Logo */}
        <div className="login-logo">
          <span className="login-logo-icon">🔍</span>
          <h1 className="login-title">IntelliNotify</h1>
          <p className="login-subtitle">Website change monitoring</p>
        </div>

        {/* Tab switcher — only for login/signup */}
        {(mode === 'login' || mode === 'signup') && (
          <div className="login-tabs">
            <button type="button" className={`login-tab ${mode === 'login' ? 'active' : ''}`} onClick={() => switchMode('login')}>Sign In</button>
            <button type="button" className={`login-tab ${mode === 'signup' ? 'active' : ''}`} onClick={() => switchMode('signup')}>Sign Up</button>
          </div>
        )}

        {(mode === 'forgot' || mode === 'reset') && (
          <div style={{ marginBottom: '16px' }}>
            <button type="button" className="login-back-btn" onClick={() => switchMode('login')}>← Back to Sign In</button>
            <h2 style={{ margin: '8px 0 4px', fontSize: '18px' }}>
              {mode === 'forgot' ? 'Reset Password' : 'Set New Password'}
            </h2>
          </div>
        )}

        {/* Form */}
        <form onSubmit={handleSubmit} className="login-form">
          {error && <div className="login-error">{error}</div>}
          {success && <div className="login-success">{success}</div>}

          {mode === 'signup' && (
            <div className="login-field">
              <label htmlFor="name">Full Name</label>
              <input id="name" type="text" value={name} onChange={(e) => setName(e.target.value)} placeholder="Your name" autoFocus />
            </div>
          )}

          {(mode === 'login' || mode === 'signup' || mode === 'forgot') && (
            <div className="login-field">
              <label htmlFor="email">Email</label>
              <input id="email" type="email" value={email} onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com" required autoFocus={mode === 'login' || mode === 'forgot'} autoComplete="email" />
            </div>
          )}

          {mode === 'reset' && (
            <div className="login-field">
              <label htmlFor="token">Reset Token</label>
              <input id="token" type="text" value={resetToken} onChange={(e) => setResetToken(e.target.value)}
                placeholder="Paste your reset token" required autoFocus />
            </div>
          )}

          {(mode === 'login' || mode === 'signup' || mode === 'reset') && (
            <div className="login-field">
              <label htmlFor="password">{mode === 'reset' ? 'New Password' : 'Password'}</label>
              <input id="password" type="password" value={password} onChange={(e) => setPassword(e.target.value)}
                placeholder={mode === 'signup' || mode === 'reset' ? 'Min. 6 characters' : 'Enter password'}
                required autoComplete={mode === 'login' ? 'current-password' : 'new-password'} />
            </div>
          )}

          {(mode === 'signup' || mode === 'reset') && (
            <div className="login-field">
              <label htmlFor="confirm">Confirm Password</label>
              <input id="confirm" type="password" value={confirm} onChange={(e) => setConfirm(e.target.value)}
                placeholder="Repeat password" required autoComplete="new-password" />
            </div>
          )}

          <button type="submit" className="login-btn" disabled={loading}>
            {loading ? 'Please wait...' : mode === 'login' ? 'Sign In' : mode === 'signup' ? 'Create Account' : mode === 'forgot' ? 'Send Reset Link' : 'Reset Password'}
          </button>
        </form>

        {mode === 'login' && (
          <>
            <p style={{ textAlign: 'center', marginTop: '8px' }}>
              <button type="button" className="login-link-btn" onClick={() => switchMode('forgot')}>Forgot password?</button>
            </p>
          </>
        )}

        {mode === 'forgot' && (
          <p style={{ textAlign: 'center', marginTop: '8px', fontSize: '13px', color: '#6b7280' }}>
            Have a reset token?{' '}
            <button type="button" className="login-link-btn" onClick={() => switchMode('reset')}>Enter it here</button>
          </p>
        )}
      </div>
    </div>
  )
}

export default Login
