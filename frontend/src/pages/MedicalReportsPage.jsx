import { useCallback, useEffect, useRef, useState } from 'react'
import apiClient, { extractErrorMessage } from '../api/client'
import Layout from '../components/Layout'

const ALLOWED_EXTENSIONS = ['.pdf', '.jpg', '.jpeg', '.png']
const MAX_UPLOAD_BYTES = 10 * 1024 * 1024

function formatBytes(bytes) {
  if (!bytes && bytes !== 0) return '—'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

function formatDate(value) {
  return value ? String(value).slice(0, 10) : '—'
}

export default function MedicalReportsPage() {
  const fileInputRef = useRef(null)

  const [categories, setCategories] = useState([])
  const [reports, setReports] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const [categoryId, setCategoryId] = useState('')
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [reportDate, setReportDate] = useState('')
  const [selectedFile, setSelectedFile] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)

  const [downloadingId, setDownloadingId] = useState(null)
  const [confirmDeleteId, setConfirmDeleteId] = useState(null)
  const [deletingId, setDeletingId] = useState(null)

  const [summaryLanguage, setSummaryLanguage] = useState('en')
  const [summarizingId, setSummarizingId] = useState(null)
  const [activeSummary, setActiveSummary] = useState(null)
  const [summaryReportTitle, setSummaryReportTitle] = useState('')
  const [summaryError, setSummaryError] = useState('')

  const loadData = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [catRes, repRes] = await Promise.all([
        apiClient.get('/api/v1/report-categories'),
        apiClient.get('/api/v1/patients/me/reports'),
      ])
      const cats = Array.isArray(catRes.data) ? catRes.data : []
      setCategories(cats)
      setCategoryId((prev) => prev || (cats[0]?.id ?? ''))
      setReports(Array.isArray(repRes.data) ? repRes.data : [])
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to load medical reports.'))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    let active = true
    async function init() {
      try {
        const [catRes, repRes] = await Promise.all([
          apiClient.get('/api/v1/report-categories'),
          apiClient.get('/api/v1/patients/me/reports'),
        ])
        if (!active) return
        const cats = Array.isArray(catRes.data) ? catRes.data : []
        setCategories(cats)
        if (cats[0]?.id) setCategoryId(cats[0].id)
        setReports(Array.isArray(repRes.data) ? repRes.data : [])
      } catch (err) {
        if (active) {
          setError(extractErrorMessage(err, 'Unable to load medical reports.'))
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

  function handleFileChange(event) {
    const file = event.target.files?.[0] || null
    setSelectedFile(file)
  }

  async function handleUpload(event) {
    event.preventDefault()
    setError('')
    setSuccess('')

    const cleanedTitle = title.trim()
    if (cleanedTitle.length < 2 || cleanedTitle.length > 200) {
      setError('Report title must be between 2 and 200 characters.')
      return
    }
    if (!categoryId) {
      setError('Please select a report category.')
      return
    }
    if (!selectedFile) {
      setError('Please choose a PDF, JPG, or PNG file to upload.')
      return
    }

    const lowerName = selectedFile.name.toLowerCase()
    const hasValidExt = ALLOWED_EXTENSIONS.some((ext) => lowerName.endsWith(ext))
    if (!hasValidExt) {
      setError('Only PDF, JPG, JPEG, and PNG files are allowed.')
      return
    }
    if (selectedFile.size === 0) {
      setError('Selected file is empty.')
      return
    }
    if (selectedFile.size > MAX_UPLOAD_BYTES) {
      setError('File exceeds the 10 MB maximum upload limit.')
      return
    }

    const today = new Date().toISOString().slice(0, 10)
    if (reportDate && reportDate > today) {
      setError('Report date cannot be in the future.')
      return
    }

    const formData = new FormData()
    formData.append('category_id', categoryId)
    formData.append('title', cleanedTitle)
    if (description.trim()) {
      formData.append('description', description.trim())
    }
    if (reportDate) {
      formData.append('report_date', reportDate)
    }
    formData.append('file', selectedFile)

    setUploading(true)
    setUploadProgress(0)
    try {
      const response = await apiClient.post('/api/v1/patients/me/reports', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: (progressEvent) => {
          if (progressEvent.total) {
            setUploadProgress(
              Math.round((progressEvent.loaded * 100) / progressEvent.total)
            )
          }
        },
      })
      setReports((prev) => [response.data, ...prev])
      setTitle('')
      setDescription('')
      setReportDate('')
      setSelectedFile(null)
      if (fileInputRef.current) fileInputRef.current.value = ''
      setSuccess('Medical report uploaded successfully.')
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to upload medical report.'))
    } finally {
      setUploading(false)
      setUploadProgress(0)
    }
  }

  async function handleDownload(report) {
    setError('')
    setDownloadingId(report.id)
    try {
      const response = await apiClient.get(
        `/api/v1/patients/me/reports/${report.id}/download`,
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
      setError(extractErrorMessage(err, 'Unable to download medical report.'))
    } finally {
      setDownloadingId(null)
    }
  }

  async function handleDelete(reportId) {
    setError('')
    setSuccess('')
    setDeletingId(reportId)
    try {
      await apiClient.delete(`/api/v1/patients/me/reports/${reportId}`)
      setReports((prev) => prev.filter((r) => r.id !== reportId))
      if (activeSummary?.report_id === reportId) {
        setActiveSummary(null)
        setSummaryReportTitle('')
      }
      setConfirmDeleteId(null)
      setSuccess('Medical report deleted.')
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to delete medical report.'))
    } finally {
      setDeletingId(null)
    }
  }

  async function handleGenerateSummary(report) {
    setSummaryError('')
    setSummarizingId(report.id)
    setSummaryReportTitle(report.title)
    try {
      const response = await apiClient.post(
        `/api/v1/patients/me/reports/${report.id}/ai-summary`,
        { language: summaryLanguage }
      )
      setActiveSummary(response.data)
    } catch (err) {
      setSummaryError(
        extractErrorMessage(err, 'Unable to generate AI summary for this report.')
      )
    } finally {
      setSummarizingId(null)
    }
  }

  async function handleViewExistingSummary(report) {
    setSummaryError('')
    setSummarizingId(report.id)
    setSummaryReportTitle(report.title)
    try {
      const response = await apiClient.get(
        `/api/v1/patients/me/reports/${report.id}/ai-summary`,
        { params: { language: summaryLanguage } }
      )
      setActiveSummary(response.data)
    } catch (err) {
      if (err?.response?.status === 404) {
        await handleGenerateSummary(report)
        return
      }
      setSummaryError(extractErrorMessage(err, 'Unable to load AI summary.'))
    } finally {
      setSummarizingId(null)
    }
  }

  return (
    <Layout title="Medical Reports">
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
            <h3>Upload Medical Report</h3>
            <p className="muted-text">
              Supported formats: PDF, JPG, JPEG, PNG (up to 10 MB).
            </p>
          </div>
        </div>

        <form onSubmit={handleUpload} className="auth-form" noValidate>
          <div className="form-row">
            <div className="form-group">
              <label htmlFor="report_title">Report Title</label>
              <input
                id="report_title"
                type="text"
                placeholder="e.g., Complete Blood Count"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                disabled={uploading}
                required
              />
            </div>

            <div className="form-group">
              <label htmlFor="report_category">Category</label>
              <select
                id="report_category"
                value={categoryId}
                onChange={(e) => setCategoryId(e.target.value)}
                disabled={uploading || categories.length === 0}
              >
                {categories.map((cat) => (
                  <option key={cat.id} value={cat.id}>
                    {cat.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label htmlFor="report_date">Report Date (optional)</label>
              <input
                id="report_date"
                type="date"
                value={reportDate}
                onChange={(e) => setReportDate(e.target.value)}
                disabled={uploading}
              />
            </div>

            <div className="form-group">
              <label htmlFor="report_file">Report File (PDF, JPG, PNG)</label>
              <input
                ref={fileInputRef}
                id="report_file"
                type="file"
                accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png"
                onChange={handleFileChange}
                disabled={uploading}
                required
              />
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="report_description">Description (optional)</label>
            <textarea
              id="report_description"
              rows={2}
              placeholder="Optional notes about this lab test or scan..."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              disabled={uploading}
            />
          </div>

          {uploading && (
            <div className="progress-wrap" aria-label="Upload progress">
              <div className="progress-bar" style={{ width: `${uploadProgress}%` }} />
            </div>
          )}

          <div className="button-row">
            <button type="submit" className="btn-primary-inline" disabled={uploading}>
              {uploading ? `Uploading (${uploadProgress}%)...` : 'Upload Report'}
            </button>
          </div>
        </form>
      </section>

      <section className="card">
        <div className="card-header">
          <h3>Your Uploaded Reports</h3>
          <div className="button-row">
            <div className="filter-group">
              <label htmlFor="summary_language" className="filter-label">
                AI Summary Language:
              </label>
              <select
                id="summary_language"
                value={summaryLanguage}
                onChange={(e) => setSummaryLanguage(e.target.value)}
                className="filter-select"
              >
                <option value="en">English</option>
                <option value="mr">Marathi (मराठी)</option>
              </select>
            </div>
            <button type="button" className="btn-secondary-inline" onClick={loadData}>
              Refresh
            </button>
          </div>
        </div>

        {loading ? (
          <div>Loading medical reports...</div>
        ) : reports.length === 0 ? (
          <div className="empty-state">
            No medical reports uploaded yet. Use the form above to upload your first report.
          </div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Title</th>
                  <th>Category</th>
                  <th>Description</th>
                  <th>Uploaded</th>
                  <th>Size</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {reports.map((rep) => (
                  <tr key={rep.id}>
                    <td>
                      <div className="cell-strong">{rep.title}</div>
                      <div className="cell-muted">{rep.original_filename}</div>
                    </td>
                    <td>{rep.category?.name || '—'}</td>
                    <td className="notes-cell">{rep.description || '—'}</td>
                    <td>{formatDate(rep.uploaded_at)}</td>
                    <td>{formatBytes(rep.file_size_bytes)}</td>
                    <td>
                      <span className="badge">{rep.status}</span>
                    </td>
                    <td>
                      {confirmDeleteId === rep.id ? (
                        <div className="table-actions">
                          <button
                            type="button"
                            className="btn-danger-sm"
                            disabled={deletingId === rep.id}
                            onClick={() => handleDelete(rep.id)}
                          >
                            {deletingId === rep.id ? 'Deleting...' : 'Confirm'}
                          </button>
                          <button
                            type="button"
                            className="btn-secondary-sm"
                            disabled={deletingId === rep.id}
                            onClick={() => setConfirmDeleteId(null)}
                          >
                            Cancel
                          </button>
                        </div>
                      ) : (
                        <div className="table-actions">
                          <button
                            type="button"
                            className="btn-primary-sm"
                            disabled={summarizingId === rep.id}
                            onClick={() => handleGenerateSummary(rep)}
                          >
                            {summarizingId === rep.id ? 'Summarizing...' : 'Generate AI Summary'}
                          </button>
                          <button
                            type="button"
                            className="btn-secondary-sm"
                            disabled={summarizingId === rep.id}
                            onClick={() => handleViewExistingSummary(rep)}
                          >
                            View Summary
                          </button>
                          <button
                            type="button"
                            className="btn-secondary-sm"
                            disabled={downloadingId === rep.id}
                            onClick={() => handleDownload(rep)}
                          >
                            {downloadingId === rep.id ? 'Downloading...' : 'Download'}
                          </button>
                          <button
                            type="button"
                            className="btn-danger-sm"
                            onClick={() => setConfirmDeleteId(rep.id)}
                          >
                            Delete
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

      {summaryError && (
        <div className="alert-error" role="alert">
          {summaryError}
        </div>
      )}

      {summarizingId && (
        <section className="card">
          <div>Generating AI summary for &ldquo;{summaryReportTitle}&rdquo;...</div>
        </section>
      )}

      {activeSummary && !summarizingId && (
        <section className="card summary-card" aria-label="AI Medical Report Summary">
          <div className="card-header">
            <div>
              <h3>AI Report Summary: {summaryReportTitle}</h3>
              <p className="muted-text">
                Type: <strong>{activeSummary.report_type || 'Medical Report'}</strong> &bull;
                Language:{' '}
                <strong>{activeSummary.language === 'mr' ? 'Marathi' : 'English'}</strong> &bull;
                Model: {activeSummary.model_version}
              </p>
            </div>
            <button
              type="button"
              className="btn-secondary-sm"
              onClick={() => setActiveSummary(null)}
            >
              Close
            </button>
          </div>

          <div className="alert-warning" role="note">
            <strong>Doctor Review Required:</strong> {activeSummary.disclaimer}
          </div>

          <div className="summary-block">
            <h4>Report Overview</h4>
            <p>{activeSummary.report_overview || '—'}</p>
          </div>

          <div className="summary-block">
            <h4>Simple Explanation</h4>
            <p>{activeSummary.simple_explanation || '—'}</p>
          </div>

          <div className="summary-two-col">
            <div className="summary-subcard summary-normal">
              <h4>Normal Values</h4>
              {activeSummary.normal_values?.length > 0 ? (
                <ul>
                  {activeSummary.normal_values.map((item, idx) => (
                    <li key={idx}>{item}</li>
                  ))}
                </ul>
              ) : (
                <p className="muted-text">None listed.</p>
              )}
            </div>

            <div className="summary-subcard summary-abnormal">
              <h4>Abnormal Values</h4>
              {activeSummary.abnormal_values?.length > 0 ? (
                <ul>
                  {activeSummary.abnormal_values.map((item, idx) => (
                    <li key={idx}>{item}</li>
                  ))}
                </ul>
              ) : (
                <p className="muted-text">No abnormal values flagged.</p>
              )}
            </div>
          </div>

          {activeSummary.important_parameters?.length > 0 && (
            <div className="summary-block">
              <h4>Important Parameters</h4>
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Parameter</th>
                      <th>Value</th>
                      <th>Unit</th>
                      <th>Reference Range</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {activeSummary.important_parameters.map((param, idx) => (
                      <tr key={`${param.name}-${idx}`}>
                        <td className="cell-strong">{param.name}</td>
                        <td>{param.value || '—'}</td>
                        <td>{param.unit || '—'}</td>
                        <td>{param.reference_range || '—'}</td>
                        <td>
                          <span
                            className={`badge ${
                              param.status === 'normal'
                                ? 'badge-success'
                                : param.status === 'unknown'
                                  ? ''
                                  : 'badge-danger'
                            }`}
                          >
                            {param.status}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {activeSummary.reference_ranges?.length > 0 && (
            <div className="summary-block">
              <h4>Reference Ranges</h4>
              <ul>
                {activeSummary.reference_ranges.map((item, idx) => (
                  <li key={idx}>{item}</li>
                ))}
              </ul>
            </div>
          )}

          {activeSummary.questions_for_doctor?.length > 0 && (
            <div className="summary-block">
              <h4>Questions to Ask Your Doctor</h4>
              <ul>
                {activeSummary.questions_for_doctor.map((q, idx) => (
                  <li key={idx}>{q}</li>
                ))}
              </ul>
            </div>
          )}
        </section>
      )}
    </Layout>
  )
}
