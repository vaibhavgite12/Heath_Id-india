import { useCallback, useEffect, useState } from 'react'
import apiClient, { extractErrorMessage } from '../api/client'
import Layout from '../components/Layout'
import { useAuth } from '../context/AuthContext'

const GENDER_OPTIONS = [
  { value: 'female', label: 'Female' },
  { value: 'male', label: 'Male' },
  { value: 'other', label: 'Other' },
  { value: 'undisclosed', label: 'Prefer not to say' },
]

const BLOOD_GROUP_OPTIONS = ['unknown', 'A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']

function profileToForm(profile) {
  return {
    full_name: profile?.full_name || '',
    phone: profile?.phone || '',
    date_of_birth: profile?.date_of_birth ? String(profile.date_of_birth).slice(0, 10) : '',
    gender: profile?.gender || 'undisclosed',
    blood_group: profile?.blood_group || 'unknown',
    address: profile?.address || '',
  }
}

function validateProfileForm(form) {
  const name = form.full_name.trim()
  if (name.length < 2 || name.length > 150) {
    return 'Full name must be between 2 and 150 characters.'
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

  return ''
}

export default function PatientProfilePage() {
  const { refreshUser } = useAuth()

  const [profile, setProfile] = useState(null)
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
      const response = await apiClient.get('/api/v1/patients/me')
      setProfile(response.data)
      setForm(profileToForm(response.data))
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to load your profile.'))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    let active = true
    async function init() {
      try {
        const response = await apiClient.get('/api/v1/patients/me')
        if (!active) return
        setProfile(response.data)
        setForm(profileToForm(response.data))
      } catch (err) {
        if (!active) return
        setError(extractErrorMessage(err, 'Unable to load your profile.'))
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
    const { name, value } = event.target
    setForm((prev) => ({ ...prev, [name]: value }))
  }

  function handleStartEdit() {
    setError('')
    setSuccess('')
    setForm(profileToForm(profile))
    setEditing(true)
  }

  function handleCancel() {
    setError('')
    setForm(profileToForm(profile))
    setEditing(false)
  }

  async function handleSave(event) {
    event.preventDefault()
    setError('')
    setSuccess('')

    const validationError = validateProfileForm(form)
    if (validationError) {
      setError(validationError)
      return
    }

    const payload = {
      full_name: form.full_name.trim(),
      phone: form.phone.trim(),
      date_of_birth: form.date_of_birth,
      gender: form.gender,
      blood_group: form.blood_group,
      address: form.address.trim() || null,
    }

    setSaving(true)
    try {
      const response = await apiClient.put('/api/v1/patients/me', payload)
      setProfile(response.data)
      setForm(profileToForm(response.data))
      setEditing(false)
      setSuccess('Profile updated successfully.')
      try {
        await refreshUser()
      } catch {
        // Non-blocking sync of AuthContext summary
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to update your profile.'))
    } finally {
      setSaving(false)
    }
  }

  return (
    <Layout title="Patient Profile">
      {error && (
        <div className="alert-error alert-with-action" role="alert">
          <span>{error}</span>
          {!profile && (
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
        <div className="card">Loading your profile...</div>
      ) : !profile ? (
        <div className="card empty-state">Profile details are unavailable.</div>
      ) : (
        <section className="card profile-card">
          <div className="card-header">
            <div>
              <h3>Personal &amp; Medical Details</h3>
              <p className="muted-text">
                Medical ID and email address are read-only for account integrity.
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
                <dt>Medical ID</dt>
                <dd>{profile.medical_id}</dd>
              </div>
              <div className="info-row">
                <dt>Email</dt>
                <dd>{profile.email}</dd>
              </div>
              <div className="info-row">
                <dt>Full Name</dt>
                <dd>{profile.full_name}</dd>
              </div>
              <div className="info-row">
                <dt>Phone Number</dt>
                <dd>{profile.phone || 'Not provided'}</dd>
              </div>
              <div className="info-row">
                <dt>Date of Birth</dt>
                <dd>{String(profile.date_of_birth).slice(0, 10)}</dd>
              </div>
              <div className="info-row">
                <dt>Gender</dt>
                <dd className="capitalize">{profile.gender}</dd>
              </div>
              <div className="info-row">
                <dt>Blood Group</dt>
                <dd>
                  {profile.blood_group === 'unknown' ? 'Unknown' : profile.blood_group}
                </dd>
              </div>
              <div className="info-row">
                <dt>Address</dt>
                <dd>{profile.address || 'Not provided'}</dd>
              </div>
            </dl>
          ) : (
            <form onSubmit={handleSave} className="auth-form" noValidate>
              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="medical_id">Medical ID (read-only)</label>
                  <input
                    id="medical_id"
                    type="text"
                    value={profile.medical_id}
                    disabled
                    readOnly
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="email">Email (read-only)</label>
                  <input
                    id="email"
                    type="email"
                    value={profile.email}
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
                  <label htmlFor="date_of_birth">Date of Birth</label>
                  <input
                    id="date_of_birth"
                    name="date_of_birth"
                    type="date"
                    value={form.date_of_birth}
                    onChange={handleChange}
                    disabled={saving}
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
                    disabled={saving}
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
                  <label htmlFor="blood_group">Blood Group</label>
                  <select
                    id="blood_group"
                    name="blood_group"
                    value={form.blood_group}
                    onChange={handleChange}
                    disabled={saving}
                  >
                    {BLOOD_GROUP_OPTIONS.map((bg) => (
                      <option key={bg} value={bg}>
                        {bg === 'unknown' ? 'Unknown' : bg}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="form-group">
                  <label htmlFor="address">Address</label>
                  <input
                    id="address"
                    name="address"
                    type="text"
                    placeholder="City, Street"
                    value={form.address}
                    onChange={handleChange}
                    disabled={saving}
                  />
                </div>
              </div>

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
