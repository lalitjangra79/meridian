// Measured motion/performance numbers on a 4x CPU throttle, mobile viewport.
// Usage: node scripts/motion-metrics.mjs [baseUrl]
import { chromium } from '@playwright/test'
import { gzipSync } from 'node:zlib'
import { readFileSync, readdirSync } from 'node:fs'

const base = process.argv[2] ?? 'http://127.0.0.1:5190'

const browser = await chromium.launch()
const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 })
const page = await context.newPage()
const errors = []
page.on('pageerror', (e) => errors.push(e.message))

const cdp = await context.newCDPSession(page)
await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 })

await page.addInitScript(() => {
  window.__cls = 0
  window.__lcp = 0
  new PerformanceObserver((list) => {
    for (const entry of list.getEntries()) if (!entry.hadRecentInput) window.__cls += entry.value
  }).observe({ type: 'layout-shift', buffered: true })
  new PerformanceObserver((list) => {
    const last = list.getEntries().at(-1)
    if (last) window.__lcp = last.startTime
  }).observe({ type: 'largest-contentful-paint', buffered: true })
})

const t0 = Date.now()
await page.goto(base, { waitUntil: 'networkidle' })
const loadMs = Date.now() - t0
await page.waitForTimeout(2000)
const vitals = await page.evaluate(() => ({ cls: window.__cls, lcp: window.__lcp }))

// Frame cadence while Lenis scrolls, still under the 4x throttle.
await page.evaluate(() => {
  window.__frames = 0
  const start = performance.now()
  window.__fpsStart = start
  const loop = () => {
    window.__frames++
    window.__fpsRaf = requestAnimationFrame(loop)
  }
  window.__fpsRaf = requestAnimationFrame(loop)
})
for (let i = 0; i < 8; i++) {
  await page.mouse.wheel(0, 320)
  await page.waitForTimeout(250)
}
const scroll = await page.evaluate(() => {
  cancelAnimationFrame(window.__fpsRaf)
  const elapsed = (performance.now() - window.__fpsStart) / 1000
  return { frames: window.__frames, elapsed, fps: window.__frames / elapsed, y: window.scrollY }
})

// Added JavaScript, gzip, from the build output.
const files = readdirSync('dist/client/assets').filter((f) => f.endsWith('.js'))
const js = files.map((f) => ({ file: f, gzipKb: Math.round((gzipSync(readFileSync(`dist/client/assets/${f}`)).length / 1024) * 10) / 10 }))

console.log(
  JSON.stringify(
    {
      viewport: '390x844 @2x, 4x CPU throttle',
      loadMs,
      lcpMs: Math.round(vitals.lcp),
      cls: Math.round(vitals.cls * 1000) / 1000,
      scroll,
      js,
      errors,
    },
    null,
    2,
  ),
)
await browser.close()
