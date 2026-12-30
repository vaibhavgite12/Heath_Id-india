/**
 * Browser Notification & Voice Announcement helper for MediVault AI reminders.
 *
 * Note: Notifications and voice alerts only run while the MediVault AI web
 * application is open in the browser. Background delivery when the browser
 * is closed requires a Service Worker + Push server.
 */
import {
  buildReminderSpeechText,
  getVoiceSettings,
  isSpeechSupported,
  speakText,
} from './voiceNotifications.js'

const NOTIFIED_STORAGE_KEY = 'mv_notified_reminders'
const SPOKEN_STORAGE_KEY = 'mv_spoken_reminders'

const CATEGORY_LABELS = {
  medicine: 'Medicine',
  water: 'Drink Water',
  walking: 'Walking',
  running: 'Running',
  exercise: 'Exercise',
  sleep: 'Sleeping',
  appointment: 'Doctor Appointment',
  medical_test: 'Medical Test',
  custom: 'Custom Reminder',
}

export function isNotificationSupported() {
  return typeof window !== 'undefined' && 'Notification' in window
}

export function getNotificationPermission() {
  if (!isNotificationSupported()) return 'unsupported'
  return Notification.permission
}

export async function requestNotificationPermission() {
  if (!isNotificationSupported()) return 'unsupported'
  try {
    return await Notification.requestPermission()
  } catch {
    return Notification.permission || 'denied'
  }
}

function loadKeySet(storageKey) {
  try {
    const raw = sessionStorage.getItem(storageKey)
    const parsed = raw ? JSON.parse(raw) : []
    return new Set(Array.isArray(parsed) ? parsed : [])
  } catch {
    return new Set()
  }
}

function saveKeySet(storageKey, set) {
  try {
    sessionStorage.setItem(storageKey, JSON.stringify([...set]))
  } catch {
    // Ignore storage quota errors
  }
}

function buildOccurrenceKey(reminder, todayStr) {
  const datePart = reminder.repeat_type === 'daily' ? todayStr : reminder.reminder_date || todayStr
  return `${reminder.id}:${datePart}:${reminder.reminder_time || ''}`
}

export function isReminderDueNow(reminder, now = new Date()) {
  if (!reminder || reminder.status !== 'pending') return false
  if (!reminder.reminder_date || !reminder.reminder_time) return false

  const pad = (n) => String(n).padStart(2, '0')
  const todayStr = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
  const timeStr = `${pad(now.getHours())}:${pad(now.getMinutes())}:00`
  const remTime = String(reminder.reminder_time).slice(0, 8)

  if (reminder.repeat_type === 'daily') {
    return reminder.reminder_date <= todayStr && remTime <= timeStr
  }
  if (reminder.repeat_type === 'weekly') {
    const start = new Date(`${reminder.reminder_date}T00:00:00`)
    const today = new Date(`${todayStr}T00:00:00`)
    const diffDays = Math.round((today - start) / (1000 * 60 * 60 * 24))
    return diffDays >= 0 && diffDays % 7 === 0 && remTime <= timeStr
  }

  return (
    reminder.reminder_date < todayStr ||
    (reminder.reminder_date === todayStr && remTime <= timeStr)
  )
}

export function notifyDueReminders(reminders, now = new Date()) {
  const canNotify = isNotificationSupported() && Notification.permission === 'granted'
  const voiceSettings = getVoiceSettings()
  const canSpeak = isSpeechSupported() && voiceSettings.enabled

  if (!canNotify && !canSpeak) {
    return []
  }

  const pad = (n) => String(n).padStart(2, '0')
  const todayStr = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`

  const notified = loadKeySet(NOTIFIED_STORAGE_KEY)
  const spoken = loadKeySet(SPOKEN_STORAGE_KEY)
  const triggered = []

  for (const reminder of reminders) {
    if (!isReminderDueNow(reminder, now)) continue
    const key = buildOccurrenceKey(reminder, todayStr)

    if (canNotify && !notified.has(key)) {
      const catLabel = CATEGORY_LABELS[reminder.category] || 'Health Reminder'
      const bodyParts = [catLabel]
      if (reminder.description) {
        bodyParts.push(reminder.description)
      }
      try {
        new Notification(`MediVault AI: ${reminder.title}`, {
          body: bodyParts.join(' — '),
          tag: key,
        })
        notified.add(key)
        triggered.push(reminder.id)
      } catch {
        // Ignore browser-specific Notification construction errors
      }
    }

    if (canSpeak && !spoken.has(key)) {
      const speechText = buildReminderSpeechText(reminder)
      if (speakText(speechText, voiceSettings, { interrupt: false })) {
        spoken.add(key)
        if (!triggered.includes(reminder.id)) {
          triggered.push(reminder.id)
        }
      }
    }
  }

  if (canNotify) {
    saveKeySet(NOTIFIED_STORAGE_KEY, notified)
  }
  if (canSpeak) {
    saveKeySet(SPOKEN_STORAGE_KEY, spoken)
  }
  return triggered
}
