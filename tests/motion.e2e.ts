import { expect, test, type Page } from '@playwright/test'

const ROUTES: Array<[string, string]> = [
  ['/', 'Meridian'],
  ['/models', 'Models'],
  ['/training', 'Training'],
  ['/data', 'Data'],
  ['/agents', 'Agents'],
  ['/governance', 'Governance'],
]

/** Page errors and real console errors, with the environment's font-cert noise removed. */
function watch(page: Page): string[] {
  const errors: string[] = []
  page.on('pageerror', (e) => errors.push(e.message))
  page.on('console', (m) => {
    if (m.type() !== 'error') return
    if (/ERR_CERT|Failed to load resource/.test(m.text())) return
    errors.push(m.text())
  })
  return errors
}

test('every route loads with its title and no page errors', async ({ page }) => {
  const errors = watch(page)
  for (const [path, label] of ROUTES) {
    await page.goto(path, { waitUntil: 'networkidle' })
    await expect(page).toHaveURL(new RegExp(`${path === '/' ? '/$' : path}$`))
    await expect(page.locator('main')).toBeVisible()
    await expect(page.locator('body')).toContainText(label)
    expect(page.url()).toContain(path)
  }
  expect(errors).toEqual([])
})

test('a route change keeps the URL and moves focus to the page title', async ({ page }) => {
  await page.goto('/', { waitUntil: 'networkidle' })
  await page.locator('nav[aria-label="Pages"] a[href="/models"]').click()
  await expect(page).toHaveURL(/\/models$/)
  await expect(page.locator('[data-page-title]')).toBeFocused()
  await expect(page.locator('#model-search')).toBeVisible()
  // The wipe is a fixed paper layer, hidden again once the route has settled.
  await expect(page.locator('div.fixed.bg-paper[aria-hidden="true"]')).toHaveCSS('visibility', 'hidden', { timeout: 4000 })
})

test('the shader canvas renders frames and survives a theme change', async ({ page }) => {
  await page.goto('/', { waitUntil: 'networkidle' })
  const canvas = page.locator('[data-lineage-canvas] canvas[data-ready="true"]')
  await expect(canvas).toBeVisible({ timeout: 15_000 })
  const size = await canvas.evaluate((el) => ({ w: (el as HTMLCanvasElement).width, h: (el as HTMLCanvasElement).height }))
  expect(size.w).toBeGreaterThan(100)
  expect(size.h).toBeGreaterThan(100)
  await page.waitForTimeout(400)
  const frames = await canvas.evaluate((el) => Number((el as HTMLCanvasElement).dataset.frames ?? 0))
  expect(frames).toBeGreaterThan(5)

  await page.getByRole('button', { name: /Switch to dark theme/ }).click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  await expect(canvas).toBeVisible()
  await expect(page.locator('img[src^="/hero/lineage"]')).toHaveCount(0)
})

test.describe('reduced motion', () => {
  test.use({ reducedMotion: 'reduce' })

  test('shows the static hero and every piece of content', async ({ page }) => {
    await page.goto('/', { waitUntil: 'networkidle' })
    await expect(page.locator('[data-lineage-canvas]')).toHaveCount(0)
    await expect(page.locator('img[src="/hero/lineage-light.svg"]')).toBeVisible()
    await expect(page.locator('[aria-label^="Key metrics"]')).toContainText('5,412')
    await expect(page.getByRole('heading', { name: 'Decision ledger' })).toBeVisible()
    await page.locator('footer').scrollIntoViewIfNeeded()
    await expect(page.locator('footer')).toBeVisible()
    await expect(page.locator('[data-page-title]')).toBeAttached()
  })
})

test('registry filtering, sorting and the row drawer still work', async ({ page }) => {
  await page.goto('/models', { waitUntil: 'networkidle' })
  const rows = page.locator('[data-flip-id]')
  await expect(rows).toHaveCount(12)

  await page.getByRole('tab', { name: 'Staging' }).click()
  await expect(rows).toHaveCount(1)

  await page.getByRole('tab', { name: 'All' }).click()
  await expect(rows).toHaveCount(12)
  await page.getByRole('columnheader', { name: /Accuracy/ }).getByRole('button').click()
  await expect(rows.first()).toContainText('Contract reader')

  await rows.first().click()
  await expect(page.getByRole('dialog')).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(page.getByRole('dialog')).toHaveCount(0)
})

test('ledger rows expand their evidence chain and approvals still work', async ({ page }) => {
  await page.goto('/', { waitUntil: 'networkidle' })
  await page.locator('[data-decision] button[aria-controls^="trace-"]').first().click()
  await expect(page.locator('[data-trace]').first()).toContainText('Evidence chain · sample')
  await expect(page.locator('[data-trace]').first()).toContainText('Policy gate')

  await page.getByRole('button', { name: 'Approve all' }).click()
  await expect(page.getByText(/Approved \d+ decisions/)).toBeVisible()
})

test('keyboard: skip link first, then rows open and close with Enter and Escape', async ({ page }) => {
  await page.goto('/models', { waitUntil: 'networkidle' })
  await page.keyboard.press('Tab')
  await expect(page.locator('a[href="#main"]')).toBeFocused()

  const row = page.locator('[data-flip-id]').first()
  await row.focus()
  await page.keyboard.press('Enter')
  await expect(page.getByRole('dialog')).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await expect(row).toBeFocused()
})

test('mobile layout has no horizontal page overflow and shows the lineage', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/data', { waitUntil: 'networkidle' })
  const size = await page.evaluate(() => ({ doc: document.documentElement.scrollWidth, win: window.innerWidth }))
  expect(size.doc).toBe(size.win)
  const lineage = page.locator('section', { has: page.getByRole('heading', { name: 'Lineage' }) })
  await expect(lineage).toContainText('Policy gate')
  await expect(lineage).toContainText('Blocked at policy')
})
