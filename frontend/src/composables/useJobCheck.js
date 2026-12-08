import { ref, onUnmounted } from 'vue'
import { jobCheckApi } from '../api/jobCheck'
import { jobCheckErrorMessage } from '../utils/jobCheck'
import { track } from '../utils/analytics'

const POLL_INTERVAL_MS = 2000
const MAX_POLL_ATTEMPTS = 60

/** Start a ghost/scam job check and poll until it finishes. */
export function useJobCheck({ isAuthenticated = () => false } = {}) {
  const check = ref(null)
  const running = ref(false)
  const error = ref('')
  let timer = null

  function stop() {
    if (timer) clearTimeout(timer)
    timer = null
  }

  function finish(message = '') {
    stop()
    running.value = false
    error.value = message
  }

  async function poll(id, attempt = 1) {
    try {
      const { data } = await jobCheckApi.get(id)
      check.value = data
      if (data.status === 'done') return finish()
      if (data.status === 'failed') return finish(data.error_message || 'The check failed. Please try again.')
      if (attempt >= MAX_POLL_ATTEMPTS) return finish('The check is taking too long. Please try again.')
      timer = setTimeout(() => poll(id, attempt + 1), POLL_INTERVAL_MS)
    } catch (e) {
      finish(jobCheckErrorMessage(e, isAuthenticated()))
    }
  }

  async function start(payload) {
    stop()
    running.value = true
    error.value = ''
    check.value = null
    try {
      const { data } = await jobCheckApi.create(payload)
      track('ghost_check_run', { source: payload.source })
      check.value = data
      if (data.status === 'done') return finish()
      timer = setTimeout(() => poll(data.id), POLL_INTERVAL_MS)
    } catch (e) {
      finish(jobCheckErrorMessage(e, isAuthenticated()))
    }
  }

  /** Show an existing check, polling if it is still running (e.g. after a reload). */
  function resume(existing) {
    stop()
    check.value = existing
    error.value = ''
    if (existing.status === 'pending' || existing.status === 'processing') {
      running.value = true
      poll(existing.id)
    }
  }

  onUnmounted(stop)

  return { check, running, error, start, resume }
}
