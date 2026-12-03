import type { Page } from '@playwright/test'
import { expect, test } from '@playwright/test'
import apiParticulier from '../user/fixtures/apiparticulier.json' with { type: 'json' }
import catalog from '../user/fixtures/catalog.json' with { type: 'json' }
import executeInput from '../user/fixtures/execute-input.json' with { type: 'json' }
import execution from '../user/fixtures/execute.json' with { type: 'json' }
import manifest from '../user/fixtures/manifest.json' with { type: 'json' }
import pivot from '../user/fixtures/pivot.json' with { type: 'json' }
import { findViolations } from './axe.ts'

const DOSSIER_URL = 'https://demarche.example/dossiers/1'

// The pages come from the API; the fixtures answer for its data routes, which need a FranceConnect session.
async function answerDataRoutes(page: Page) {
  await page.route('**/user/pivot', route => route.fulfill({ json: pivot }))
  await page.route('**/user/apiparticulier', route => route.fulfill({ json: apiParticulier }))
  await page.route('**/user/catalog', route => route.fulfill({ json: catalog }))
  await page.route('**/user/catalog/pass_culture', route => route.fulfill({ json: manifest }))
  await page.route('**/user/execute/pass_culture', route => route.request().method() === 'POST'
    ? route.fulfill({ json: execution })
    : route.continue())
  await page.route('**/user/demarche-prefill', route => route.fulfill({
    json: { dossier_url: DOSSIER_URL },
  }))
  await page.context().route('https://demarche.example/**', route => route.fulfill({ contentType: 'text/html', body: '<title>Dossier</title>' }))
}

test('the login page sends the user to FranceConnect', async ({ page }) => {
  await page.goto('/user/login')
  const button = page.getByRole('button', { name: /FranceConnect/ })
  await expect(button).toBeVisible()
  await expect(page.locator('form', { has: button })).toHaveAttribute('action', '/user/auth/fc/login')
  expect(await findViolations(page)).toEqual([])
})

test('a page without session goes to the login page', async ({ page }) => {
  await page.goto('/user/algorithms')
  await expect(page).toHaveURL(/\/user\/login$/)
})

test('the algorithms page shows the data of the user and the algorithms', async ({ page }) => {
  await answerDataRoutes(page)
  await page.goto('/user/algorithms')
  const main = page.getByRole('main')
  await expect(main.getByText('Alice Juliette')).toBeVisible()
  await expect(main.getByText('API Particulier (CNAF)')).toBeVisible()
  await expect(main.getByRole('link', { name: /Pass Culture/ })).toHaveAttribute('href', '/user/execute/pass_culture')
  expect(await findViolations(page)).toEqual([])
})

test('the execution page computes with the recovered data and opens the prefilled demarche', async ({ page }) => {
  await answerDataRoutes(page)
  await page.goto('/user/execute/pass_culture')
  const main = page.getByRole('main')
  await expect(main.getByText('2 mai 2009')).toBeVisible()
  await expect(main.getByLabel(/Date de naissance/)).toHaveCount(0)
  await expect(main.getByLabel(/Date d'évaluation/)).toBeEditable()

  const [request] = await Promise.all([
    page.waitForRequest(candidate => candidate.url().endsWith('/user/execute/pass_culture') && candidate.method() === 'POST'),
    main.getByRole('button', { name: 'Calculer' }).click(),
  ])
  expect(request.postDataJSON()).toEqual({ input: executeInput })
  await expect(main.getByRole('status')).toContainText('free')
  expect(await findViolations(page)).toEqual([])

  const [tab] = await Promise.all([
    page.waitForEvent('popup'),
    main.getByRole('button', { name: 'Démarrer la démarche' }).click(),
  ])
  await expect(tab).toHaveURL(DOSSIER_URL)
})
