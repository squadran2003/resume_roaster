import { describe, it, expect } from 'vitest'
import { siteFiles } from './siteFiles.js'
import { enabledPublicRoutes, PUBLIC_ROUTES } from '../src/config/publicRoutes.js'

function build(env) {
  const plugin = siteFiles(env)
  plugin.configResolved({ build: { ssr: false } })
  const files = {}
  plugin.generateBundle.call({ emitFile: ({ fileName, source }) => { files[fileName] = source } })
  const html = plugin.transformIndexHtml.handler(
    '<html><head><title>%BRAND_HOME_TITLE%</title><meta property="og:site_name" content="%BRAND_NAME%"><link rel="icon" href="%BRAND_FAVICON%"><link rel="canonical" href="%SITE_URL%/"></head></html>',
  )
  return { files, html }
}

describe('siteFiles plugin', () => {
  it('defaults to the production domain and indexable output', () => {
    const { files, html } = build({})
    expect(files['robots.txt']).toContain('Sitemap: https://resume-roaster.com/sitemap.xml')
    expect(files['robots.txt']).not.toContain('Disallow: /\n')
    expect(files['sitemap.xml']).toContain('<loc>https://resume-roaster.com/</loc>')
    expect(JSON.parse(files['serve.json']).headers).toBeUndefined()
    expect(html.html).toContain('href="https://resume-roaster.com/"')
    expect(html.tags).toEqual([])
    expect(html.html).not.toContain('umami')
  })

  it('uses VITE_SITE_URL and strips trailing slashes', () => {
    const { files, html } = build({ VITE_SITE_URL: 'https://callbackhq.com/' })
    expect(files['sitemap.xml']).toContain('<loc>https://callbackhq.com/login</loc>')
    expect(files['sitemap.xml']).not.toContain('resume-roaster.com')
    expect(html.html).toContain('href="https://callbackhq.com/"')
  })

  it('blocks indexing everywhere when VITE_NOINDEX=true', () => {
    const { files, html } = build({ VITE_NOINDEX: 'true' })
    expect(files['robots.txt']).toBe('User-agent: *\nDisallow: /\n')
    expect(JSON.parse(files['serve.json']).headers[0].headers[0]).toEqual({
      key: 'X-Robots-Tag', value: 'noindex, nofollow',
    })
    expect(html.tags[0].attrs).toEqual({ name: 'robots', content: 'noindex, nofollow' })
  })

  it('injects a Cookiebot-exempt Umami tag only when fully configured', () => {
    expect(build({ VITE_UMAMI_URL: 'https://u.example.com' }).html.html).not.toContain('script.js')
    const { html } = build({ VITE_UMAMI_URL: 'https://u.example.com/', VITE_UMAMI_WEBSITE_ID: 'id"x' })
    expect(html.html).toContain('src="https://u.example.com/script.js"')
    expect(html.html).toContain('data-website-id="id&quot;x"')
    expect(html.html).toContain('data-cookieconsent="ignore"')
  })

  it('keeps the SPA rewrites serve needs', () => {
    const { rewrites } = JSON.parse(build({}).files['serve.json'])
    expect(rewrites.map((r) => r.source)).toEqual(
      ['/dashboard', '/upload', '/analysis/**', '/linkedin', '/account', '/share/**'],
    )
  })

  it('fills brand placeholders (roaster by default, escaped)', () => {
    const { html } = build({})
    expect(html.html).toContain('<title>Resume Roaster - AI Resume Analyzer &amp; ATS Checker</title>')
    expect(html.html).toContain('content="Resume Roaster"')
    expect(html.html).not.toContain('%BRAND_')
  })

  it('switches brand and default domain with VITE_BRAND', () => {
    const { files, html } = build({ VITE_BRAND: 'callback' })
    expect(html.html).toContain('content="Callback HQ"')
    expect(html.html).toContain('href="https://callbackhq.com/"')
    expect(files['sitemap.xml']).toContain('<loc>https://callbackhq.com/</loc>')
  })

  it('fails the build on an unknown brand', () => {
    expect(() => siteFiles({ VITE_BRAND: 'typo' })).toThrow(/Unknown VITE_BRAND/)
  })

  it('emits nothing during the SSR build', () => {
    const plugin = siteFiles({})
    plugin.configResolved({ build: { ssr: true } })
    let emitted = 0
    plugin.generateBundle.call({ emitFile: () => { emitted++ } })
    expect(emitted).toBe(0)
  })
})

describe('enabledPublicRoutes', () => {
  it('hides feature-flagged routes until the flag is on', () => {
    const flagged = { path: '/ghost-job-checker', feature: 'ghostJobs' }
    PUBLIC_ROUTES.push(flagged)
    try {
      expect(enabledPublicRoutes({}).map((r) => r.path)).not.toContain('/ghost-job-checker')
      expect(enabledPublicRoutes({ ghostJobs: true }).map((r) => r.path)).toContain('/ghost-job-checker')
    } finally {
      PUBLIC_ROUTES.pop()
    }
  })
})
