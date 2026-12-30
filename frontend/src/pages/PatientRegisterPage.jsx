import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import apiClient, { extractErrorMessage } from '../api/client'
import { getHomeRouteForRole, useAuth } from '../context/AuthContext'

const GENDER_OPTIONS = [
  { value: 'female', label: 'Female' },
  { value: 'male', label: 'Male' },
  { value: 'other', label: 'Other' },
  { value: 'undisclosed', label: 'Prefer not to say' },
]

const BLOOD_GROUP_OPTIONS = ['unknown', 'A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']

const INITIAL_FORM = {
  full_name: '',
  email: '',
  phone: '',
  date_of_birth: '',
  gender: 'undisclosed',
  blood_group: 'unknown',
  address: '',
  password: '',
  confirm_password: '',
}

function validateForm(form) {
  const name = form.full_name.trim()
  if (name.length < 2 || name.length > 150) {
    return 'Full name must be between 2 and 150 characters.'
  }

  const email = form.email.trim()
  if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    return 'Please enter a valid email address.'
  }

  const strippedPhone = form.phone.replace(/[\s().-]+/g, '')
  if (!/^\+?[0-9]{7,15}$/.test(strippedPhone)) {
    return 'Phone number must contain 7 to 15 digits (optional leading +).'
  }

  if (!form.date_of_birth) {
    return 'Date of birth is required.'
  }
  const today = new Date().toISOString().slice(0, 10)
  if (form.date_of_birth > today) {
    return 'Date of birth cannot be in the future.'
  }

  if (form.address.trim().length > 500) {
    return 'Address must be 500 characters or fewer.'
  }

  const pwd = form.password
  if (
    pwd.length < 8 ||
    pwd.length > 128 ||
    !/[a-z]/.test(pwd) ||
    !/[A-Z]/.test(pwd) ||
    !/[0-9]/.test(pwd) ||
    !/[^A-Za-z0-9\s]/.test(pwd)
  ) {
    return 'Password must be 8–128 characters and include uppercase, lowercase, a digit, and a special character.'
  }

  if (form.password !== form.confirm_password) {
    return 'Passwords do not match.'
  }

  return ''
}

export default function PatientRegisterPage() {
  const navigate = useNavigate()
  const { user, isAuthenticated, loading } = useAuth()

  const [form, setForm] = useState(INITIAL_FORM)
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (!loading && isAuthenticated && user) {
    return <Navigate to={getHomeRouteForRole(user.role)} replace />
  }

  function handleChange(event) {
    const { name, value } = event.target
    setForm((prev) => ({ ...prev, [name]: value }))
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')

    const validationError = validateForm(form)
    if (validationError) {
      setError(validationError)
      return
    }

    const payload = {
      full_name: form.full_name.trim(),
      email: form.email.trim(),
      phone: form.phone.trim(),
      password: form.password,
      date_of_birth: form.date_of_birth,
      gender: form.gender,
      blood_group: form.blood_group,
      address: form.address.trim() || null,
    }

    setSubmitting(true)
    try {
      await apiClient.post('/api/v1/auth/register', payload)
      navigate('/login', {
        replace: true,
        state: { message: 'Registration successful! Please sign in with your new account.' },
      })
    } catch (err) {
      setError(extractErrorMessage(err, 'Registration failed. Please check your details.'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="auth-shell">
      <div className="auth-card auth-card-wide">
        <div className="auth-brand">
          <div className="brand-mark" aria-hidden="true">
            +
          </div>
          <div>
            <h1>MediVault AI</h1>
            <p className="brand-subtitle">Secure Medical History &amp; Reports</p>
          </div>
        </div>

        <h2 className="auth-heading">Create a patient account</h2>
        <p className="auth-description">
          Register to manage your medical history, reports, and doctor consents.
        </p>

        {error && (
          <div className="alert-error" role="alert">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="auth-form" noValidate>
          <div className="form-group">
            <label htmlFor="full_name">Full name</label>
            <input
              id="full_name"
              name="full_name"
              type="text"
              autoComplete="name"
              placeholder="Aarav Sharma"
              value={form.full_name}
              onChange={handleChange}
              disabled={submitting}
              required
            />
          </div>

          <div className="form-row">
            <div className="form-group">
              <label htmlFor="email">Email address</label>
              <input
                id="email"
                name="email"
                type="email"
                autoComplete="email"
                placeholder="name@example.com"
                value={form.email}
                onChange={handleChange}
                disabled={submitting}
                required
              />
            </div>

            <div className="form-group">
              <label htmlFor="phone">Phone number</label>
              <input
                id="phone"
                name="phone"
                type="tel"
                autoComplete="tel"
                placeholder="+919876543210"
                value={form.phone}
                onChange={handleChange}
                disabled={submitting}
                required
              />
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label htmlFor="date_of_birth">Date of birth</label>
              <input
                id="date_of_birth"
                name="date_of_birth"
                type="date"
                value={form.date_of_birth}
                onChange={handleChange}
                disabled={submitting}
                required
              />
            </div>

            <div className="form-group">
              <label htmlFor="gender">Gender</label>
              <select
                id="gender"
                name="gender"
                value={form.gender}
                onChange={handleChange}
                disabled={submitting}
              >
                {GENDER_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label htmlFor="blood_group">Blood group</label>
              <select
                id="blood_group"
                name="blood_group"
                value={form.blood_group}
                onChange={handleChange}
                disabled={submitting}
              >
                {BLOOD_GROUP_OPTIONS.map((bg) => (
                  <option key={bg} value={bg}>
                    {bg === 'unknown' ? 'Unknown' : bg}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label htmlFor="address">Address (optional)</label>
              <input
                id="address"
                name="address"
                type="text"
                autoComplete="street-address"
                placeholder="City, Street"
                value={form.address}
                onChange={handleChange}
                disabled={submitting}
              />
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label htmlFor="password">Password</label>
              <input
                id="password"
                name="password"
                type="password"
                autoComplete="new-password"
                placeholder="Min 8 chars, mixed case, digit, symbol"
                value={form.password}
                onChange={handleChange}
                disabled={submitting}
                required
              />
            </div>

            <div className="form-group">
              <label htmlFor="confirm_password">Confirm password</label>
              <input
                id="confirm_password"
                name="confirm_password"
                type="password"
                autoComplete="new-password"
                placeholder="Re-enter password"
                value={form.confirm_password}
                onChange={handleChange}
                disabled={submitting}
                required
              />
            </div>
          </div>

          <button type="submit" className="btn-primary" disabled={submitting}>
            {submitting ? 'Creating account...' : 'Create Patient Account'}
          </button>
        </form>

        <div className="auth-links">
          Already have an account? <Link to="/login">Sign in</Link>
        </div>
      </div>
    </div>
  )
}
