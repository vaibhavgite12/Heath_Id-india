import { useCallback, useEffect, useState } from 'react'
import apiClient, { extractErrorMessage } from '../api/client'
import Layout from '../components/Layout'

function formatDate(value) {
  return value ? String(value).slice(0, 10) : '—'
}

function statusBadgeClass(status) {
  if (status === 'active') return 'badge badge-success'
  if (status === 'revoked' || status === 'denied' || status === 'expired') {
    return 'badge badge-danger'
  }
  return 'badge badge-warning'
}

export default function PatientConsentsPage() {
  const [consents, setConsents] = useState([])
  const [doctors, setDoctors] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const [doctorId, setDoctorId] = useState('')
  const [purpose, setPurpose] = useState('')
  const [canViewHistory, setCanViewHistory] = useState(true)
  const [canViewAllReports, setCanViewAllReports] = useState(false)
  const [canViewPrescriptions, setCanViewPrescriptions] = useState(false)
  const [expiresInDays, setExpiresInDays] = useState(30)
  const [submitting, setSubmitting] = useState(false)

  const [revokingId, setRevokingId] = useState(null)
  const [confirmRevokeId, setConfirmRevokeId] = useState(null)

  const loadData = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [consRes, docRes] = await Promise.all([
        apiClient.get('/api/v1/patients/me/consents'),
        apiClient.get('/api/v1/doctors/verified'),
      ])
      const consRows = Array.isArray(consRes.data) ? consRes.data : []
      const docRows = Array.isArray(docRes.data) ? docRes.data : []
      setConsents(consRows)
      setDoctors(docRows)
      setDoctorId((prev) => prev || docRows[0]?.id || '')
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to load consents and verified doctors.'))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    let active = true
    async function init() {
      try {
        const [consRes, docRes] = await Promise.all([
          apiClient.get('/api/v1/patients/me/consents'),
          apiClient.get('/api/v1/doctors/verified'),
        ])
        if (!active) return
        const consRows = Array.isArray(consRes.data) ? consRes.data : []
        const docRows = Array.isArray(docRes.data) ? docRes.data : []
        setConsents(consRows)
        setDoctors(docRows)
        if (docRows[0]?.id) setDoctorId(docRows[0].id)
      } catch (err) {
        if (active) {
          setError(extractErrorMessage(err, 'Unable to load consents and verified doctors.'))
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

  async function handleGrant(event) {
    event.preventDefault()
    setError('')
    setSuccess('')

    if (!doctorId) {
      setError('Please select a verified doctor.')
      return
    }
    if (purpose.trim().length < 3 || purpose.trim().length > 500) {
      setError('Purpose must be between 3 and 500 characters.')
      return
    }
    if (!canViewHistory && !canViewAllReports && !canViewPrescriptions) {
      setError('Select at least one access scope to grant.')
      return
    }
    const days = Number(expiresInDays)
    if (Number.isNaN(days) || days < 1 || days > 365) {
      setError('Expiry days must be between 1 and 365.')
      return
    }

    setSubmitting(true)
    try {
      const res = await apiClient.post('/api/v1/patients/me/consents', {
        doctor_id: doctorId,
        purpose: purpose.trim(),
        can_view_history: canViewHistory,
        can_view_all_reports: canViewAllReports,
        can_view_prescriptions: canViewPrescriptions,
        expires_in_days: days,
      })
      setConsents((prev) => [res.data, ...prev])
      setPurpose('')
      setSuccess('Consent granted successfully.')
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to grant consent.'))
    } finally {
      setSubmitting(false)
    }
  }

  async function handleRevoke(consentId) {
    setError('')
    setSuccess('')
    setRevokingId(consentId)
    try {
      const res = await apiClient.put(`/api/v1/patients/me/consents/${consentId}/revoke`)
      setConsents((prev) => prev.map((c) => (c.id === consentId ? res.data : c)))
      setConfirmRevokeId(null)
      setSuccess('Doctor access revoked immediately.')
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to revoke consent.'))
    } finally {
      setRevokingId(null)
    }
  }

  const activeConsents = consents.filter((c) => c.status === 'active')
  const otherConsents = consents.filter((c) => c.status !== 'active')

  return (
    <Layout title="Consent Management">
      {error && (
        <div className="alert-error alert-with-action" role="alert">
          <span>{error}</span>
          <button type="button" className="btn-inline" onClick={loadData}>
            Retry
          </button>
        </div>
      )}

      {success && (
        <div className="alert-success" role="status">
          {success}
        </div>
      )}

      <section className="card">
        <div className="card-header">
          <div>
            <h3>Grant Access to a Verified Doctor</h3>
            <p className="muted-text">
              Doctors can only view the scopes you authorize until the consent expires or is
              revoked.
            </p>
          </div>
        </div>

        {doctors.length === 0 ? (
          <div className="empty-state">
            No verified doctors are currently available to grant consent to.
          </div>
        ) : (
          <form onSubmit={handleGrant} className="auth-form" noValidate>
            <div className="form-row">
              <div className="form-group">
                <label htmlFor="consent_doctor">Verified Doctor</label>
                <select
                  id="consent_doctor"
                  value={doctorId}
                  onChange={(e) => setDoctorId(e.target.value)}
                  disabled={submitting}
                >
                  {doctors.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.full_name} — {d.specialization}
                      {d.hospital_name ? ` (${d.hospital_name})` : ''}
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label htmlFor="consent_days">Valid For (days)</label>
                <input
                  id="consent_days"
                  type="number"
                  min={1}
                  max={365}
                  value={expiresInDays}
                  onChange={(e) => setExpiresInDays(e.target.value)}
                  disabled={submitting}
                />
              </div>
            </div>

            <div className="form-group">
              <label htmlFor="consent_purpose">Purpose</label>
              <input
                id="consent_purpose"
                type="text"
                placeholder="e.g., Cardiology consultation and lab review"
                value={purpose}
                onChange={(e) => setPurpose(e.target.value)}
                disabled={submitting}
                required
              />
            </div>

            <div className="scope-list">
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  checked={canViewHistory}
                  onChange={(e) => setCanViewHistory(e.target.checked)}
                  disabled={submitting}
                />
                <span>Medical History &amp; Allergies</span>
              </label>
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  checked={canViewAllReports}
                  onChange={(e) => setCanViewAllReports(e.target.checked)}
                  disabled={submitting}
                />
                <span>All Medical Reports</span>
              </label>
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  checked={canViewPrescriptions}
                  onChange={(e) => setCanViewPrescriptions(e.target.checked)}
                  disabled={submitting}
                />
                <span>Prescriptions &amp; Medications</span>
              </label>
            </div>

            <div className="button-row">
              <button type="submit" className="btn-primary-inline" disabled={submitting}>
                {submitting ? 'Granting...' : 'Grant Consent'}
              </button>
            </div>
          </form>
        )}
      </section>

      <section className="card">
        <div className="card-header">
          <h3>Authorized Doctors ({activeConsents.length})</h3>
          <button type="button" className="btn-secondary-inline" onClick={loadData}>
            Refresh
          </button>
        </div>

        {loading ? (
          <div>Loading consents...</div>
        ) : activeConsents.length === 0 ? (
          <div className="empty-state">No doctors currently have active access.</div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Doctor</th>
                  <th>Purpose</th>
                  <th>Scope</th>
                  <th>Granted</th>
                  <th>Expires</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {activeConsents.map((c) => (
                  <tr key={c.id}>
                    <td>
                      <div className="cell-strong">{c.doctor?.full_name || c.doctor_id}</div>
                      <div className="cell-muted">
                        {c.doctor?.specialization || ''}
                        {c.doctor?.verification_status
                          ? ` • ${c.doctor.verification_status}`
                          : ''}
                      </div>
                    </td>
                    <td>{c.purpose}</td>
                    <td>
                      <div className="scope-list">
                        {c.can_view_history && <span className="badge">History</span>}
                        {c.can_view_all_reports && <span className="badge">All Reports</span>}
                        {c.can_view_prescriptions && <span className="badge">Medications</span>}
                        {c.granted_report_ids?.length > 0 && (
                          <span className="badge">
                            {c.granted_report_ids.length} Report(s)
                          </span>
                        )}
                      </div>
                    </td>
                    <td>{formatDate(c.granted_at)}</td>
                    <td>{formatDate(c.expires_at)}</td>
                    <td>
                      <span className={statusBadgeClass(c.status)}>{c.status}</span>
                    </td>
                    <td>
                      {confirmRevokeId === c.id ? (
                        <div className="table-actions">
                          <button
                            type="button"
                            className="btn-danger-sm"
                            disabled={revokingId === c.id}
                            onClick={() => handleRevoke(c.id)}
                          >
                            {revokingId === c.id ? 'Revoking...' : 'Confirm'}
                          </button>
                          <button
                            type="button"
                            className="btn-secondary-sm"
                            disabled={revokingId === c.id}
                            onClick={() => setConfirmRevokeId(null)}
                          >
                            Cancel
                          </button>
                        </div>
                      ) : (
                        <button
                          type="button"
                          className="btn-danger-sm"
                          onClick={() => setConfirmRevokeId(c.id)}
                        >
                          Revoke Access
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="card">
        <div className="card-header">
          <h3>Consent History &amp; Requests ({otherConsents.length})</h3>
        </div>
        {loading ? (
          <div>Loading consent history...</div>
        ) : otherConsents.length === 0 ? (
          <div className="empty-state">No revoked, expired, or pending consent records.</div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Doctor</th>
                  <th>Purpose</th>
                  <th>Status</th>
                  <th>Granted</th>
                  <th>Revoked / Expired</th>
                </tr>
              </thead>
              <tbody>
                {otherConsents.map((c) => (
                  <tr key={c.id}>
                    <td>
                      <div className="cell-strong">{c.doctor?.full_name || c.doctor_id}</div>
                      <div className="cell-muted">{c.doctor?.verification_status || ''}</div>
                    </td>
                    <td>{c.purpose}</td>
                    <td>
                      <span className={statusBadgeClass(c.status)}>{c.status}</span>
                    </td>
                    <td>{formatDate(c.granted_at)}</td>
                    <td>{formatDate(c.revoked_at || c.expires_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </Layout>
  )
}
