import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { extractErrorMessage } from '../api/client'
import { getHomeRouteForRole, useAuth } from '../context/AuthContext'

export default function LoginPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const { user, isAuthenticated, loading, login } = useAuth()

  const successMessage = location.state?.message || ''
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (!loading && isAuthenticated && user) {
    return <Navigate to={getHomeRouteForRole(user.role)} replace />
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')

    if (!email.trim() || !password) {
      setError('Please enter both your email address and password.')
      return
    }

    setSubmitting(true)
    try {
      const loggedInUser = await login(email, password)
      if (!['patient', 'doctor', 'admin'].includes(loggedInUser.role)) {
        setError('This account role is not supported in this portal.')
        return
      }
      navigate(getHomeRouteForRole(loggedInUser.role), { replace: true })
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to sign in. Please check your credentials.'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="auth-shell">
      <div className="auth-card">
        <div className="auth-brand">
          <div className="brand-mark" aria-hidden="true">
            +
          </div>
          <div>
            <h1>MediVault AI</h1>
            <p className="brand-subtitle">Secure Medical History &amp; Reports</p>
          </div>
        </div>

        <h2 className="auth-heading">Sign in to your account</h2>
        <p className="auth-description">
          Access your patient health records or consented doctor portal.
        </p>

        {successMessage && (
          <div className="alert-success" role="status">
            {successMessage}
          </div>
        )}

        {error && (
          <div className="alert-error" role="alert">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="auth-form" noValidate>
          <div className="form-group">
            <label htmlFor="email">Email address</label>
            <input
              id="email"
              type="email"
              autoComplete="email"
              placeholder="name@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              disabled={submitting}
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="password">Password</label>
            <input
              id="password"
              type="password"
              autoComplete="current-password"
              placeholder="Enter your password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              disabled={submitting}
              required
            />
          </div>

          <button type="submit" className="btn-primary" disabled={submitting}>
            {submitting ? 'Signing in...' : 'Sign In'}
          </button>
        </form>

        <div className="auth-links">
          New patient? <Link to="/register">Create an account</Link>
          {' '}&bull;{' '}
          Doctor? <Link to="/doctor/register">Register here</Link>
        </div>

        <div className="auth-footer">
          <span>Patient &amp; Doctor Portal &bull; Protected by JWT Authentication</span>
        </div>
      </div>
    </div>
  )
}
