// Build-time generation of files that depend on the deploy environment:
//   - sitemap.xml / robots.txt  (domain from VITE_SITE_URL, routes from publicRoutes.js)
//   - serve.json                (SPA rewrites; + X-Robots-Tag noindex when VITE_NOINDEX)
//   - index.html                (%SITE_URL% / %BRAND_*% placeholders, Umami tag, noindex meta)
// Replaces the static copies that used to live in public/.

import { enabledPublicRoutes } from '../src/config/publicRoutes.js'
import { resolveBrand } from '../src/config/brands.js'

// Client-rendered routes `serve` must rewrite to index.html. Prerendered pages
// are real files, which is why `serve` runs WITHOUT -s (see Dockerfile).
const SPA_REWRITES = ['/dashboard', '/upload', '/analysis/**', '/linkedin', '/account', '/share/**']

const ROBOTS_DISALLOW = ['/dashboard', '/upload', '/analysis/', '/linkedin', '/account', '/api/', '/admin/']

const escapeAttr = (s) => String(s).replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;').replace(/>/g, '&gt;')

export function siteFiles(env) {
  const brand = resolveBrand(env.VITE_BRAND)
  const siteUrl = (env.VITE_SITE_URL || brand.defaultSiteUrl).replace(/\/+$/, '')
  const placeholders = {
    '%SITE_URL%': siteUrl,
    '%BRAND_NAME%': escapeAttr(brand.name),
    '%BRAND_HOME_TITLE%': escapeAttr(brand.homeTitle),
    '%BRAND_DESCRIPTION%': escapeAttr(brand.description),
    '%BRAND_FAVICON%': brand.favicon,
    '%BRAND_OG_IMAGE%': brand.ogImage,
  }
  const noindex = env.VITE_NOINDEX === 'true'
  const features = { ghostJobs: env.VITE_FEATURE_GHOST_JOBS === 'true' }
  const umamiUrl = (env.VITE_UMAMI_URL || '').replace(/\/+$/, '')
  const umamiId = env.VITE_UMAMI_WEBSITE_ID || ''
  let isSsrBuild = false

  function sitemapXml() {
    const urls = enabledPublicRoutes(features).map((r) => [
      '  <url>',
      `    <loc>${siteUrl}${r.path}</loc>`,
      `    <changefreq>${r.changefreq}</changefreq>`,
      `    <priority>${r.priority}</priority>`,
      '  </url>',
    ].join('\n'))
    return [
      '<?xml version="1.0" encoding="UTF-8"?>',
      '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
      ...urls,
      '</urlset>',
      '',
    ].join('\n')
  }

  function robotsTxt() {
    if (noindex) return 'User-agent: *\nDisallow: /\n'
    return [
      'User-agent: *',
      'Allow: /',
      '',
      '# Disallow authenticated app routes',
      ...ROBOTS_DISALLOW.map((p) => `Disallow: ${p}`),
      '',
      `Sitemap: ${siteUrl}/sitemap.xml`,
      '',
    ].join('\n')
  }

  function serveJson() {
    const config = {
      rewrites: SPA_REWRITES.map((source) => ({ source, destination: '/index.html' })),
    }
    if (noindex) {
      config.headers = [{
        source: '**',
        headers: [{ key: 'X-Robots-Tag', value: 'noindex, nofollow' }],
      }]
    }
    return `${JSON.stringify(config, null, 2)}\n`
  }

  return {
    name: 'site-files',
    configResolved(config) {
      isSsrBuild = !!config.build.ssr
    },
    // 'pre' so placeholders are replaced before Vite parses hrefs (a raw
    // %SITE_URL% in an href fails Vite's decodeURI).
    transformIndexHtml: {
      order: 'pre',
      handler(html) {
        let out = html
        for (const [key, value] of Object.entries(placeholders)) out = out.replaceAll(key, value)
        const tags = []
        if (noindex) {
          tags.push({ tag: 'meta', attrs: { name: 'robots', content: 'noindex, nofollow' }, injectTo: 'head-prepend' })
        }
        if (umamiUrl && umamiId) {
          // Cookieless, so exempt from Cookiebot's auto-blocking.
          out = out.replace('</head>', `    <script defer src="${escapeAttr(umamiUrl)}/script.js" data-website-id="${escapeAttr(umamiId)}" data-do-not-track="true" data-cookieconsent="ignore"></script>\n  </head>`)
        }
        return { html: out, tags }
      },
    },
    generateBundle() {
      if (isSsrBuild) return
      this.emitFile({ type: 'asset', fileName: 'sitemap.xml', source: sitemapXml() })
      this.emitFile({ type: 'asset', fileName: 'robots.txt', source: robotsTxt() })
      this.emitFile({ type: 'asset', fileName: 'serve.json', source: serveJson() })
    },
  }
}
