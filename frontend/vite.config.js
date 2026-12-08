import { fileURLToPath, URL } from 'node:url'
import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'
import vuetify from 'vite-plugin-vuetify'
import { siteFiles } from './vite/siteFiles.js'
import { enabledPublicRoutes } from './src/config/publicRoutes.js'

export default defineConfig(({ mode }) => {
  // VITE_* from .env files and the process env (Docker build args on Railway).
  const env = loadEnv(mode, process.cwd(), 'VITE_')
  const features = { ghostJobs: env.VITE_FEATURE_GHOST_JOBS === 'true' }

  return {
    resolve: {
      alias: {
        '@': fileURLToPath(new URL('./src', import.meta.url)),
      },
    },
    plugins: [
      vue(),
      vuetify({ autoImport: true }),
      siteFiles(env),
    ],
    server: {
      proxy: {
        '/api': {
          target: 'http://localhost:8000',
          changeOrigin: true,
        },
      },
    },
    // Bundle Vuetify into the SSR/prerender output so Vite transforms its per-component
    // CSS imports; otherwise Node's ESM loader chokes on `.css` during prerender.
    ssr: {
      noExternal: ['vuetify'],
    },
    // Static prerender (vite-ssg): only the public marketing/auth pages get baked
    // to real HTML. Authenticated + dynamic (:id/:token) routes stay client-rendered.
    ssgOptions: {
      script: 'async',
      formatting: 'minify',
      includedRoutes() {
        return enabledPublicRoutes(features).map((r) => r.path)
      },
    },
  }
})
