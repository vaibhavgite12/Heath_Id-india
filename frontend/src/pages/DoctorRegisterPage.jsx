import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import apiClient, { extractErrorMessage } from '../api/client'
import { getHomeRouteForRole, useAuth } from '../context/AuthContext'

const INITIAL_FORM = {
  full_name: '',
  email: '',
  phone: '',
  specialization: '',
  qualifications: 'MBBS',
  experience_years: 0,
  medical_council: '',
  registration_number: '',
  hospital_name: '',
  hospital_address: '',
  password: '',
  confirm_password: '',
}

function validateDoctorRegistration(form) {
  if (form.full_name.trim().length < 2 || form.full_name.trim().length > 150) {
    return 'Full name must be between 2 and 150 characters.'
  }
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) {
    return 'Please enter a valid email address.'
  }
  const strippedPhone = form.phone.replace(/[\s().-]+/g, '')
  if (!/^\+?[0-9]{7,15}$/.test(strippedPhone)) {
    return 'Phone number must contain 7 to 15 digits (optional leading +).'
  }
  if (form.specialization.trim().length < 2 || form.specialization.trim().length > 100) {
    return 'Specialization must be between 2 and 100 characters.'
  }
  const quals = form.qualifications
    .split(',')
    .map((q) => q.trim())
    .filter(Boolean)
  if (quals.length < 1 || quals.length > 20 || quals.some((q) => q.length < 2)) {
    return 'Provide 1 to 20 comma-separated qualifications (e.g., MBBS, MD).'
  }
  if (form.medical_council.trim().length < 2) {
    return 'Medical council name is required.'
  }
  if (form.registration_number.trim().length < 2) {
    return 'Medical registration number is required.'
  }
  const exp = Number(form.experience_years)
  if (Number.isNaN(exp) || exp < 0 || exp > 80) {
    return 'Experience years must be between 0 and 80.'
  }
  const pwd = form.password
  if (
    pwd.length < 8 ||
    !/[a-z]/.test(pwd) ||
    !/[A-Z]/.test(pwd) ||
    !/[0-9]/.test(pwd) ||
    !/[^A-Za-z0-9\s]/.test(pwd)
  ) {
    return 'Password must be 8+ characters with uppercase, lowercase, a digit, and a symbol.'
  }
  if (pwd !== form.confirm_password) {
    return 'Passwords do not match.'
  }
  return ''
}

export default function DoctorRegisterPage() {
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

    const validationError = validateDoctorRegistration(form)
    if (validationError) {
      setError(validationError)
      return
    }

    const payload = {
      full_name: form.full_name.trim(),
      email: form.email.trim(),
      phone: form.phone.trim(),
      password: form.password,
      specialization: form.specialization.trim(),
      qualifications: form.qualifications
        .split(',')
        .map((q) => q.trim())
        .filter(Boolean),
      experience_years: Number(form.experience_years),
      medical_council: form.medical_council.trim(),
      registration_number: form.registration_number.trim(),
      hospital_name: form.hospital_name.trim() || null,
      hospital_address: form.hospital_address.trim() || null,
    }

    setSubmitting(true)
    try {
      await apiClient.post('/api/v1/doctors/register', payload)
      navigate('/login', {
        replace: true,
        state: {
          message:
            'Doctor registration submitted! Your verification status is pending administrator approval. You may sign in to view your status.',
        },
      })
    } catch (err) {
      setError(extractErrorMessage(err, 'Doctor registration failed.'))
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
            <p className="brand-subtitle">Doctor Registration &amp; Verification</p>
          </div>
        </div>

        <h2 className="auth-heading">Register as a doctor</h2>
        <p className="auth-description">
          New doctor accounts start in <strong>pending</strong> status until reviewed and approved
          by an administrator.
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
              placeholder="Dr. Kavita Rao"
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
                placeholder="doctor@example.com"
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
                placeholder="+919876540001"
                value={form.phone}
                onChange={handleChange}
                disabled={submitting}
                required
              />
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label htmlFor="specialization">Specialization</label>
              <input
                id="specialization"
                name="specialization"
                type="text"
                placeholder="Cardiology"
                value={form.specialization}
                onChange={handleChange}
                disabled={submitting}
                required
              />
            </div>

            <div className="form-group">
              <label htmlFor="experience_years">Experience (years)</label>
              <input
                id="experience_years"
                name="experience_years"
                type="number"
                min={0}
                max={80}
                value={form.experience_years}
                onChange={handleChange}
                disabled={submitting}
              />
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="qualifications">Qualifications (comma-separated)</label>
            <input
              id="qualifications"
              name="qualifications"
              type="text"
              placeholder="MBBS, MD, DM"
              value={form.qualifications}
              onChange={handleChange}
              disabled={submitting}
              required
            />
          </div>

          <div className="form-row">
            <div className="form-group">
              <label htmlFor="medical_council">Medical council</label>
              <input
                id="medical_council"
                name="medical_council"
                type="text"
                placeholder="Karnataka Medical Council"
                value={form.medical_council}
                onChange={handleChange}
                disabled={submitting}
                required
              />
            </div>

            <div className="form-group">
              <label htmlFor="registration_number">Medical registration number</label>
              <input
                id="registration_number"
                name="registration_number"
                type="text"
                placeholder="KMC-88421"
                value={form.registration_number}
                onChange={handleChange}
                disabled={submitting}
                required
              />
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label htmlFor="hospital_name">Hospital or clinic (optional)</label>
              <input
                id="hospital_name"
                name="hospital_name"
                type="text"
                placeholder="HeartCare Institute"
                value={form.hospital_name}
                onChange={handleChange}
                disabled={submitting}
              />
            </div>

            <div className="form-group">
              <label htmlFor="hospital_address">Hospital address (optional)</label>
              <input
                id="hospital_address"
                name="hospital_address"
                type="text"
                placeholder="City, Street"
                value={form.hospital_address}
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
                value={form.confirm_password}
                onChange={handleChange}
                disabled={submitting}
                required
              />
            </div>
          </div>

          <button type="submit" className="btn-primary" disabled={submitting}>
            {submitting ? 'Submitting registration...' : 'Submit Doctor Registration'}
          </button>
        </form>

        <div className="auth-links">
          Already registered? <Link to="/login">Sign in</Link>
        </div>
      </div>
    </div>
  )
}
