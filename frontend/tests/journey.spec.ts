import { expect, test, type Page } from '@playwright/test'

async function inspect(page: Page, screen: string) {
  await page.evaluate(() => document.fonts.ready)
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy()
  await page.screenshot({ path: '../local-output/' + test.info().project.name + '-' + screen + '.png', fullPage: true })
}

test('home is idle, a sample runs on submit, and home clears it', async ({ page }) => {
  const posts: string[] = []
  page.on('request', r => { if (r.method() === 'POST') posts.push(r.url()) })
  await page.goto('/')
  await expect(page.getByRole('heading', { name: /Know your share/ })).toBeVisible()
  await inspect(page, 'home')
  await page.getByRole('button', { name: 'How it works' }).click()
  await expect(page.getByRole('dialog')).toContainText('Eligible amount')
  await page.getByRole('button', { name: 'Close' }).click()
  await page.getByRole('button', { name: /Day surgery/ }).click()
  expect(posts).toHaveLength(0)
  const response = page.waitForResponse('**/api/analyze')
  await page.getByRole('button', { name: 'Start new analysis' }).click()
  expect((await response).status()).toBe(200)
  await expect(page.getByText('The secondary plan contributes ₹40,000.')).toBeVisible()
  await expect(page.getByRole('heading', { name: '₹1,24,000' })).toBeVisible()
  await expect(page.getByText(/Sample · Day surgery/)).toBeVisible()
  await page.getByText('How we calculated this').click()
  await expect(page.getByText(/smaller of/)).toContainText('₹50,000')
  await inspect(page,'sample')
  await page.getByText('Back home').click()
  await expect(page.getByLabel('Your question')).toHaveValue('')
  await expect(page.getByText('₹1,24,000')).toHaveCount(0)
  expect(posts).toHaveLength(1)
})

test('a failed upload never falls back to a sample, then a real PDF works', async ({ page }) => {
  await page.goto('/')
  const picker = page.locator('input[type=file]')
  const start = page.getByRole('button', { name: 'Start new analysis' })
  await page.getByRole('button', { name: /Hospital stay/ }).click()
  await page.getByText('Use my files').click()
  await picker.setInputFiles({ name: 'bad.pdf', mimeType: 'application/pdf', buffer: Buffer.from('bad') })
  await page.getByLabel('Your question').fill('What do I owe?')
  await start.click()
  await expect(page.getByRole('alert')).toContainText('valid PDF')
  await expect(page.getByText('Your cost breakdown')).toHaveCount(0)
  await inspect(page,'error')
  await page.getByRole('button', { name: 'Remove bad.pdf' }).click()
  await picker.setInputFiles('public/samples/diagnostics.pdf')
  await start.click()
  await expect(page.getByText('Your estimated share is ₹2,400.25.')).toBeVisible()
  await expect(page.getByText(/Uploaded documents/)).toBeVisible()
  await inspect(page,'upload')
  await start.click()
  await expect(page.getByLabel('Your question')).toHaveValue('')
})

test('manual one-paise estimate and visible pending state', async ({ page }) => {
  await page.goto('/')
  await page.getByText('Enter amounts manually').click()
  await page.getByLabel('Eligible amount').fill('913.81')
  await page.getByLabel('Primary paid').fill('710.25')
  await page.getByLabel('Secondary normal').fill('203.55')
  await page.getByLabel('Your question').fill('What is my share?')
  // Hold only the test request until the pending UI is observed, then forward it unchanged.
  let release!: () => void
  const gate = new Promise<void>(resolve => { release = resolve })
  await page.route('**/api/analyze', async route => { await gate; await route.continue() })
  await page.getByRole('button', { name: 'Start new analysis' }).click()
  await expect(page.getByRole('button', { name: /Analyzing/ })).toBeDisabled()
  release()
  await expect(page.getByText('Your estimated share is ₹0.01.')).toBeVisible()
})

test('a new scan requests missing benefits, then reconciles them', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByText('Fictional data only')).toBeInViewport()
  const scan = await page.evaluate(() => {
    const canvas = document.createElement('canvas')
    canvas.width = 900
    canvas.height = 220
    const ctx = canvas.getContext('2d')!
    ctx.fillStyle = 'white'
    ctx.fillRect(0, 0, canvas.width, canvas.height)
    ctx.fillStyle = 'black'
    ctx.font = '42px Arial'
    ctx.fillText('Eligible amount: 5382', 40, 110)
    return canvas.toDataURL().split(',')[1]
  })
  await page.locator('input[type=file]').setInputFiles({
    name: 'new-scan.png', mimeType: 'image/png', buffer: Buffer.from(scan, 'base64')
  })
  await page.getByLabel('Your question').fill('How much do I owe?')
  const start = page.getByRole('button', { name: 'Start new analysis' })
  await start.click()
  await expect(page.getByRole('alert')).toContainText('Primary paid, Secondary normal')
  await page.getByLabel('Primary paid').fill('3859')
  await page.getByLabel('Secondary normal').fill('1100')
  await start.click()
  await expect(page.getByText('Your estimated share is ₹423.')).toBeVisible()
  await expect(page.getByText(/new-scan.png · Page 1 · OCR/)).toBeVisible()
  await inspect(page, 'ocr')
})
