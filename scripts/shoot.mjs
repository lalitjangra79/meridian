// Review screenshots: every route at 1440, 768 and 390 px, light and dark.
// Usage: node scripts/shoot.mjs <baseUrl> <folder> [chromiumPath]
import { chromium } from '@playwright/test'
import { mkdirSync } from 'node:fs'

const [base = 'http://127.0.0.1:5190', folder = 'docs/motion-review/before', executablePath] = process.argv.slice(2)
const routes = ['/', '/models', '/training', '/data', '/agents', '/governance', '/not-a-route']
const widths = [
  { w: 1440, h: 900, name: '1440' },
  { w: 768, h: 1024, name: '768' },
  { w: 390, h: 844, name: '390' },
]
const themes = ['light', 'dark']

mkdirSync(folder, { recursive: true })
const browser = await chromium.launch({ executablePath })
const context = await browser.newContext({ deviceScaleFactor: 1, reducedMotion: 'reduce' })

for (const theme of themes) {
  for (const size of widths) {
    const page = await context.newPage()
    await page.setViewportSize({ width: size.w, height: size.h })
    await page.addInitScript((t) => localStorage.setItem('meridian-theme', t), theme)
    for (const route of routes) {
      await page.goto(`${base}${route}`, { waitUntil: 'networkidle' })
      await page.waitForTimeout(250)
      const name = `${size.name}-${theme}${route === '/' ? '-overview' : route.replace(/\//g, '-')}.png`
      await page.screenshot({ path: `${folder}/${name}`, fullPage: true, animations: 'disabled' })
      console.log(name)
    }
    await page.close()
  }
}

await browser.close()
