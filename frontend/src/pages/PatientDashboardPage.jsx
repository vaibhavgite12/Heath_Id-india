import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import apiClient, { extractErrorMessage } from '../api/client'
import Layout from '../components/Layout'
import { useAuth } from '../context/AuthContext'

function formatBytes(bytes) {
  if (!bytes && bytes !== 0) return '—'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

function formatDate(value) {
  if (!value) return '—'
  return String(value).slice(0, 10)
}

export default function PatientDashboardPage() {
  const { patientProfile } = useAuth()

  const [profile, setProfile] = useState(patientProfile)
  const [historyList, setHistoryList] = useState([])
  const [allergies, setAllergies] = useState([])
  const [reports, setReports] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadDashboard = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [profileRes, historyRes, allergiesRes, reportsRes] = await Promise.all([
        apiClient.get('/api/v1/patients/me'),
        apiClient.get('/api/v1/patients/me/medical-history'),
        apiClient.get('/api/v1/patients/me/allergies'),
        apiClient.get('/api/v1/patients/me/reports'),
      ])
      setProfile(profileRes.data)
      setHistoryList(Array.isArray(historyRes.data) ? historyRes.data : [])
      setAllergies(Array.isArray(allergiesRes.data) ? allergiesRes.data : [])
      setReports(Array.isArray(reportsRes.data) ? reportsRes.data : [])
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to load dashboard data.'))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    let active = true
    async function init() {
      try {
        const [profileRes, historyRes, allergiesRes, reportsRes] = await Promise.all([
          apiClient.get('/api/v1/patients/me'),
          apiClient.get('/api/v1/patients/me/medical-history'),
          apiClient.get('/api/v1/patients/me/allergies'),
          apiClient.get('/api/v1/patients/me/reports'),
        ])
        if (!active) return
        setProfile(profileRes.data)
        setHistoryList(Array.isArray(historyRes.data) ? historyRes.data : [])
        setAllergies(Array.isArray(allergiesRes.data) ? allergiesRes.data : [])
        setReports(Array.isArray(reportsRes.data) ? reportsRes.data : [])
      } catch (err) {
        if (active) {
          setError(extractErrorMessage(err, 'Unable to load dashboard data.'))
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

  const recentReports = reports.slice(0, 5)
  const displayName = profile?.full_name || 'Patient'

  return (
    <Layout title="Patient Dashboard">
      {error && (
        <div className="alert-error alert-with-action" role="alert">
          <span>{error}</span>
          <button type="button" className="btn-inline" onClick={loadDashboard}>
            Retry
          </button>
        </div>
      )}

      <section className="welcome-banner">
        <div>
          <h2 className="welcome-title">Welcome back, {displayName}</h2>
          <p className="welcome-subtitle">
            Manage your medical history, reports, AI summaries, and health reminders in one place.
          </p>
          <div className="quick-actions">
            <Link to="/patient/reports" className="quick-action-btn">
              + Upload Report
            </Link>
            <Link to="/patient/medical-history" className="quick-action-btn">
              + Add Medical Record
            </Link>
            <Link to="/patient/reminders" className="quick-action-btn">
              + Set Reminder
            </Link>
          </div>
        </div>
        <div className="medical-id-pill">
          <span className="pill-label">Medical ID</span>
          <span className="pill-value">{profile?.medical_id || '—'}</span>
        </div>
      </section>

      {loading ? (
        <div className="card">Loading your dashboard...</div>
      ) : (
        <>
          <section className="stats-grid" aria-label="Health summary">
            <div className="stat-card">
              <div className="stat-label">Medical History Records</div>
              <div className="stat-value">{historyList.length}</div>
              <Link to="/patient/medical-history" className="stat-link">
                View history &rarr;
              </Link>
            </div>

            <div className="stat-card">
              <div className="stat-label">Recorded Allergies</div>
              <div className="stat-value">{allergies.length}</div>
              <Link to="/patient/medical-history" className="stat-link">
                View records &rarr;
              </Link>
            </div>

            <div className="stat-card">
              <div className="stat-label">Medical Reports</div>
              <div className="stat-value">{reports.length}</div>
              <Link to="/patient/reports" className="stat-link">
                View reports &rarr;
              </Link>
            </div>
          </section>

          <div className="dashboard-grid">
            <section className="card">
              <div className="card-header">
                <h3>Basic Profile</h3>
                <Link to="/patient/profile" className="card-action">
                  Edit Profile
                </Link>
              </div>
              {profile ? (
                <dl className="info-list">
                  <div className="info-row">
                    <dt>Full Name</dt>
                    <dd>{profile.full_name}</dd>
                  </div>
                  <div className="info-row">
                    <dt>Email</dt>
                    <dd>{profile.email || '—'}</dd>
                  </div>
                  <div className="info-row">
                    <dt>Phone</dt>
                    <dd>{profile.phone || 'Not provided'}</dd>
                  </div>
                  <div className="info-row">
                    <dt>Date of Birth</dt>
                    <dd>{formatDate(profile.date_of_birth)}</dd>
                  </div>
                  <div className="info-row">
                    <dt>Gender</dt>
                    <dd className="capitalize">{profile.gender || '—'}</dd>
                  </div>
                  <div className="info-row">
                    <dt>Blood Group</dt>
                    <dd>{profile.blood_group === 'unknown' ? 'Unknown' : profile.blood_group}</dd>
                  </div>
                  <div className="info-row">
                    <dt>Address</dt>
                    <dd>{profile.address || 'Not provided'}</dd>
                  </div>
                </dl>
              ) : (
                <div className="empty-state">Profile details are unavailable.</div>
              )}
            </section>

            <section className="card">
              <div className="card-header">
                <h3>Recent Medical Reports</h3>
                <Link to="/patient/reports" className="card-action">
                  All Reports
                </Link>
              </div>
              {recentReports.length === 0 ? (
                <div className="empty-state">
                  No medical reports uploaded yet. Upload your first PDF or image report from the
                  Medical Reports page.
                </div>
              ) : (
                <div className="table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Title</th>
                        <th>Category</th>
                        <th>Date</th>
                        <th>Size</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {recentReports.map((rep) => (
                        <tr key={rep.id}>
                          <td className="cell-strong">{rep.title}</td>
                          <td>{rep.category?.name || '—'}</td>
                          <td>{formatDate(rep.report_date || rep.uploaded_at)}</td>
                          <td>{formatBytes(rep.file_size_bytes)}</td>
                          <td>
                            <span className="badge">{rep.status}</span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </div>
        </>
      )}
    </Layout>
  )
}
