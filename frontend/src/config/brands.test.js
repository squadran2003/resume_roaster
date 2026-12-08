import { describe, it, expect } from 'vitest'
import { BRANDS, resolveBrand } from './brands.js'

const REQUIRED = ['key', 'name', 'icon', 'defaultSiteUrl', 'favicon', 'ogImage',
  'homeTitle', 'description', 'authTagline', 'appDescription', 'theme']
const THEME_KEYS = ['primary', 'primary-darken-1', 'secondary', 'accent', 'surface', 'background',
  'error', 'warning', 'success', 'info', 'brand', 'brand-dark', 'hero-1', 'hero-2', 'hero-3']

describe('brands', () => {
  it('defaults to roaster and rejects unknown brands', () => {
    expect(resolveBrand(undefined).key).toBe('roaster')
    expect(resolveBrand('').key).toBe('roaster')
    expect(resolveBrand('callback').name).toBe('Callback HQ')
    expect(() => resolveBrand('nope')).toThrow(/Unknown VITE_BRAND/)
  })

  it.each(Object.keys(BRANDS))('%s defines every field and theme color', (key) => {
    const brand = BRANDS[key]
    for (const field of REQUIRED) expect(brand[field], field).toBeTruthy()
    for (const mode of ['light', 'dark']) {
      for (const color of THEME_KEYS) {
        expect(brand.theme[mode][color], `${mode}.${color}`).toMatch(/^#[0-9a-fA-F]{6}$/)
      }
    }
  })

  it.each(Object.keys(BRANDS))('%s keeps brand tokens identical in light and dark', (key) => {
    const { light, dark } = BRANDS[key].theme
    for (const t of ['brand', 'brand-dark', 'hero-1', 'hero-2', 'hero-3']) expect(dark[t]).toBe(light[t])
  })
})
