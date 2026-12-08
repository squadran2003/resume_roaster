// Public, indexable routes. Shared by vite-ssg (which pages to prerender) and
// the build-time sitemap generator so the two can never drift apart.
// Plain JS with no import.meta.env: it is also imported by vite.config.js.
//
// `feature` names a FEATURES flag; the route is only prerendered/listed when
// that flag is on (keeps unreleased pages away from Google).

export const PUBLIC_ROUTES = [
  { path: '/', changefreq: 'weekly', priority: '1.0' },
  { path: '/ats-resume-checker', changefreq: 'weekly', priority: '0.9' },
  { path: '/cover-letter-generator', changefreq: 'weekly', priority: '0.9' },
  { path: '/resume-keyword-scanner', changefreq: 'weekly', priority: '0.9' },
  { path: '/ghost-job-checker', changefreq: 'weekly', priority: '0.9', feature: 'ghostJobs' },
  { path: '/login', changefreq: 'monthly', priority: '0.8' },
  { path: '/register', changefreq: 'monthly', priority: '0.8' },
]

export function enabledPublicRoutes(features = {}) {
  return PUBLIC_ROUTES.filter((r) => !r.feature || features[r.feature])
}
