import { fileURLToPath } from 'node:url'

export default defineNuxtConfig({
  extends: ['@datagouv/algos-site-gouv-fr'],
  compatibilityDate: '2026-10-01',
  records: { dir: '.records' },
  typescript: {
    // the shared project declares no Nuxt auto-import, so nuxt typecheck rejects a composable of Nuxt or Vue in user/
    sharedTsConfig: {
      include: [
        fileURLToPath(new URL('user/**/*', import.meta.url)),
      ],
    },
  },
  routeRules: {
    // the user pages render in the browser from 200.html, which the API serves for each of them
    '/user/**': { prerender: false },
    // the registry publishes this file: the API does not serve a second copy
    '/registry.json': { prerender: false },
  },
})
