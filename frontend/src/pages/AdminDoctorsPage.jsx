import { useCallback, useEffect, useState } from 'react'
import apiClient, { extractErrorMessage } from '../api/client'
import Layout from '../components/Layout'

export default function AdminDoctorsPage() {
  const [pending, setPending] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const [rejectingId, setRejectingId] = useState(null)
  const [rejectReason, setRejectReason] = useState('')
  const [actingId, setActingId] = useState(null)

  const loadPending = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const res = await apiClient.get('/api/v1/admin/doctors/pending')
      setPending(Array.isArray(res.data) ? res.data : [])
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to load pending doctor applications.'))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    let active = true
    async function init() {
      try {
        const res = await apiClient.get('/api/v1/admin/doctors/pending')
        if (active) {
          setPending(Array.isArray(res.data) ? res.data : [])
        }
      } catch (err) {
        if (active) {
          setError(extractErrorMessage(err, 'Unable to load pending doctor applications.'))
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

  async function handleApprove(doctorId) {
    setError('')
    setSuccess('')
    setActingId(doctorId)
    try {
      await apiClient.post(`/api/v1/admin/doctors/${doctorId}/approve`, {
        remarks: 'Verified and approved by administrator.',
      })
      setPending((prev) => prev.filter((item) => item.doctor.id !== doctorId))
      setSuccess('Doctor application approved.')
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to approve doctor.'))
    } finally {
      setActingId(null)
    }
  }

  async function handleReject(doctorId) {
    setError('')
    setSuccess('')
    if (rejectReason.trim().length < 3) {
      setError('Please provide a rejection reason (at least 3 characters).')
      return
    }
    setActingId(doctorId)
    try {
      await apiClient.post(`/api/v1/admin/doctors/${doctorId}/reject`, {
        reason: rejectReason.trim(),
      })
      setPending((prev) => prev.filter((item) => item.doctor.id !== doctorId))
      setRejectingId(null)
      setRejectReason('')
      setSuccess('Doctor application rejected.')
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to reject doctor.'))
    } finally {
      setActingId(null)
    }
  }

  return (
    <Layout title="Admin – Doctor Verification">
      <div className="page-actions-bar">
        <div>
          <h2 className="section-title">Pending Doctor Applications ({pending.length})</h2>
          <p className="muted-text">
            Review medical council registration details before approving clinical access.
          </p>
        </div>
        <button type="button" className="btn-secondary-inline" onClick={loadPending}>
          Refresh
        </button>
      </div>

      {error && (
        <div className="alert-error alert-with-action" role="alert">
          <span>{error}</span>
          <button type="button" className="btn-inline" onClick={loadPending}>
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
        {loading ? (
          <div>Loading pending doctor applications...</div>
        ) : pending.length === 0 ? (
          <div className="empty-state">No doctor applications are pending verification.</div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Doctor</th>
                  <th>Specialization</th>
                  <th>Council &amp; Reg. No.</th>
                  <th>Hospital</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {pending.map(({ doctor, latest_submission }) => (
                  <tr key={doctor.id}>
                    <td>
                      <div className="cell-strong">{doctor.full_name}</div>
                      <div className="cell-muted">{doctor.email}</div>
                    </td>
                    <td>
                      <div>{doctor.specialization}</div>
                      <div className="cell-muted">
                        {(doctor.qualifications || []).join(', ')} &bull; {doctor.experience_years}{' '}
                        yrs
                      </div>
                    </td>
                    <td>
                      <div className="cell-strong">{doctor.registration_number}</div>
                      <div className="cell-muted">{doctor.medical_council}</div>
                      {latest_submission?.remarks && (
                        <div className="cell-muted">{latest_submission.remarks}</div>
                      )}
                    </td>
                    <td>{doctor.hospital_name || '—'}</td>
                    <td>
                      <span className="badge badge-warning">{doctor.verification_status}</span>
                    </td>
                    <td>
                      {rejectingId === doctor.id ? (
                        <div className="table-actions">
                          <input
                            type="text"
                            placeholder="Rejection reason..."
                            value={rejectReason}
                            onChange={(e) => setRejectReason(e.target.value)}
                            className="search-input"
                          />
                          <button
                            type="button"
                            className="btn-danger-sm"
                            disabled={actingId === doctor.id}
                            onClick={() => handleReject(doctor.id)}
                          >
                            {actingId === doctor.id ? 'Rejecting...' : 'Confirm Reject'}
                          </button>
                          <button
                            type="button"
                            className="btn-secondary-sm"
                            disabled={actingId === doctor.id}
                            onClick={() => {
                              setRejectingId(null)
                              setRejectReason('')
                            }}
                          >
                            Cancel
                          </button>
                        </div>
                      ) : (
                        <div className="table-actions">
                          <button
                            type="button"
                            className="btn-success-sm"
                            disabled={actingId === doctor.id}
                            onClick={() => handleApprove(doctor.id)}
                          >
                            {actingId === doctor.id ? 'Approving...' : 'Approve'}
                          </button>
                          <button
                            type="button"
                            className="btn-danger-sm"
                            disabled={actingId === doctor.id}
                            onClick={() => {
                              setRejectingId(doctor.id)
                              setRejectReason('')
                            }}
                          >
                            Reject
                          </button>
                        </div>
                      )}
                    </td>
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
