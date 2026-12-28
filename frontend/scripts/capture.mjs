// Capture only from a dedicated, empty local instance.
import { chromium, expect } from '@playwright/test'
import { mkdir, writeFile } from 'node:fs/promises'
const baseURL = 'http://127.0.0.1:18151'
const assets = 'docs/assets/'
const output = assets + 'outputs/'
await mkdir(output, { recursive: true })
const record = process.argv.includes('--record')
const browser = await chromium.launch({ channel: 'chrome' })
const context = await browser.newContext({
  baseURL,
  viewport: { width: 1440, height: 990 },
  ...(record ? { recordVideo: { dir: 'local-output/reel', size: { width: 1280, height: 880 } } } : {}),
})
const page = await context.newPage()
const errors = []
page.on('pageerror', (e) => errors.push(e.message))
page.on('console', (m) => {
  if (m.type() === 'error') errors.push(m.text())
})
const click = (name) => page.getByRole('button', { name, exact: true }).click()
async function snap(name, full = false) {
  await page.evaluate(async () => {
    await document.fonts.ready
    window.scrollTo(0, 0)
  })
  await page.waitForTimeout(record ? 1700 : 200)
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy()
  await page.screenshot({ path: assets + name + '.png', fullPage: full, animations: 'disabled' })
  console.log(name)
}
async function ask(text) {
  await page.getByLabel('Follow-up question').fill(text)
  await click('Send message')
  await expect(page.getByLabel('Follow-up question')).toHaveValue('', { timeout: 20000 })
}
const complete = () =>
  expect(page.getByText('Analysis complete', { exact: true })).toBeVisible({ timeout: 20000 })
const attach = (...names) =>
  page
    .locator('input[type=file]')
    .setInputFiles(names.map((name) => 'samples/interview/' + name + '.pdf'))
try {
  expect((await (await page.request.get('/api/cases')).json()).length).toBe(0)
  await page.goto('/')
  await expect(page.getByLabel('Your question')).toBeVisible()
  await snap('home')
  await attach('invoice')
  await page.getByLabel('Your question').fill('How much will I pay after both plans?')
  await snap('document-upload')
  await click('Start new analysis')
  await complete()
  const id = new URL(page.url()).hash.split('/')[1]
  const v = await (await page.request.get('/api/cases/' + id)).json()
  expect(v.totals.gross).toBe(78234567)
  await writeFile(output + 'ledger.json', JSON.stringify(v.output.ledgers, null, 2) + '\n')
  await snap('financial-dashboard')
  await click('Documents and evidence')
  await snap('document-intelligence', true)
  await click('Agent activity')
  await snap('agent-workflow', true)
  await click('Financial breakdown')
  await snap('sankey-breakdown', true)
  await page.setViewportSize({ width: 390, height: 844 })
  await snap('mobile-dashboard', true)
  await page.setViewportSize({ width: 1440, height: 990 })
  await click('Assistant')
  await ask('How much did the second insurer contribute and why?')
  await snap('conversational-assistant', true)
  await page.getByLabel('Policy source').selectOption({ index: 1 })
  await ask('What is the room rent limit?')
  await expect(page.getByRole('link', { name: /Clause 1.4/ }).first()).toBeVisible({ timeout: 20000 })
  await snap('policy-evidence', true)
  await click('Overview')
  await click('Compare scenarios')
  await page.getByLabel('Use only primary insurance').check()
  await click('Calculate comparison')
  await expect(page.getByText(/change in your share/i)).toBeVisible()
  await snap('what-if-analysis', true)
  await click('Restore original')
  await click('Edit details')
  await attach('invoice', 'conflict')
  await click('Recheck analysis')
  await expect(page.getByText('Review required before release')).toBeVisible()
  await snap('clarification-recovery', true)
  await attach('invoice', 'corrected')
  await click('Resume analysis')
  await complete()
  const corrected = await (await page.request.get('/api/cases/' + id)).json()
  expect(corrected.output.ledgers).toEqual(v.output.ledgers)
  await click('Generated outputs')
  for (const kind of ['Primary pre-authorization', 'Secondary coordination', 'Financial analysis']) {
    const ready = page.waitForEvent('download')
    await page.getByRole('button', { name: new RegExp(kind) }).click()
    const file = await ready
    await file.saveAs(output + file.suggestedFilename())
  }
  await click('Generate audio')
  const audio = page.locator('audio')
  await expect(audio).toBeVisible()
  await audio.evaluate((a) => a.play())
  await expect.poll(() => audio.evaluate((a) => a.currentTime)).toBeGreaterThan(0.2)
  const ready = page.waitForEvent('download')
  await page.getByText('Download audio').click()
  await (await ready).saveAs(output + 'summary.wav')
  await snap('generated-documents', true)
  expect(errors).toEqual([])
  const video = page.video()
  await context.close()
  if (record) await video.saveAs(assets + 'offline-walkthrough.webm')
} finally {
  await browser.close()
}
