import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'

function stubBrowser({ url, referrer = '', storage = new Map(), storageThrows = false }) {
  const u = new URL(url)
  const localStorage = {
    getItem: (k) => { if (storageThrows) throw new Error('blocked'); return storage.has(k) ? storage.get(k) : null },
    setItem: (k, v) => { if (storageThrows) throw new Error('blocked'); storage.set(k, v) },
  }
  vi.stubGlobal('window', { location: { search: u.search, pathname: u.pathname, hostname: u.hostname }, localStorage })
  vi.stubGlobal('document', { referrer })
  return storage
}

describe('attribution', () => {
  beforeEach(() => vi.resetModules())
  afterEach(() => vi.unstubAllGlobals())

  it('captures UTMs, external referrer domain and landing path without query', async () => {
    stubBrowser({
      url: 'https://resume-roaster.com/ats-resume-checker?utm_source=reddit&utm_campaign=launch&email=x@y.com',
      referrer: 'https://www.reddit.com/r/jobs/comments/123?user=bob',
    })
    const { captureAttribution, getAttribution } = await import('./attribution.js')
    captureAttribution()
    expect(getAttribution()).toEqual({
      landing_path: '/ats-resume-checker',
      referrer_domain: 'www.reddit.com',
      utm_source: 'reddit',
      utm_campaign: 'launch',
    })
  })

  it('ignores same-site referrers', async () => {
    stubBrowser({ url: 'https://resume-roaster.com/login', referrer: 'https://resume-roaster.com/' })
    const { captureAttribution, getAttribution } = await import('./attribution.js')
    captureAttribution()
    expect(getAttribution().referrer_domain).toBe('')
  })

  it('keeps the first touch only', async () => {
    const storage = stubBrowser({ url: 'https://resume-roaster.com/?utm_source=first' })
    let mod = await import('./attribution.js')
    mod.captureAttribution()
    vi.resetModules()
    stubBrowser({ url: 'https://resume-roaster.com/?utm_source=second', storage })
    mod = await import('./attribution.js')
    mod.captureAttribution()
    expect(mod.getAttribution().utm_source).toBe('first')
  })

  it('falls back to memory when storage is blocked', async () => {
    stubBrowser({ url: 'https://resume-roaster.com/?utm_source=private', storageThrows: true })
    const { captureAttribution, getAttribution } = await import('./attribution.js')
    expect(() => captureAttribution()).not.toThrow()
    expect(getAttribution().utm_source).toBe('private')
  })
})
