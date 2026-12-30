import { useCallback, useEffect, useState } from 'react'
import apiClient, { extractErrorMessage } from '../api/client'
import Layout from '../components/Layout'
import {
  getNotificationPermission,
  notifyDueReminders,
  requestNotificationPermission,
} from '../utils/reminderNotifications'
import {
  getAvailableVoices,
  getVoiceSettings,
  isSpeechSupported,
  saveVoiceSettings,
  speakText,
  stopSpeaking,
} from '../utils/voiceNotifications'

const REMINDER_CATEGORIES = [
  { value: 'medicine', label: 'Medicine' },
  { value: 'water', label: 'Drink Water' },
  { value: 'walking', label: 'Walking' },
  { value: 'running', label: 'Running' },
  { value: 'exercise', label: 'Exercise' },
  { value: 'sleep', label: 'Sleeping' },
  { value: 'appointment', label: 'Doctor Appointment' },
  { value: 'medical_test', label: 'Medical Test' },
  { value: 'custom', label: 'Custom Reminder' },
]

const REPEAT_OPTIONS = [
  { value: 'none', label: 'None (One-time)' },
  { value: 'daily', label: 'Daily' },
  { value: 'weekly', label: 'Weekly' },
]

function todayDateString() {
  const now = new Date()
  const pad = (n) => String(n).padStart(2, '0')
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
}

function getEmptyForm() {
  return {
    title: '',
    description: '',
    category: 'medicine',
    reminder_date: todayDateString(),
    reminder_time: '08:00',
    repeat_type: 'none',
  }
}

function categoryLabel(value) {
  return REMINDER_CATEGORIES.find((c) => c.value === value)?.label || value
}

function repeatLabel(value) {
  return REPEAT_OPTIONS.find((r) => r.value === value)?.label || value
}

function formatTime(value) {
  if (!value) return '—'
  return String(value).slice(0, 5)
}

function validateReminderForm(form) {
  const title = form.title.trim()
  if (title.length < 2 || title.length > 200) {
    return 'Title must be between 2 and 200 characters.'
  }
  if (!form.reminder_date) {
    return 'Reminder date is required.'
  }
  if (!form.reminder_time) {
    return 'Reminder time is required.'
  }
  if (form.description.trim().length > 1000) {
    return 'Description must be 1000 characters or fewer.'
  }
  return ''
}

export default function RemindersPage() {
  const [reminders, setReminders] = useState([])
  const [categoryFilter, setCategoryFilter] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const [showForm, setShowForm] = useState(false)
  const [editingId, setEditingId] = useState(null)
  const [form, setForm] = useState(getEmptyForm)
  const [saving, setSaving] = useState(false)

  const [completingId, setCompletingId] = useState(null)
  const [confirmDeleteId, setConfirmDeleteId] = useState(null)
  const [deletingId, setDeletingId] = useState(null)

  const [notifPermission, setNotifPermission] = useState(getNotificationPermission)
  const [voiceSettings, setVoiceSettings] = useState(getVoiceSettings)
  const [voices, setVoices] = useState(getAvailableVoices)
  const speechSupported = isSpeechSupported()

  const loadReminders = useCallback(async (selectedCategory = categoryFilter) => {
    setLoading(true)
    setError('')
    try {
      const params = selectedCategory ? { category: selectedCategory } : undefined
      const response = await apiClient.get('/api/v1/patients/me/reminders', { params })
      const rows = Array.isArray(response.data) ? response.data : []
      setReminders(rows)
      notifyDueReminders(rows)
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to load reminders.'))
    } finally {
      setLoading(false)
    }
  }, [categoryFilter])

  useEffect(() => {
    let active = true
    async function init() {
      try {
        const params = categoryFilter ? { category: categoryFilter } : undefined
        const response = await apiClient.get('/api/v1/patients/me/reminders', { params })
        if (!active) return
        const rows = Array.isArray(response.data) ? response.data : []
        setReminders(rows)
        notifyDueReminders(rows)
      } catch (err) {
        if (active) {
          setError(extractErrorMessage(err, 'Unable to load reminders.'))
        }
      } finally {
        if (active) setLoading(false)
      }
    }
    init()
    return () => {
      active = false
    }
  }, [categoryFilter])

  useEffect(() => {
    if (!speechSupported) return undefined
    const handleVoicesChanged = () => {
      setVoices(getAvailableVoices())
    }
    window.speechSynthesis.addEventListener?.('voiceschanged', handleVoicesChanged)
    return () => {
      window.speechSynthesis.removeEventListener?.('voiceschanged', handleVoicesChanged)
    }
  }, [speechSupported])

  useEffect(() => {
    if (notifPermission !== 'granted' && !voiceSettings.enabled) return undefined
    const timer = window.setInterval(() => {
      notifyDueReminders(reminders)
    }, 30000)
    return () => window.clearInterval(timer)
  }, [notifPermission, voiceSettings.enabled, reminders])

  function updateVoiceSetting(patch) {
    const next = saveVoiceSettings({ ...voiceSettings, ...patch })
    setVoiceSettings(next)
    return next
  }

  function handleToggleVoice() {
    const nextEnabled = !voiceSettings.enabled
    updateVoiceSetting({ enabled: nextEnabled })
    if (!nextEnabled) {
      stopSpeaking()
    } else {
      notifyDueReminders(reminders)
    }
  }

  function handleTestVoice() {
    speakText("It's time to take your medicine. MediVault AI voice reminders are ready.", voiceSettings, {
      interrupt: true,
    })
  }

  async function handleEnableNotifications() {
    const result = await requestNotificationPermission()
    setNotifPermission(result)
    if (result === 'granted') {
      notifyDueReminders(reminders)
    }
  }

  function openAddForm() {
    setError('')
    setSuccess('')
    setEditingId(null)
    setForm(getEmptyForm())
    setShowForm(true)
  }

  function openEditForm(reminder) {
    setError('')
    setSuccess('')
    setEditingId(reminder.id)
    setForm({
      title: reminder.title,
      description: reminder.description || '',
      category: reminder.category,
      reminder_date: reminder.reminder_date || todayDateString(),
      reminder_time: formatTime(reminder.reminder_time),
      repeat_type: reminder.repeat_type || 'none',
    })
    setShowForm(true)
  }

  function handleCancelForm() {
    setShowForm(false)
    setEditingId(null)
    setForm(getEmptyForm())
  }

  function handleChange(event) {
    const { name, value } = event.target
    setForm((prev) => ({ ...prev, [name]: value }))
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setSuccess('')

    const validationError = validateReminderForm(form)
    if (validationError) {
      setError(validationError)
      return
    }

    const timeWithSeconds =
      form.reminder_time.length === 5 ? `${form.reminder_time}:00` : form.reminder_time

    const payload = {
      title: form.title.trim(),
      description: form.description.trim() || null,
      category: form.category,
      reminder_date: form.reminder_date,
      reminder_time: timeWithSeconds,
      repeat_type: form.repeat_type,
      timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC',
    }

    setSaving(true)
    try {
      if (editingId) {
        const res = await apiClient.put(`/api/v1/patients/me/reminders/${editingId}`, payload)
        setReminders((prev) => prev.map((r) => (r.id === editingId ? res.data : r)))
        setSuccess('Reminder updated successfully.')
      } else {
        const res = await apiClient.post('/api/v1/patients/me/reminders', payload)
        setReminders((prev) => [res.data, ...prev])
        notifyDueReminders([res.data])
        setSuccess('Reminder created successfully.')
      }
      handleCancelForm()
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to save reminder.'))
    } finally {
      setSaving(false)
    }
  }

  async function handleComplete(reminderId) {
    setError('')
    setSuccess('')
    setCompletingId(reminderId)
    try {
      const res = await apiClient.put(`/api/v1/patients/me/reminders/${reminderId}/complete`)
      setReminders((prev) => prev.map((r) => (r.id === reminderId ? res.data : r)))
      setSuccess('Reminder marked as completed.')
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to complete reminder.'))
    } finally {
      setCompletingId(null)
    }
  }

  async function handleDelete(reminderId) {
    setError('')
    setSuccess('')
    setDeletingId(reminderId)
    try {
      await apiClient.delete(`/api/v1/patients/me/reminders/${reminderId}`)
      setReminders((prev) => prev.filter((r) => r.id !== reminderId))
      setConfirmDeleteId(null)
      setSuccess('Reminder deleted.')
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to delete reminder.'))
    } finally {
      setDeletingId(null)
    }
  }

  const upcomingReminders = reminders.filter((r) => r.status === 'pending')
  const completedReminders = reminders.filter((r) => r.status === 'completed')

  return (
    <Layout title="Reminders">
      <div className="page-actions-bar">
        <div>
          <h2 className="section-title">Health &amp; Medicine Reminders</h2>
          <p className="muted-text">
            Schedule medicine, water, exercise, appointment, and custom health reminders.
          </p>
        </div>
        <div className="button-row">
          <button
            type="button"
            className="btn-secondary-inline"
            onClick={() => loadReminders(categoryFilter)}
          >
            Refresh
          </button>
          {!showForm && (
            <button type="button" className="btn-primary-inline" onClick={openAddForm}>
              + Add Reminder
            </button>
          )}
        </div>
      </div>

      <section className="card notification-banner">
        <div>
          <strong>Browser Notifications:</strong>{' '}
          {notifPermission === 'granted' ? (
            <span className="notif-status-ok">
              Enabled (active while MediVault AI is open in your browser).
            </span>
          ) : notifPermission === 'denied' ? (
            <span className="notif-status-muted">
              Blocked in browser settings. Reminders remain manageable here, or you can allow
              notifications in your browser site settings.
            </span>
          ) : notifPermission === 'unsupported' ? (
            <span className="notif-status-muted">
              Not supported by this browser. Reminders remain manageable here.
            </span>
          ) : (
            <span className="notif-status-muted">
              Enable alerts to receive due medicine and water reminders while this tab is open.
            </span>
          )}
        </div>
        {notifPermission === 'default' && (
          <button
            type="button"
            className="btn-secondary-inline"
            onClick={handleEnableNotifications}
          >
            Enable Browser Notifications
          </button>
        )}
      </section>

      <section className="card voice-settings-card">
        <div className="card-header">
          <div>
            <h3>Voice Reminder Settings</h3>
            <p className="muted-text">
              Spoken alerts via Web Speech API while MediVault AI is open in your browser.
            </p>
          </div>
          {speechSupported && (
            <div className="button-row">
              <button
                type="button"
                className={voiceSettings.enabled ? 'btn-secondary-inline' : 'btn-primary-inline'}
                onClick={handleToggleVoice}
              >
                {voiceSettings.enabled ? 'Disable Voice Reminders' : 'Enable Voice Reminders'}
              </button>
              <button
                type="button"
                className="btn-secondary-inline"
                onClick={handleTestVoice}
              >
                Test Voice
              </button>
            </div>
          )}
        </div>

        {!speechSupported ? (
          <div className="empty-state">
            Voice reminders are not supported in this browser. Visual reminders still work normally.
          </div>
        ) : (
          <div className="voice-controls-grid">
            <div className="form-group">
              <label htmlFor="voice_select">System Voice</label>
              <select
                id="voice_select"
                value={voiceSettings.voiceURI}
                onChange={(e) => updateVoiceSetting({ voiceURI: e.target.value })}
              >
                <option value="">System Default</option>
                {voices.map((v) => (
                  <option key={v.voiceURI} value={v.voiceURI}>
                    {v.name} ({v.lang})
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label htmlFor="voice_rate">
                Speech Speed: <strong>{voiceSettings.rate.toFixed(1)}x</strong>
              </label>
              <input
                id="voice_rate"
                type="range"
                min="0.5"
                max="2"
                step="0.1"
                value={voiceSettings.rate}
                onChange={(e) => updateVoiceSetting({ rate: parseFloat(e.target.value) })}
                className="range-input"
              />
            </div>

            <div className="form-group">
              <label htmlFor="voice_volume">
                Speech Volume: <strong>{Math.round(voiceSettings.volume * 100)}%</strong>
              </label>
              <input
                id="voice_volume"
                type="range"
                min="0"
                max="1"
                step="0.1"
                value={voiceSettings.volume}
                onChange={(e) => updateVoiceSetting({ volume: parseFloat(e.target.value) })}
                className="range-input"
              />
            </div>
          </div>
        )}
      </section>

      {error && (
        <div className="alert-error alert-with-action" role="alert">
          <span>{error}</span>
          <button
            type="button"
            className="btn-inline"
            onClick={() => loadReminders(categoryFilter)}
          >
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
            <h3>{editingId ? 'Edit Reminder' : 'Add New Reminder'}</h3>
          </div>
          <form onSubmit={handleSubmit} className="auth-form" noValidate>
            <div className="form-row">
              <div className="form-group">
                <label htmlFor="rem_title">Title</label>
                <input
                  id="rem_title"
                  name="title"
                  type="text"
                  placeholder="e.g., Take Morning Medicine"
                  value={form.title}
                  onChange={handleChange}
                  disabled={saving}
                  required
                />
              </div>

              <div className="form-group">
                <label htmlFor="rem_category">Category</label>
                <select
                  id="rem_category"
                  name="category"
                  value={form.category}
                  onChange={handleChange}
                  disabled={saving}
                >
                  {REMINDER_CATEGORIES.map((cat) => (
                    <option key={cat.value} value={cat.value}>
                      {cat.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="form-row-3">
              <div className="form-group">
                <label htmlFor="rem_date">Reminder Date</label>
                <input
                  id="rem_date"
                  name="reminder_date"
                  type="date"
                  value={form.reminder_date}
                  onChange={handleChange}
                  disabled={saving}
                  required
                />
              </div>

              <div className="form-group">
                <label htmlFor="rem_time">Reminder Time</label>
                <input
                  id="rem_time"
                  name="reminder_time"
                  type="time"
                  value={form.reminder_time}
                  onChange={handleChange}
                  disabled={saving}
                  required
                />
              </div>

              <div className="form-group">
                <label htmlFor="rem_repeat">Repeat</label>
                <select
                  id="rem_repeat"
                  name="repeat_type"
                  value={form.repeat_type}
                  onChange={handleChange}
                  disabled={saving}
                >
                  {REPEAT_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="form-group">
              <label htmlFor="rem_description">Description (optional)</label>
              <textarea
                id="rem_description"
                name="description"
                rows={2}
                placeholder="Optional dosage, instructions, or notes..."
                value={form.description}
                onChange={handleChange}
                disabled={saving}
              />
            </div>

            <div className="button-row">
              <button type="submit" className="btn-primary-inline" disabled={saving}>
                {saving ? 'Saving...' : editingId ? 'Save Changes' : 'Create Reminder'}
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
        <div className="card-header">
          <h3>Upcoming Reminders ({upcomingReminders.length})</h3>
          <div className="filter-group">
            <label htmlFor="category_filter" className="filter-label">
              Category:
            </label>
            <select
              id="category_filter"
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="filter-select"
            >
              <option value="">All Categories</option>
              {REMINDER_CATEGORIES.map((cat) => (
                <option key={cat.value} value={cat.value}>
                  {cat.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        {loading ? (
          <div>Loading reminders...</div>
        ) : upcomingReminders.length === 0 ? (
          <div className="empty-state">
            No upcoming reminders found for the selected filter.
          </div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Title</th>
                  <th>Category</th>
                  <th>Date &amp; Time</th>
                  <th>Repeat</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {upcomingReminders.map((rem) => (
                  <tr key={rem.id}>
                    <td>
                      <div className="cell-strong">{rem.title}</div>
                      {rem.description && <div className="cell-muted">{rem.description}</div>}
                    </td>
                    <td>
                      <span className="badge">{categoryLabel(rem.category)}</span>
                    </td>
                    <td>
                      {rem.reminder_date || '—'} &bull; {formatTime(rem.reminder_time)}
                    </td>
                    <td>{repeatLabel(rem.repeat_type)}</td>
                    <td>
                      <span className="badge badge-warning">Pending</span>
                    </td>
                    <td>
                      {confirmDeleteId === rem.id ? (
                        <div className="table-actions">
                          <button
                            type="button"
                            className="btn-danger-sm"
                            disabled={deletingId === rem.id}
                            onClick={() => handleDelete(rem.id)}
                          >
                            {deletingId === rem.id ? 'Deleting...' : 'Confirm'}
                          </button>
                          <button
                            type="button"
                            className="btn-secondary-sm"
                            disabled={deletingId === rem.id}
                            onClick={() => setConfirmDeleteId(null)}
                          >
                            Cancel
                          </button>
                        </div>
                      ) : (
                        <div className="table-actions">
                          <button
                            type="button"
                            className="btn-success-sm"
                            disabled={completingId === rem.id}
                            onClick={() => handleComplete(rem.id)}
                          >
                            {completingId === rem.id ? 'Completing...' : 'Complete'}
                          </button>
                          <button
                            type="button"
                            className="btn-secondary-sm"
                            onClick={() => openEditForm(rem)}
                          >
                            Edit
                          </button>
                          <button
                            type="button"
                            className="btn-danger-sm"
                            onClick={() => setConfirmDeleteId(rem.id)}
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

      <section className="card">
        <div className="card-header">
          <h3>Completed Reminders ({completedReminders.length})</h3>
        </div>
        {loading ? (
          <div>Loading completed reminders...</div>
        ) : completedReminders.length === 0 ? (
          <div className="empty-state">No completed reminders yet.</div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Title</th>
                  <th>Category</th>
                  <th>Scheduled</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {completedReminders.map((rem) => (
                  <tr key={rem.id}>
                    <td>
                      <div className="cell-strong">{rem.title}</div>
                      {rem.description && <div className="cell-muted">{rem.description}</div>}
                    </td>
                    <td>
                      <span className="badge">{categoryLabel(rem.category)}</span>
                    </td>
                    <td>
                      {rem.reminder_date || '—'} &bull; {formatTime(rem.reminder_time)}
                    </td>
                    <td>
                      <span className="badge badge-success">Completed</span>
                    </td>
                    <td>
                      {confirmDeleteId === rem.id ? (
                        <div className="table-actions">
                          <button
                            type="button"
                            className="btn-danger-sm"
                            disabled={deletingId === rem.id}
                            onClick={() => handleDelete(rem.id)}
                          >
                            {deletingId === rem.id ? 'Deleting...' : 'Confirm'}
                          </button>
                          <button
                            type="button"
                            className="btn-secondary-sm"
                            disabled={deletingId === rem.id}
                            onClick={() => setConfirmDeleteId(null)}
                          >
                            Cancel
                          </button>
                        </div>
                      ) : (
                        <button
                          type="button"
                          className="btn-danger-sm"
                          onClick={() => setConfirmDeleteId(rem.id)}
                        >
                          Delete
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
    </Layout>
  )
}
