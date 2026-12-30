import { useCallback, useEffect, useState } from 'react'
import apiClient, { extractErrorMessage } from '../api/client'
import Layout from '../components/Layout'

const ENTRY_TYPES = [
  { value: 'disease', label: 'Disease' },
  { value: 'chronic_condition', label: 'Chronic Condition' },
  { value: 'medical_note', label: 'Medical Note' },
]

const STATUS_OPTIONS = [
  { value: 'active', label: 'Active' },
  { value: 'resolved', label: 'Resolved' },
  { value: 'unknown', label: 'Unknown' },
]

const EMPTY_FORM = {
  entry_type: 'chronic_condition',
  status: 'active',
  onset_on: '',
  resolved_on: '',
  notes: '',
}

function formatEntryType(value) {
  return String(value || '').replace(/_/g, ' ')
}

function formatDate(value) {
  return value ? String(value).slice(0, 10) : '—'
}

function validateHistoryForm(form) {
  const today = new Date().toISOString().slice(0, 10)
  if (form.onset_on && form.onset_on > today) {
    return 'Onset date cannot be in the future.'
  }
  if (form.resolved_on && form.resolved_on > today) {
    return 'Resolved date cannot be in the future.'
  }
  if (form.onset_on && form.resolved_on && form.resolved_on < form.onset_on) {
    return 'Resolved date cannot be earlier than onset date.'
  }
  if (form.notes.trim().length > 5000) {
    return 'Notes must be 5000 characters or fewer.'
  }
  return ''
}

export default function MedicalHistoryPage() {
  const [records, setRecords] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const [showForm, setShowForm] = useState(false)
  const [editingId, setEditingId] = useState(null)
  const [form, setForm] = useState(EMPTY_FORM)
  const [saving, setSaving] = useState(false)
  const [confirmDeleteId, setConfirmDeleteId] = useState(null)
  const [deletingId, setDeletingId] = useState(null)

  const loadRecords = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const response = await apiClient.get('/api/v1/patients/me/medical-history')
      setRecords(Array.isArray(response.data) ? response.data : [])
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to load medical history records.'))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    let active = true
    async function init() {
      try {
        const response = await apiClient.get('/api/v1/patients/me/medical-history')
        if (active) {
          setRecords(Array.isArray(response.data) ? response.data : [])
        }
      } catch (err) {
        if (active) {
          setError(extractErrorMessage(err, 'Unable to load medical history records.'))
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

  function openAddForm() {
    setError('')
    setSuccess('')
    setEditingId(null)
    setForm(EMPTY_FORM)
    setShowForm(true)
  }

  function openEditForm(record) {
    setError('')
    setSuccess('')
    setEditingId(record.id)
    setForm({
      entry_type: record.entry_type,
      status: record.status,
      onset_on: record.onset_on ? String(record.onset_on).slice(0, 10) : '',
      resolved_on: record.resolved_on ? String(record.resolved_on).slice(0, 10) : '',
      notes: record.notes || '',
    })
    setShowForm(true)
  }

  function handleCancelForm() {
    setShowForm(false)
    setEditingId(null)
    setForm(EMPTY_FORM)
  }

  function handleChange(event) {
    const { name, value } = event.target
    setForm((prev) => ({ ...prev, [name]: value }))
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setSuccess('')

    const validationError = validateHistoryForm(form)
    if (validationError) {
      setError(validationError)
      return
    }

    const payload = {
      entry_type: form.entry_type,
      status: form.status,
      onset_on: form.onset_on || null,
      resolved_on: form.resolved_on || null,
      notes: form.notes.trim() || null,
    }

    setSaving(true)
    try {
      if (editingId) {
        const response = await apiClient.put(
          `/api/v1/patients/me/medical-history/${editingId}`,
          payload
        )
        setRecords((prev) =>
          prev.map((item) => (item.id === editingId ? response.data : item))
        )
        setSuccess('Medical history record updated successfully.')
      } else {
        const response = await apiClient.post('/api/v1/patients/me/medical-history', payload)
        setRecords((prev) => [response.data, ...prev])
        setSuccess('Medical history record added successfully.')
      }
      handleCancelForm()
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to save medical history record.'))
    } finally {
      setSaving(false)
    }
  }

  async function handleDelete(historyId) {
    setError('')
    setSuccess('')
    setDeletingId(historyId)
    try {
      await apiClient.delete(`/api/v1/patients/me/medical-history/${historyId}`)
      setRecords((prev) => prev.filter((item) => item.id !== historyId))
      setConfirmDeleteId(null)
      setSuccess('Medical history record deleted.')
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to delete medical history record.'))
    } finally {
      setDeletingId(null)
    }
  }

  return (
    <Layout title="Medical History">
      <div className="page-actions-bar">
        <div>
          <h2 className="section-title">Your Medical History</h2>
          <p className="muted-text">
            Track diagnoses, chronic conditions, and clinical notes stored securely.
          </p>
        </div>
        <div className="button-row">
          <button type="button" className="btn-secondary-inline" onClick={loadRecords}>
            Refresh
          </button>
          {!showForm && (
            <button type="button" className="btn-primary-inline" onClick={openAddForm}>
              + Add Medical Record
            </button>
          )}
        </div>
      </div>

      {error && (
        <div className="alert-error alert-with-action" role="alert">
          <span>{error}</span>
          <button type="button" className="btn-inline" onClick={loadRecords}>
            Retry
          </button>
        </div>
      )}

      {success && (
        <div className="alert-success" role="status">
          {success}
        </div>
      )}

      {showForm && (
        <section className="card">
          <div className="card-header">
            <h3>{editingId ? 'Edit Medical History Record' : 'Add Medical History Record'}</h3>
          </div>
          <form onSubmit={handleSubmit} className="auth-form" noValidate>
            <div className="form-row">
              <div className="form-group">
                <label htmlFor="entry_type">Record Type</label>
                <select
                  id="entry_type"
                  name="entry_type"
                  value={form.entry_type}
                  onChange={handleChange}
                  disabled={saving}
                >
                  {ENTRY_TYPES.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label htmlFor="status">Status</label>
                <select
                  id="status"
                  name="status"
                  value={form.status}
                  onChange={handleChange}
                  disabled={saving}
                >
                  {STATUS_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label htmlFor="onset_on">Onset Date (optional)</label>
                <input
                  id="onset_on"
                  name="onset_on"
                  type="date"
                  value={form.onset_on}
                  onChange={handleChange}
                  disabled={saving}
                />
              </div>

              <div className="form-group">
                <label htmlFor="resolved_on">Resolved Date (optional)</label>
                <input
                  id="resolved_on"
                  name="resolved_on"
                  type="date"
                  value={form.resolved_on}
                  onChange={handleChange}
                  disabled={saving}
                />
              </div>
            </div>

            <div className="form-group">
              <label htmlFor="notes">Clinical Notes / Description (optional)</label>
              <textarea
                id="notes"
                name="notes"
                rows={3}
                placeholder="Describe symptoms, diagnosis details, or ongoing management..."
                value={form.notes}
                onChange={handleChange}
                disabled={saving}
              />
            </div>

            <div className="button-row">
              <button type="submit" className="btn-primary-inline" disabled={saving}>
                {saving ? 'Saving...' : editingId ? 'Save Changes' : 'Add Record'}
              </button>
              <button
                type="button"
                className="btn-secondary-inline"
                onClick={handleCancelForm}
                disabled={saving}
              >
                Cancel
              </button>
            </div>
          </form>
        </section>
      )}

      <section className="card">
        {loading ? (
          <div>Loading medical history...</div>
        ) : records.length === 0 ? (
          <div className="empty-state">
            No medical history records found. Click &ldquo;+ Add Medical Record&rdquo; to add your
            first entry.
          </div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Type</th>
                  <th>Condition</th>
                  <th>Status</th>
                  <th>Onset Date</th>
                  <th>Resolved Date</th>
                  <th>Notes</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {records.map((rec) => (
                  <tr key={rec.id}>
                    <td className="capitalize">{formatEntryType(rec.entry_type)}</td>
                    <td>
                      {rec.condition
                        ? `${rec.condition.name}${rec.condition.icd10_code ? ` (${rec.condition.icd10_code})` : ''}`
                        : 'General entry'}
                    </td>
                    <td>
                      <span className="badge">{rec.status}</span>
                    </td>
                    <td>{formatDate(rec.onset_on)}</td>
                    <td>{formatDate(rec.resolved_on)}</td>
                    <td className="notes-cell">{rec.notes || '—'}</td>
                    <td>
                      {confirmDeleteId === rec.id ? (
                        <div className="table-actions">
                          <button
                            type="button"
                            className="btn-danger-sm"
                            disabled={deletingId === rec.id}
                            onClick={() => handleDelete(rec.id)}
                          >
                            {deletingId === rec.id ? 'Deleting...' : 'Confirm'}
                          </button>
                          <button
                            type="button"
                            className="btn-secondary-sm"
                            disabled={deletingId === rec.id}
                            onClick={() => setConfirmDeleteId(null)}
                          >
                            Cancel
                          </button>
                        </div>
                      ) : (
                        <div className="table-actions">
                          <button
                            type="button"
                            className="btn-secondary-sm"
                            onClick={() => openEditForm(rec)}
                          >
                            Edit
                          </button>
                          <button
                            type="button"
                            className="btn-danger-sm"
                            onClick={() => setConfirmDeleteId(rec.id)}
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
    </Layout>
  )
}
