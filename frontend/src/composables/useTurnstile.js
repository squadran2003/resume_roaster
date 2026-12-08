import { ref, nextTick, onMounted, onUnmounted } from 'vue'
import { authApi } from '../api/auth'

const SCRIPT_WAIT_MS = 10000

function waitForTurnstile() {
  return new Promise((resolve) => {
    if (window.turnstile) return resolve(true)
    const started = Date.now()
    const interval = setInterval(() => {
      if (window.turnstile || Date.now() - started > SCRIPT_WAIT_MS) {
        clearInterval(interval)
        resolve(!!window.turnstile)
      }
    }, 100)
  })
}

/**
 * Cloudflare Turnstile widget (script is loaded in index.html).
 *
 * `enabled()` decides whether the widget is needed at all. Tokens are
 * single-use: call reset() after every submit.
 */
export function useTurnstile({ enabled = () => true } = {}) {
  const el = ref(null)
  const siteKey = ref('')
  const token = ref('')
  let widgetId = null

  function render() {
    if (widgetId != null || !el.value || !window.turnstile || !siteKey.value) return
    widgetId = window.turnstile.render(el.value, {
      sitekey: siteKey.value,
      theme: 'auto',
      callback: (t) => { token.value = t },
      'expired-callback': () => { token.value = '' },
      'error-callback': () => { token.value = '' },
    })
  }

  function reset() {
    token.value = ''
    if (window.turnstile && widgetId != null) window.turnstile.reset(widgetId)
  }

  onMounted(async () => {
    if (!enabled()) return
    try {
      const { data } = await authApi.getConfig()
      siteKey.value = data.cloudflare_turnstile_site_key || ''
    } catch {
      siteKey.value = ''
    }
    if (!siteKey.value) return
    await nextTick() // the widget's container is usually v-if'd on siteKey
    if (await waitForTurnstile()) render()
  })

  onUnmounted(() => {
    if (window.turnstile && widgetId != null) window.turnstile.remove(widgetId)
    widgetId = null
  })

  return { el, siteKey, token, reset }
}
