import process from 'node:process'
import { defineConfig, devices } from '@playwright/test'

const PORT = 4103

export default defineConfig({
  testDir: 'e2e',
  forbidOnly: Boolean(process.env.CI),
  reporter: process.env.CI
    ? 'github'
    : 'list',
  use: { ...devices['Desktop Chrome'], baseURL: `http://127.0.0.1:${PORT}` },
  // the generated site, as the API serves it
  webServer: {
    command: `uv run --no-sync uvicorn api.server:app --host 127.0.0.1 --port ${PORT}`,
    cwd: '..',
    url: `http://127.0.0.1:${PORT}/user/login`,
  },
})
