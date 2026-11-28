import { ViteSSG } from 'vite-ssg'
import { createPinia } from 'pinia'
import { createVuetify } from 'vuetify'
import * as components from 'vuetify/components'
import * as directives from 'vuetify/directives'
import 'vuetify/styles'
import '@mdi/font/css/materialdesignicons.css'

import App from './App.vue'
import { routes, setupRouterGuards } from './router'
import { captureAttribution } from './utils/attribution'
import { brand } from './config/brand'

const vuetify = createVuetify({
  ssr: true,
  components,
  directives,
  icons: { defaultSet: 'mdi' },
  theme: {
    defaultTheme: 'light',
    themes: {
      light: { colors: brand.theme.light },
      dark: { colors: brand.theme.dark },
    },
  },
  defaults: {
    VCard: { rounded: 'xl' },
    VBtn: { rounded: 'lg' },
    VTextField: { variant: 'outlined', density: 'comfortable' },
    VTextarea: { variant: 'outlined', density: 'comfortable' },
    VSelect: { variant: 'outlined', density: 'comfortable' },
    VFileInput: { variant: 'outlined', density: 'comfortable' },
  },
})

// ViteSSG bootstraps the app for both the browser and the static prerender.
// It creates the router (from `routes`) and the unhead instance for us.
export const createApp = ViteSSG(
  App,
  { routes },
  ({ app, router, isClient }) => {
    app.use(createPinia())
    app.use(vuetify)
    setupRouterGuards(router)
    if (isClient) captureAttribution()
  },
)
