// Display helpers for ghost/scam job check results. Wording rule: these are
// risk *signals*, never a verdict that a job or company is fake.

// Mirrors JobDescription.Source on the backend.
export const JOB_SOURCES = [
  { value: 'linkedin', title: 'LinkedIn' },
  { value: 'indeed', title: 'Indeed' },
  { value: 'glassdoor', title: 'Glassdoor' },
  { value: 'company_site', title: 'Company careers site' },
  { value: 'recruiter', title: 'A recruiter contacted me' },
  { value: 'job_board_other', title: 'Another job board' },
  { value: 'other', title: 'Somewhere else' },
]

export const MIN_JD_LENGTH = 100

// Ghost and scam get distinct colors *and* icons/labels — never color alone.
export const VERDICTS = {
  ghost: {
    title: 'Ghost Job Risk',
    icon: 'mdi-ghost-outline',
    explainer: 'Signs the company may not be actively filling this role.',
  },
  scam: {
    title: 'Scam Risk',
    icon: 'mdi-shield-alert-outline',
    explainer: 'Signs commonly associated with job fraud.',
  },
}

const RISK = {
  low: { label: 'Low', icon: 'mdi-check-circle-outline' },
  medium: { label: 'Medium', icon: 'mdi-alert-outline' },
  high: { label: 'High', icon: 'mdi-alert-octagon-outline' },
}

export function riskMeta(kind, level) {
  const meta = RISK[level] || RISK.low
  // Amber for ghost, red for scam; low risk is green for both.
  const color = level === 'low' || !RISK[level] ? 'success' : kind === 'scam' ? 'error' : 'warning'
  return { ...meta, color }
}

export function flagStrength(weight) {
  if (weight >= 30) return 'Strong signal'
  if (weight >= 15) return 'Moderate signal'
  return 'Weak signal'
}

export function riskSummary(flags, kind) {
  const n = flags.filter((f) => f.type === kind).length
  if (!n) return 'No signals found.'
  const what = kind === 'scam' ? 'job scams' : 'ghost jobs'
  return `We found ${n} signal${n === 1 ? '' : 's'} commonly associated with ${what}.`
}

/** Human-friendly error for a failed create/poll request. */
export function jobCheckErrorMessage(error, isAuthenticated) {
  const status = error?.response?.status
  if (status === 429) {
    return isAuthenticated
      ? "You've run a lot of checks recently. Please try again in a little while."
      : "You've used today's free check. Create a free account to check more jobs."
  }
  if (status === 404) return 'Job checks are not available right now.'
  if (status === 503) return "We've hit today's limit for free job checks. Please try again tomorrow."
  const data = error?.response?.data
  if (data?.detail) return data.detail
  if (data && typeof data === 'object') {
    const first = Object.values(data).flat()[0]
    if (typeof first === 'string') return first
  }
  return 'Something went wrong. Please try again.'
}
