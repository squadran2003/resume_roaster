// First-touch signup attribution: UTM tags, referring domain and landing path,
// captured on the visitor's first page load and sent with registration.
// No PII: referrer is reduced to its hostname and the landing path drops its
// query string. Storage failures (private mode, blocked storage) are ignored.

const KEY = 'signup_attribution'
const UTM_KEYS = ['utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content']

function readStored() {
  try {
    const raw = window.localStorage.getItem(KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

function externalReferrerDomain() {
  try {
    if (!document.referrer) return ''
    const host = new URL(document.referrer).hostname
    return host && host !== window.location.hostname ? host : ''
  } catch {
    return ''
  }
}

let memoryCopy = null

/** Call once on app start in the browser. Keeps the first touch only. */
export function captureAttribution() {
  if (typeof window === 'undefined') return
  if (readStored()) return

  const params = new URLSearchParams(window.location.search)
  const data = { landing_path: window.location.pathname, referrer_domain: externalReferrerDomain() }
  for (const key of UTM_KEYS) {
    const value = params.get(key)
    if (value) data[key] = value.slice(0, 100)
  }

  memoryCopy = data
  try {
    window.localStorage.setItem(KEY, JSON.stringify(data))
  } catch {
    // storage unavailable — fall back to the in-memory copy for this visit
  }
}

export function getAttribution() {
  if (typeof window === 'undefined') return {}
  return readStored() || memoryCopy || {}
}
