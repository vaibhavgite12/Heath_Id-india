/**
 * Browser Voice Notification helper using the Web Speech API (window.speechSynthesis).
 *
 * Note: Voice announcements only work while the MediVault AI web application
 * is open in a supported browser. They do not run when the browser is closed.
 */

const VOICE_SETTINGS_KEY = 'mv_voice_settings'

const DEFAULT_VOICE_SETTINGS = {
  enabled: false,
  voiceURI: '',
  rate: 1,
  volume: 1,
}

const SPEECH_MESSAGES = {
  medicine: "It's time to take your medicine.",
  water: 'Please drink a glass of water.',
  walking: "It's time to go for a walk.",
  running: "It's time for your running session.",
  exercise: "It's time to exercise.",
  sleep: "It's time to go to sleep.",
  appointment: 'You have a doctor appointment.',
  medical_test: "It's time for your medical test.",
}

export function isSpeechSupported() {
  return (
    typeof window !== 'undefined' &&
    'speechSynthesis' in window &&
    typeof window.SpeechSynthesisUtterance !== 'undefined'
  )
}

function clamp(value, min, max, fallback) {
  const num = Number(value)
  if (Number.isNaN(num)) return fallback
  return Math.min(max, Math.max(min, num))
}

export function getVoiceSettings() {
  try {
    const raw = localStorage.getItem(VOICE_SETTINGS_KEY)
    if (!raw) return { ...DEFAULT_VOICE_SETTINGS }
    const parsed = JSON.parse(raw)
    return {
      enabled: Boolean(parsed?.enabled),
      voiceURI: typeof parsed?.voiceURI === 'string' ? parsed.voiceURI : '',
      rate: clamp(parsed?.rate, 0.5, 2, 1),
      volume: clamp(parsed?.volume, 0, 1, 1),
    }
  } catch {
    return { ...DEFAULT_VOICE_SETTINGS }
  }
}

export function saveVoiceSettings(settings) {
  const sanitized = {
    enabled: Boolean(settings?.enabled),
    voiceURI: typeof settings?.voiceURI === 'string' ? settings.voiceURI : '',
    rate: clamp(settings?.rate, 0.5, 2, 1),
    volume: clamp(settings?.volume, 0, 1, 1),
  }
  try {
    localStorage.setItem(VOICE_SETTINGS_KEY, JSON.stringify(sanitized))
  } catch {
    // Ignore storage quota errors
  }
  return sanitized
}

export function getAvailableVoices() {
  if (!isSpeechSupported()) return []
  try {
    return window.speechSynthesis.getVoices() || []
  } catch {
    return []
  }
}

export function stopSpeaking() {
  if (!isSpeechSupported()) return
  try {
    window.speechSynthesis.cancel()
  } catch {
    // Ignore speechSynthesis cancel errors
  }
}

export function buildReminderSpeechText(reminder) {
  if (!reminder) return ''
  if (reminder.category === 'custom') {
    return reminder.title ? String(reminder.title).trim() : 'You have a custom reminder.'
  }
  return (
    SPEECH_MESSAGES[reminder.category] ||
    (reminder.title ? String(reminder.title).trim() : 'You have a health reminder.')
  )
}

export function speakText(text, settings = getVoiceSettings(), { interrupt = false } = {}) {
  if (!isSpeechSupported() || !text) return false

  try {
    if (interrupt) {
      window.speechSynthesis.cancel()
    }
    const utterance = new window.SpeechSynthesisUtterance(text)
    utterance.rate = clamp(settings?.rate, 0.5, 2, 1)
    utterance.volume = clamp(settings?.volume, 0, 1, 1)

    if (settings?.voiceURI) {
      const voices = getAvailableVoices()
      const matched = voices.find((v) => v.voiceURI === settings.voiceURI)
      if (matched) {
        utterance.voice = matched
      }
    }

    window.speechSynthesis.speak(utterance)
    return true
  } catch {
    return false
  }
}
