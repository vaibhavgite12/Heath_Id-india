import { useCallback, useEffect, useState } from 'react'
import apiClient, { extractErrorMessage } from '../api/client'
import Layout from '../components/Layout'

function profileToForm(doc) {
  return {
    full_name: doc?.full_name || '',
    phone: doc?.phone || '',
    specialization: doc?.specialization || '',
    qualifications: Array.isArray(doc?.qualifications) ? doc.qualifications.join(', ') : '',
    experience_years: doc?.experience_years ?? 0,
    medical_council: doc?.medical_council || '',
    registration_number: doc?.registration_number || '',
    hospital_name: doc?.hospital_name || '',
    hospital_address: doc?.hospital_address || '',
    is_accepting_patients: Boolean(doc?.is_accepting_patients),
  }
}

function validateDoctorForm(form) {
  if (form.full_name.trim().length < 2 || form.full_name.trim().length > 150) {
    return 'Full name must be between 2 and 150 characters.'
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
  if (quals.length < 1 || quals.length > 20) {
    return 'Provide between 1 and 20 comma-separated qualifications.'
  }
  if (quals.some((q) => q.length < 2 || q.length > 100)) {
    return 'Each qualification must be between 2 and 100 characters.'
  }
  const exp = Number(form.experience_years)
  if (Number.isNaN(exp) || exp < 0 || exp > 80) {
    return 'Experience years must be between 0 and 80.'
  }
  return ''
}

export default function DoctorProfilePage() {
  const [doctor, setDoctor] = useState(null)
  const [form, setForm] = useState(profileToForm(null))
  const [editing, setEditing] = useState(false)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const loadProfile = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const res = await apiClient.get('/api/v1/doctors/me')
      setDoctor(res.data)
      setForm(profileToForm(res.data))
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to load doctor profile.'))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    let active = true
    async function init() {
      try {
        const res = await apiClient.get('/api/v1/doctors/me')
        if (!active) return
        setDoctor(res.data)
        setForm(profileToForm(res.data))
      } catch (err) {
        if (active) {
          setError(extractErrorMessage(err, 'Unable to load doctor profile.'))
        }
      } finally {
        if (active) setLoading(false)
      }
    }
    init()
    return () => {
      active = false
    }
  }, [])

  function handleChange(event) {
    const { name, type, value, checked } = event.target
    setForm((prev) => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value,
    }))
  }

  function handleStartEdit() {
    setError('')
    setSuccess('')
    setForm(profileToForm(doctor))
    setEditing(true)
  }

  function handleCancel() {
    setError('')
    setForm(profileToForm(doctor))
    setEditing(false)
  }

  async function handleSave(event) {
    event.preventDefault()
    setError('')
    setSuccess('')

    const validationError = validateDoctorForm(form)
    if (validationError) {
      setError(validationError)
      return
    }

    const quals = form.qualifications
      .split(',')
      .map((q) => q.trim())
      .filter(Boolean)

    const payload = {
      full_name: form.full_name.trim(),
      phone: form.phone.trim(),
      specialization: form.specialization.trim(),
      qualifications: quals,
      experience_years: Number(form.experience_years),
      hospital_name: form.hospital_name.trim() || null,
      hospital_address: form.hospital_address.trim() || null,
      is_accepting_patients: form.is_accepting_patients,
    }

    if (doctor?.verification_status !== 'verified') {
      payload.medical_council = form.medical_council.trim()
      payload.registration_number = form.registration_number.trim()
    }

    setSaving(true)
    try {
      const res = await apiClient.put('/api/v1/doctors/me', payload)
      setDoctor(res.data)
      setForm(profileToForm(res.data))
      setEditing(false)
      setSuccess('Doctor profile updated successfully.')
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to update doctor profile.'))
    } finally {
      setSaving(false)
    }
  }

  const isVerified = doctor?.verification_status === 'verified'

  return (
    <Layout title="Doctor Profile">
      {error && (
        <div className="alert-error alert-with-action" role="alert">
          <span>{error}</span>
          {!doctor && (
            <button type="button" className="btn-inline" onClick={loadProfile}>
              Retry
            </button>
          )}
        </div>
      )}

      {success && (
        <div className="alert-success" role="status">
          {success}
        </div>
      )}

      {loading ? (
        <div className="card">Loading doctor profile...</div>
      ) : !doctor ? (
        <div className="card empty-state">Doctor profile details are unavailable.</div>
      ) : (
        <section className="card profile-card">
          <div className="card-header">
            <div>
              <h3>Clinician Profile</h3>
              <p className="muted-text">
                {isVerified
                  ? 'Medical council and registration number are locked after verification.'
                  : 'Email and verification status are managed by the system.'}
              </p>
            </div>
            {!editing && (
              <button
                type="button"
                className="btn-primary-inline"
                onClick={handleStartEdit}
              >
                Edit Profile
              </button>
            )}
          </div>

          {!editing ? (
            <dl className="info-list">
              <div className="info-row">
                <dt>Full Name</dt>
                <dd>{doctor.full_name}</dd>
              </div>
              <div className="info-row">
                <dt>Email</dt>
                <dd>{doctor.email}</dd>
              </div>
              <div className="info-row">
                <dt>Phone Number</dt>
                <dd>{doctor.phone || 'Not provided'}</dd>
              </div>
              <div className="info-row">
                <dt>Specialization</dt>
                <dd>{doctor.specialization}</dd>
              </div>
              <div className="info-row">
                <dt>Qualifications</dt>
                <dd>{(doctor.qualifications || []).join(', ') || '—'}</dd>
              </div>
              <div className="info-row">
                <dt>Experience</dt>
                <dd>{doctor.experience_years} years</dd>
              </div>
              <div className="info-row">
                <dt>Medical Council</dt>
                <dd>{doctor.medical_council}</dd>
              </div>
              <div className="info-row">
                <dt>Registration Number</dt>
                <dd>{doctor.registration_number}</dd>
              </div>
              <div className="info-row">
                <dt>Hospital / Clinic</dt>
                <dd>{doctor.hospital_name || 'Not provided'}</dd>
              </div>
              <div className="info-row">
                <dt>Hospital Address</dt>
                <dd>{doctor.hospital_address || 'Not provided'}</dd>
              </div>
              <div className="info-row">
                <dt>Verification Status</dt>
                <dd>
                  <span className="badge capitalize">{doctor.verification_status}</span>
                </dd>
              </div>
              <div className="info-row">
                <dt>Accepting Patients</dt>
                <dd>{doctor.is_accepting_patients ? 'Yes' : 'No'}</dd>
              </div>
            </dl>
          ) : (
            <form onSubmit={handleSave} className="auth-form" noValidate>
              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="doc_email">Email (read-only)</label>
                  <input id="doc_email" type="email" value={doctor.email} disabled readOnly />
                </div>
                <div className="form-group">
                  <label htmlFor="doc_status">Verification Status (read-only)</label>
                  <input
                    id="doc_status"
                    type="text"
                    value={doctor.verification_status}
                    disabled
                    readOnly
                  />
                </div>
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="full_name">Full Name</label>
                  <input
                    id="full_name"
                    name="full_name"
                    type="text"
                    value={form.full_name}
                    onChange={handleChange}
                    disabled={saving}
                    required
                  />
                </div>
                <div className="form-group">
                  <label htmlFor="phone">Phone Number</label>
                  <input
                    id="phone"
                    name="phone"
                    type="tel"
                    value={form.phone}
                    onChange={handleChange}
                    disabled={saving}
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
                    value={form.specialization}
                    onChange={handleChange}
                    disabled={saving}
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
                    disabled={saving}
                    required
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
                  disabled={saving}
                  required
                />
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="medical_council">
                    Medical Council {isVerified ? '(locked)' : ''}
                  </label>
                  <input
                    id="medical_council"
                    name="medical_council"
                    type="text"
                    value={form.medical_council}
                    onChange={handleChange}
                    disabled={saving || isVerified}
                    readOnly={isVerified}
                  />
                </div>
                <div className="form-group">
                  <label htmlFor="registration_number">
                    Registration Number {isVerified ? '(locked)' : ''}
                  </label>
                  <input
                    id="registration_number"
                    name="registration_number"
                    type="text"
                    value={form.registration_number}
                    onChange={handleChange}
                    disabled={saving || isVerified}
                    readOnly={isVerified}
                  />
                </div>
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="hospital_name">Hospital / Clinic Name</label>
                  <input
                    id="hospital_name"
                    name="hospital_name"
                    type="text"
                    value={form.hospital_name}
                    onChange={handleChange}
                    disabled={saving}
                  />
                </div>
                <div className="form-group">
                  <label htmlFor="hospital_address">Hospital Address</label>
                  <input
                    id="hospital_address"
                    name="hospital_address"
                    type="text"
                    value={form.hospital_address}
                    onChange={handleChange}
                    disabled={saving}
                  />
                </div>
              </div>

              <label className="checkbox-row">
                <input
                  type="checkbox"
                  name="is_accepting_patients"
                  checked={form.is_accepting_patients}
                  onChange={handleChange}
                  disabled={saving}
                />
                <span>Currently accepting new patients</span>
              </label>

              <div className="button-row">
                <button type="submit" className="btn-primary-inline" disabled={saving}>
                  {saving ? 'Saving...' : 'Save Changes'}
                </button>
                <button
                  type="button"
                  className="btn-secondary-inline"
                  onClick={handleCancel}
                  disabled={saving}
                >
                  Cancel
                </button>
              </div>
            </form>
          )}
        </section>
      )}
    </Layout>
  )
}
