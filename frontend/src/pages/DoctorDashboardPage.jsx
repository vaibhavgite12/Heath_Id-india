import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import apiClient, { extractErrorMessage } from '../api/client'
import Layout from '../components/Layout'

function formatDate(value) {
  return value ? String(value).slice(0, 10) : '—'
}

function verificationBadgeClass(status) {
  if (status === 'verified') return 'badge badge-success'
  if (status === 'rejected' || status === 'suspended') return 'badge badge-danger'
  return 'badge badge-warning'
}

export default function DoctorDashboardPage() {
  const [doctor, setDoctor] = useState(null)
  const [patients, setPatients] = useState([])
  const [searchQuery, setSearchQuery] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadDashboard = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const docRes = await apiClient.get('/api/v1/doctors/me')
      const docData = docRes.data
      setDoctor(docData)

      if (docData.verification_status === 'verified') {
        const patRes = await apiClient.get('/api/v1/doctors/me/patients')
        setPatients(Array.isArray(patRes.data) ? patRes.data : [])
      } else {
        setPatients([])
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to load doctor dashboard.'))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    let active = true
    async function init() {
      try {
        const docRes = await apiClient.get('/api/v1/doctors/me')
        if (!active) return
        const docData = docRes.data
        setDoctor(docData)

        if (docData.verification_status === 'verified') {
          const patRes = await apiClient.get('/api/v1/doctors/me/patients')
          if (active) {
            setPatients(Array.isArray(patRes.data) ? patRes.data : [])
          }
        }
      } catch (err) {
        if (active) {
          setError(extractErrorMessage(err, 'Unable to load doctor dashboard.'))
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

  return (
    <Layout title="Doctor Dashboard">
      {error && (
        <div className="alert-error alert-with-action" role="alert">
          <span>{error}</span>
          <button type="button" className="btn-inline" onClick={loadDashboard}>
            Retry
          </button>
        </div>
      )}

      {loading ? (
        <div className="card">Loading doctor dashboard...</div>
      ) : (
        <>
          <section className="welcome-banner">
            <div>
              <h2 className="welcome-title">
                Welcome, {doctor?.full_name || 'Doctor'}
              </h2>
              <p className="welcome-subtitle">
                {doctor?.specialization || 'Clinician'}
                {doctor?.hospital_name ? ` • ${doctor.hospital_name}` : ''}
              </p>
            </div>
            <div className="medical-id-pill">
              <span className="pill-label">Verification Status</span>
              <span className="pill-value capitalize">
                {doctor?.verification_status || 'pending'}
              </span>
            </div>
          </section>

          {doctor?.verification_status !== 'verified' && (
            <div className="alert-warning" role="status">
              Your account verification status is{' '}
              <strong className="capitalize">{doctor?.verification_status}</strong>. You can
              update your profile now, and consented patient records will be unlocked once an
              administrator approves your verification.
            </div>
          )}

          <section className="stats-grid" aria-label="Doctor summary">
            <div className="stat-card">
              <div className="stat-label">Consented Patients</div>
              <div className="stat-value">{patients.length}</div>
              <Link to="/doctor/patients" className="stat-link">
                View patient records &rarr;
              </Link>
            </div>

            <div className="stat-card">
              <div className="stat-label">Verification Status</div>
              <div className="stat-value-sm">
                <span className={verificationBadgeClass(doctor?.verification_status)}>
                  {doctor?.verification_status || 'pending'}
                </span>
              </div>
              <Link to="/doctor/profile" className="stat-link">
                Manage profile &rarr;
              </Link>
            </div>

            <div className="stat-card">
              <div className="stat-label">Accepting Patients</div>
              <div className="stat-value-sm">
                {doctor?.is_accepting_patients ? 'Yes' : 'No'}
              </div>
              <Link to="/doctor/profile" className="stat-link">
                Update availability &rarr;
              </Link>
            </div>
          </section>

          <section className="card">
            <div className="card-header">
              <h3>Consented Patients ({patients.length})</h3>
              <div className="button-row">
                {patients.length > 0 && (
                  <input
                    type="search"
                    placeholder="Search name or Medical ID..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="search-input"
                    aria-label="Search consented patients"
                  />
                )}
                <Link to="/doctor/patients" className="card-action">
                  Open Patient Access
                </Link>
              </div>
            </div>

            {doctor?.verification_status !== 'verified' ? (
              <div className="empty-state">
                Consented patients will appear here after your doctor verification is approved.
              </div>
            ) : patients.length === 0 ? (
              <div className="empty-state">
                No patients have granted you active consent yet.
              </div>
            ) : (
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Patient</th>
                      <th>Medical ID</th>
                      <th>Blood Group</th>
                      <th>Permitted Scope</th>
                      <th>Consent Expires</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {patients
                      .filter((pt) => {
                        const q = searchQuery.trim().toLowerCase()
                        if (!q) return true
                        return (
                          pt.full_name.toLowerCase().includes(q) ||
                          pt.medical_id.toLowerCase().includes(q)
                        )
                      })
                      .map((pt) => (
                      <tr key={pt.patient_id}>
                        <td className="cell-strong">{pt.full_name}</td>
                        <td>{pt.medical_id}</td>
                        <td>{pt.blood_group === 'unknown' ? 'Unknown' : pt.blood_group}</td>
                        <td>
                          <div className="scope-list">
                            {pt.can_view_history && <span className="badge">History</span>}
                            {pt.can_view_all_reports && <span className="badge">All Reports</span>}
                            {pt.can_view_prescriptions && (
                              <span className="badge">Medications</span>
                            )}
                            {!pt.can_view_history &&
                              !pt.can_view_all_reports &&
                              !pt.can_view_prescriptions && (
                                <span className="badge">Specific Reports</span>
                              )}
                          </div>
                        </td>
                        <td>{formatDate(pt.expires_at)}</td>
                        <td>
                          <Link
                            to={`/doctor/patients/${pt.patient_id}`}
                            className="btn-secondary-sm link-btn"
                          >
                            View Records
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </Layout>
  )
}
