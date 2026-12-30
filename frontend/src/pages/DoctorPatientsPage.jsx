import { useCallback, useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import apiClient, { extractErrorMessage } from '../api/client'
import Layout from '../components/Layout'

function formatDate(value) {
  return value ? String(value).slice(0, 10) : '—'
}

export default function DoctorPatientsPage() {
  const { patientId } = useParams()
  const navigate = useNavigate()

  const [patients, setPatients] = useState([])
  const [loadingPatients, setLoadingPatients] = useState(true)
  const [listError, setListError] = useState('')

  const [manualSelectedId, setManualSelectedId] = useState('')
  const selectedId = patientId || manualSelectedId
  const [loadingDetail, setLoadingDetail] = useState(false)
  const [downloadingId, setDownloadingId] = useState(null)
  const [detailError, setDetailError] = useState('')

  const [historyState, setHistoryState] = useState({ data: [], denied: '' })
  const [allergiesState, setAllergiesState] = useState({ data: [], denied: '' })
  const [reportsState, setReportsState] = useState({ data: [], denied: '' })
  const [medsState, setMedsState] = useState({
    prescriptions: [],
    schedules: [],
    denied: '',
  })

  const loadPatients = useCallback(async () => {
    setLoadingPatients(true)
    setListError('')
    try {
      const res = await apiClient.get('/api/v1/doctors/me/patients')
      const rows = Array.isArray(res.data) ? res.data : []
      setPatients(rows)
      setManualSelectedId((prev) => prev || rows[0]?.patient_id || '')
    } catch (err) {
      setListError(
        extractErrorMessage(
          err,
          'Unable to load consented patients. Ensure your doctor account is verified.'
        )
      )
    } finally {
      setLoadingPatients(false)
    }
  }, [])

  useEffect(() => {
    let active = true
    async function init() {
      try {
        const res = await apiClient.get('/api/v1/doctors/me/patients')
        if (!active) return
        const rows = Array.isArray(res.data) ? res.data : []
        setPatients(rows)
        if (!patientId && rows[0]?.patient_id) {
          setManualSelectedId(rows[0].patient_id)
        }
      } catch (err) {
        if (active) {
          setListError(
            extractErrorMessage(
              err,
              'Unable to load consented patients. Ensure your doctor account is verified.'
            )
          )
        }
      } finally {
        if (active) setLoadingPatients(false)
      }
    }
    init()
    return () => {
      active = false
    }
  }, [patientId])

  useEffect(() => {
    if (!selectedId) return
    let active = true

    async function loadPatientRecords() {
      setLoadingDetail(true)
      setDetailError('')
      try {
        const [histRes, algRes, repRes, medRes] = await Promise.allSettled([
          apiClient.get(`/api/v1/doctors/me/patients/${selectedId}/medical-history`),
          apiClient.get(`/api/v1/doctors/me/patients/${selectedId}/allergies`),
          apiClient.get(`/api/v1/doctors/me/patients/${selectedId}/reports`),
          apiClient.get(`/api/v1/doctors/me/patients/${selectedId}/medications`),
        ])
        if (!active) return

        if (histRes.status === 'fulfilled') {
          setHistoryState({ data: histRes.value.data || [], denied: '' })
        } else {
          setHistoryState({
            data: [],
            denied: extractErrorMessage(histRes.reason, 'Medical history access denied.'),
          })
        }

        if (algRes.status === 'fulfilled') {
          setAllergiesState({ data: algRes.value.data || [], denied: '' })
        } else {
          setAllergiesState({
            data: [],
            denied: extractErrorMessage(algRes.reason, 'Allergies access denied.'),
          })
        }

        if (repRes.status === 'fulfilled') {
          setReportsState({ data: repRes.value.data || [], denied: '' })
        } else {
          setReportsState({
            data: [],
            denied: extractErrorMessage(repRes.reason, 'Reports access denied.'),
          })
        }

        if (medRes.status === 'fulfilled') {
          setMedsState({
            prescriptions: medRes.value.data?.prescriptions || [],
            schedules: medRes.value.data?.medication_schedules || [],
            denied: '',
          })
        } else {
          setMedsState({
            prescriptions: [],
            schedules: [],
            denied: extractErrorMessage(medRes.reason, 'Medications access denied.'),
          })
        }
      } finally {
        if (active) setLoadingDetail(false)
      }
    }

    loadPatientRecords()
    return () => {
      active = false
    }
  }, [selectedId])

  async function handleDownloadReport(report) {
    setDetailError('')
    setDownloadingId(report.id)
    try {
      const response = await apiClient.get(
        `/api/v1/doctors/me/patients/${selectedId}/reports/${report.id}/download`,
        { responseType: 'blob' }
      )
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', report.original_filename || `${report.title}.pdf`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)
    } catch (err) {
      setDetailError(extractErrorMessage(err, 'Unable to download patient report.'))
    } finally {
      setDownloadingId(null)
    }
  }

  const activePatient = patients.find((p) => p.patient_id === selectedId) || null

  return (
    <Layout title="Consented Patients">
      {listError && (
        <div className="alert-error alert-with-action" role="alert">
          <span>{listError}</span>
          <button type="button" className="btn-inline" onClick={loadPatients}>
            Retry
          </button>
        </div>
      )}

      {detailError && (
        <div className="alert-error" role="alert">
          {detailError}
        </div>
      )}

      {loadingPatients ? (
        <div className="card">Loading consented patients...</div>
      ) : patients.length === 0 && !listError ? (
        <div className="card empty-state">
          No patients have granted you active consent yet.
        </div>
      ) : (
        <div className="doctor-patients-grid">
          <section className="card">
            <div className="card-header">
              <h3>Patients ({patients.length})</h3>
              <button type="button" className="btn-secondary-sm" onClick={loadPatients}>
                Refresh
              </button>
            </div>
            <div className="patient-selector-list">
              {patients.map((pt) => (
                <button
                  key={pt.patient_id}
                  type="button"
                  className={`patient-selector-item ${
                    pt.patient_id === selectedId ? 'patient-selector-active' : ''
                  }`}
                  onClick={() => {
                    setManualSelectedId(pt.patient_id)
                    navigate(`/doctor/patients/${pt.patient_id}`)
                  }}
                >
                  <div className="cell-strong">{pt.full_name}</div>
                  <div className="cell-muted">
                    {pt.medical_id} &bull; Expires {formatDate(pt.expires_at)}
                  </div>
                </button>
              ))}
            </div>
          </section>

          <div className="patient-records-col">
            {activePatient && (
              <section className="card">
                <div className="card-header">
                  <div>
                    <h3>{activePatient.full_name}</h3>
                    <p className="muted-text">
                      Medical ID: <strong>{activePatient.medical_id}</strong> &bull; DOB:{' '}
                      {formatDate(activePatient.date_of_birth)} &bull; Blood Group:{' '}
                      {activePatient.blood_group === 'unknown'
                        ? 'Unknown'
                        : activePatient.blood_group}
                    </p>
                  </div>
                </div>
              </section>
            )}

            {loadingDetail ? (
              <div className="card">Loading authorized patient records...</div>
            ) : selectedId ? (
              <>
                <section className="card">
                  <div className="card-header">
                    <h3>Medical History</h3>
                  </div>
                  {historyState.denied ? (
                    <div className="alert-warning">{historyState.denied}</div>
                  ) : historyState.data.length === 0 ? (
                    <div className="empty-state">No medical history records found.</div>
                  ) : (
                    <div className="table-wrap">
                      <table className="data-table">
                        <thead>
                          <tr>
                            <th>Type</th>
                            <th>Condition</th>
                            <th>Status</th>
                            <th>Onset</th>
                            <th>Notes</th>
                          </tr>
                        </thead>
                        <tbody>
                          {historyState.data.map((h) => (
                            <tr key={h.id}>
                              <td className="capitalize">
                                {String(h.entry_type).replace(/_/g, ' ')}
                              </td>
                              <td>{h.condition?.name || 'General'}</td>
                              <td>
                                <span className="badge">{h.status}</span>
                              </td>
                              <td>{formatDate(h.onset_on)}</td>
                              <td className="notes-cell">{h.notes || '—'}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </section>

                <section className="card">
                  <div className="card-header">
                    <h3>Allergies</h3>
                  </div>
                  {allergiesState.denied ? (
                    <div className="alert-warning">{allergiesState.denied}</div>
                  ) : allergiesState.data.length === 0 ? (
                    <div className="empty-state">No allergies recorded.</div>
                  ) : (
                    <div className="table-wrap">
                      <table className="data-table">
                        <thead>
                          <tr>
                            <th>Allergy</th>
                            <th>Category</th>
                            <th>Severity</th>
                            <th>Reaction</th>
                          </tr>
                        </thead>
                        <tbody>
                          {allergiesState.data.map((alg) => (
                            <tr key={alg.id}>
                              <td className="cell-strong">{alg.allergy?.name || '—'}</td>
                              <td className="capitalize">{alg.allergy?.category || '—'}</td>
                              <td>
                                <span className="badge">{alg.severity}</span>
                              </td>
                              <td>{alg.reaction || '—'}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </section>

                <section className="card">
                  <div className="card-header">
                    <h3>Medical Reports</h3>
                  </div>
                  {reportsState.denied ? (
                    <div className="alert-warning">{reportsState.denied}</div>
                  ) : reportsState.data.length === 0 ? (
                    <div className="empty-state">No accessible medical reports.</div>
                  ) : (
                    <div className="table-wrap">
                      <table className="data-table">
                        <thead>
                          <tr>
                            <th>Title</th>
                            <th>Uploaded</th>
                            <th>Status</th>
                            <th>Action</th>
                          </tr>
                        </thead>
                        <tbody>
                          {reportsState.data.map((rep) => (
                            <tr key={rep.id}>
                              <td>
                                <div className="cell-strong">{rep.title}</div>
                                <div className="cell-muted">{rep.original_filename}</div>
                              </td>
                              <td>{formatDate(rep.uploaded_at)}</td>
                              <td>
                                <span className="badge">{rep.status}</span>
                              </td>
                              <td>
                                <button
                                  type="button"
                                  className="btn-secondary-sm"
                                  disabled={downloadingId === rep.id}
                                  onClick={() => handleDownloadReport(rep)}
                                >
                                  {downloadingId === rep.id ? 'Downloading...' : 'Download'}
                                </button>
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
                    <h3>Medications &amp; Prescriptions</h3>
                  </div>
                  {medsState.denied ? (
                    <div className="alert-warning">{medsState.denied}</div>
                  ) : medsState.prescriptions.length === 0 && medsState.schedules.length === 0 ? (
                    <div className="empty-state">No prescriptions or medication schedules.</div>
                  ) : (
                    <div className="meds-summary">
                      {medsState.schedules.length > 0 && (
                        <div className="table-wrap">
                          <table className="data-table">
                            <thead>
                              <tr>
                                <th>Medication</th>
                                <th>Dose</th>
                                <th>Times</th>
                                <th>Start Date</th>
                              </tr>
                            </thead>
                            <tbody>
                              {medsState.schedules.map((s) => (
                                <tr key={s.id}>
                                  <td className="cell-strong">{s.medication_name}</td>
                                  <td>{s.dose}</td>
                                  <td>{(s.times_of_day || []).join(', ')}</td>
                                  <td>{formatDate(s.start_date)}</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      )}
                      {medsState.prescriptions.length > 0 && (
                        <div className="prescriptions-list">
                          {medsState.prescriptions.map((rx) => (
                            <div key={rx.id} className="rx-box">
                              <div className="cell-strong">
                                Prescription ({rx.status}) &bull; Issued {formatDate(rx.issued_at)}
                              </div>
                              <ul>
                                {(rx.items || []).map((item) => (
                                  <li key={item.id}>
                                    {item.medicine_name} — {item.dosage}, {item.frequency}
                                  </li>
                                ))}
                              </ul>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </section>
              </>
            ) : null}
          </div>
        </div>
      )}
    </Layout>
  )
}
