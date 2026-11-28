// Brand profiles, selected at build time with VITE_BRAND (see brand.js).
// Plain data with no import.meta.env so vite.config.js can import it too.
//
// The brand is a build-time switch, not a runtime toggle: public pages are
// prerendered, so the brand ends up in the HTML Google indexes. Only one brand
// is ever live at a time. "Resume Roast" is the name of the resume-analysis
// feature in every brand, so "Roast" wording in views is intentional.

// Custom Vuetify colors, exposed as --v-theme-<name> RGB triplets (use as
// rgb(var(--v-theme-brand)) / rgba(var(--v-theme-brand), 0.12)). They are
// identical in light and dark themes: they replace hex values that were
// hardcoded regardless of theme.
//   brand / brand-dark   accent glows, CTA gradients, highlighted text
//   hero-1/2/3           dark hero/auth panel gradient stops
function brandTokens({ brand, brandDark, hero }) {
  return {
    brand,
    'brand-dark': brandDark,
    'hero-1': hero[0],
    'hero-2': hero[1],
    'hero-3': hero[2],
  }
}

const roasterTokens = brandTokens({
  brand: '#E64A19',
  brandDark: '#BF360C',
  hero: ['#0d0d1a', '#1a1a2e', '#0f3460'],
})

// Proposed Callback HQ palette (Phase B: confirm once rendered).
const callbackTokens = brandTokens({
  brand: '#0F766E',
  brandDark: '#115E59',
  hero: ['#07131F', '#0B1F33', '#0F3B4A'],
})

export const BRANDS = {
  roaster: {
    key: 'roaster',
    name: 'Resume Roaster',
    icon: 'mdi-fire',
    defaultSiteUrl: 'https://resume-roaster.com',
    favicon: '/resume-roaster.png',
    ogImage: '/resume-roaster.png',
    homeTitle: 'Resume Roaster - AI Resume Analyzer & ATS Checker',
    description: 'Upload your resume and job description. Get an AI-powered match score, ATS keyword analysis, bullet rewrites, cover letter, and full resume rewrite in seconds.',
    authTagline: 'AI-powered match scoring, keyword analysis, bullet rewrites, and cover letters — in seconds.',
    appDescription: 'AI-powered resume analyzer that scores job match, rewrites bullets, checks ATS compatibility, generates cover letters, and rewrites entire resumes.',
    theme: {
      light: {
        primary: '#E64A19',
        'primary-darken-1': '#BF360C',
        secondary: '#1A1A2E',
        accent: '#FF7043',
        surface: '#FFFFFF',
        background: '#F5F5F7',
        error: '#D32F2F',
        warning: '#F57C00',
        success: '#2E7D32',
        info: '#0288D1',
        ...roasterTokens,
      },
      dark: {
        primary: '#FF7043',
        'primary-darken-1': '#E64A19',
        secondary: '#16213E',
        accent: '#FFAB91',
        surface: '#1E1E2E',
        background: '#12121F',
        error: '#EF9A9A',
        warning: '#FFCC02',
        success: '#A5D6A7',
        info: '#4FC3F7',
        ...roasterTokens,
      },
    },
  },

  // Copy below is a first pass (brand name swapped in); Phase B rewrites it
  // and adds real logo / favicon / OG image assets.
  callback: {
    key: 'callback',
    name: 'Callback HQ',
    icon: 'mdi-phone-in-talk',
    defaultSiteUrl: 'https://callbackhq.com',
    favicon: '/resume-roaster.png', // TODO(Phase B): /brand/callback/favicon.png
    ogImage: '/resume-roaster.png', // TODO(Phase B): /brand/callback/og.png
    homeTitle: 'Callback HQ - AI Resume Analyzer & ATS Checker',
    description: 'Upload your resume and job description. Get an AI-powered match score, ATS keyword analysis, bullet rewrites, cover letter, and full resume rewrite in seconds.',
    authTagline: 'Apply to real jobs. Get the callback. AI match scoring, keyword analysis, rewrites, and cover letters — in seconds.',
    appDescription: 'AI-powered job search companion: resume match scoring, bullet rewrites, ATS checks, cover letters, and full resume rewrites.',
    theme: {
      light: {
        primary: '#0F766E',
        'primary-darken-1': '#115E59',
        secondary: '#0B1F33',
        accent: '#F97362', // fills/badges only — fails contrast as text on white
        surface: '#FFFFFF',
        background: '#F6F8F7',
        error: '#B91C1C',
        warning: '#B45309',
        success: '#15803D',
        info: '#0369A1',
        ...callbackTokens,
      },
      dark: {
        primary: '#2DD4BF',
        'primary-darken-1': '#14B8A6',
        // App bar uses `secondary` with white text, so it must stay dark here.
        secondary: '#0E2236',
        accent: '#FB8A7B',
        surface: '#111A2B',
        background: '#0B1220',
        error: '#F87171',
        warning: '#FBBF24',
        success: '#4ADE80',
        info: '#38BDF8',
        ...callbackTokens,
      },
    },
  },
}

/** Resolve a VITE_BRAND value. Unset → roaster; unknown → error (fail the build). */
export function resolveBrand(key) {
  if (!key) return BRANDS.roaster
  const brand = BRANDS[key]
  if (!brand) {
    throw new Error(`Unknown VITE_BRAND "${key}". Expected one of: ${Object.keys(BRANDS).join(', ')}`)
  }
  return brand
}
