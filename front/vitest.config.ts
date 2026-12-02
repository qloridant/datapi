import { defineConfig } from 'vitest/config'

export default defineConfig({
  test: {
    include: ['user/**/*.test.ts'],
  },
})
