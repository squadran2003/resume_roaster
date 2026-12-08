// Single source of truth for the public site URL and build-time feature flags.
// Values are baked in at build time (prerendered HTML depends on them), so they
// come from VITE_* env vars — never hardcode the domain anywhere else.

import { brand } from './brand.js'

// Falls back to the active brand's domain.
export const SITE_URL = (import.meta.env.VITE_SITE_URL || brand.defaultSiteUrl).replace(/\/+$/, '')

/** Absolute URL for a site path, e.g. siteUrl('/login'). */
export function siteUrl(path = '/') {
  return `${SITE_URL}${path.startsWith('/') ? path : `/${path}`}`
}

export const FEATURES = {
  // Ghost/scam job check. Build flag controls routes/prerender/sitemap; the
  // backend GHOST_JOBS_ENABLED flag (+ staff override) controls the API.
  ghostJobs: import.meta.env.VITE_FEATURE_GHOST_JOBS === 'true',
}
