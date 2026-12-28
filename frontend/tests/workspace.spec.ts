import { test, expect, type Page } from '@playwright/test'
import { execFileSync, spawn } from 'node:child_process'
import { once } from 'node:events'
import { Buffer } from 'node:buffer'

const python = process.platform === 'win32' ? '../.venv/Scripts/python.exe' : '../.venv/bin/python'
const command = process.platform === 'win32' ? '.venv/Scripts/python.exe' : '.venv/bin/python'
const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
const complete = (page: Page) =>
  expect(page.getByText('Analysis complete', { exact: true })).toBeVisible({ timeout: 25000 })
function pdf(text: string) {
  return {
    name: 'example.pdf',
    mimeType: 'application/pdf',
    buffer: execFileSync(python, [
      '-c',
      'import pymupdf,sys; doc=pymupdf.open();doc.new_page().insert_text((40,40),sys.argv[1]);sys.stdout.buffer.write(doc.tobytes())',
      text,
    ]),
  }
}
const invoice =
  'Hospital Invoice\nHospital: Maple Clinic\nPatient: Zoya\nMember ID: M103\nTreatment: MRI\nFindings: right knee pain\nInvoice total: INR 67123.45'
async function send(page: Page, text: string) {
  await page.getByLabel('Follow-up question').fill(text)
  await button(page, 'Send message').click()
  await expect(page.getByLabel('Follow-up question')).toHaveValue('')
}
async function nav(page: Page, name: string) {
  if (await button(page, 'Open navigation').isVisible()) await button(page, 'Open navigation').click()
  await button(page, name).click()
}
async function inspect(page: Page, name: string) {
  await page.evaluate(() => document.fonts.ready)
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy()
  await page.screenshot({ path: '../local-output/' + name + '.png', fullPage: true })
}
test.setTimeout(120000)

test('new invoice, follow-up, comparison, evidence, downloads and real playback', async ({
  page,
}, info) => {
  await page.goto('/')
  await page.locator('input[type=file]').setInputFiles(pdf(invoice))
  await button(page, 'Start new analysis').click()
  await complete(page)
  await expect(page.getByText('Combined bills', { exact: false })).toContainText('67,123.45')
  await button(page, 'Ask a follow-up').click()
  await send(page, 'What if the bill increases by 20%?')
  await expect(page.getByText('₹80,548.14', { exact: true }).first()).toBeVisible()
  await send(page, 'Why did the second insurer contribute less?')
  await expect(page.getByText(/Hypothetical · Zoya/)).toBeVisible()
  await inspect(page, 'chat-' + info.project.name)
  await page.reload()
  await button(page, 'Restore original').click()
  await button(page, 'Overview').click()
  await expect(page.getByText(/Combined bills/)).toContainText('67,123.45')
  await button(page, 'Documents and evidence').click()
  const href = await page.getByText('Preview original').getAttribute('href')
  expect((await page.request.get(href!)).status()).toBe(200)
  await page.getByLabel(/Category/).selectOption('diagnostic_report')
  await expect(page.getByText(/user correction/)).toBeVisible()
  await button(page, 'Generated outputs').click()
  for (const kind of ['Primary pre-authorization', 'Secondary coordination', 'Financial analysis']) {
    const download = page.waitForEvent('download')
    await page.getByRole('button', { name: new RegExp(kind) }).click()
    const file = await download
    await file.saveAs('../local-output/' + info.project.name + '-' + file.suggestedFilename())
    const text = execFileSync(python, [
      '-c',
      'import sys,pymupdf;d=pymupdf.open(sys.argv[1]);print(d[0].get_text());d[0].get_pixmap().save(sys.argv[2])',
      (await file.path())!,
      '../local-output/' + file.suggestedFilename() + '.png',
    ]).toString()
    expect(text).toContain('67,123.45')
    expect(text).toContain('Zoya')
  }
  for (const lang of ['en', 'hi', 'mr']) {
    await page.getByLabel('Language').selectOption(lang)
    await button(page, 'Generate audio').click()
    const audio = page.locator('audio')
    await expect(audio).toBeVisible()
    await audio.evaluate(async (a: HTMLAudioElement) => {
      await a.play()
    })
    await expect.poll(() => audio.evaluate((a: HTMLAudioElement) => a.currentTime)).toBeGreaterThan(0.1)
    expect(
      await audio.evaluate((a: HTMLAudioElement) => {
        a.pause()
        a.currentTime = 1
        return a.duration
      }),
    ).toBeGreaterThan(5)
    const file = page.waitForEvent('download')
    await page.getByText('Download audio').click()
    await (await file).saveAs('../local-output/' + lang + '.wav')
  }
  await inspect(page, 'outputs-' + info.project.name)
  await button(page, 'Edit details').click()
  await page
    .locator('input[type=file]')
    .setInputFiles([pdf(invoice), pdf('MRI report\nFindings: left knee')])
  await button(page, 'Recheck analysis').click()
  await expect(page.getByText('Review required before release')).toBeVisible()
  await expect(page.getByText(/Combined bills/)).toHaveCount(0)
  await expect(button(page, 'Generated outputs')).toHaveCount(0)
  const id = new URL(page.url()).hash.split('/')[1]
  expect((await page.request.get('/api/cases/' + id + '/pdf/report')).status()).toBe(409)
  await inspect(page, 'conflict-' + info.project.name)
  await page
    .locator('input[type=file]')
    .setInputFiles([pdf(invoice), pdf('MRI report\nFindings: right knee')])
  await button(page, 'Resume analysis').click()
  await complete(page)
})

test('policy wording, question-only intake, correction, history search and isolation', async ({
  page,
}, info) => {
  await page.goto('/#assistant')
  await page.getByLabel('Your question').fill('My surgery estimate is 450000.')
  await button(page, 'Ask assistant').click()
  await expect(page.getByText('Review required before release')).toBeVisible()
  await send(page, 'I have two corporate policies.')
  await page.getByLabel('Follow-up question').fill('M104 ACL reconstruction')
  await button(page, 'Send message').click()
  await complete(page)
  await button(page, 'Assistant').click()
  await send(page, 'How much will I personally pay?')
  await expect(page.getByText(/Estimate · Noor/)).toBeVisible()
  await page.getByLabel('Policy source').selectOption({ index: 1 })
  await send(page, 'What is the room rent limit?')
  await expect(page.getByRole('link', { name: /Clause 1.4/ }).first()).toBeVisible({ timeout: 15000 })
  const ref = new URL(page.url()).hash.split('/')[1]
  await nav(page, 'My Analyses')
  await page.getByLabel('Search analyses').fill(ref)
  await button(page, 'Rename').click()
  await page.getByLabel('Analysis title').fill('North clinic follow-up')
  await button(page, 'Save title').click()
  await page.getByText('North clinic follow-up').first().click()
  await button(page, 'Assistant').click()
  await expect(page.getByText(/Estimate · Noor/)).toBeVisible()
  await inspect(page, 'reopened-' + info.project.name)
  await button(page, 'New case').click()
  await page.getByLabel('Member ID').fill('M107')
  await page.getByLabel('Treatment').fill('MRI')
  await page.getByLabel('Bill total').fill('98765432.01')
  await button(page, 'Run analysis').click()
  await complete(page)
  await expect(page.getByText(/Combined bills/)).toContainText('9,87,65,432.01')
  await expect(page.locator('.shares b').first()).toHaveText('₹0')
  await expect(page.getByText(/Noor/)).toHaveCount(0)
  await button(page, 'Financial breakdown').click()
  await inspect(page, 'large-' + info.project.name)
  expect(
    await page.locator('.metrics b').evaluateAll((nodes) =>
      nodes.every((n) => {
        const r = document.createRange()
        r.selectNodeContents(n)
        return r.getClientRects().length === 1
      }),
    ),
  ).toBeTruthy()
})

test('responsive home, household, group by issuer, primary-only and restore', async ({ page }, info) => {
  test.skip(info.project.name !== 'desktop', 'Custom viewport sweep runs once')
  const widths = [375, 390, 768, 1024, 1366, 1440, 1920]
  await page.goto('/')
  for (const width of widths) {
    await page.setViewportSize({ width, height: 900 })
    await inspect(page, 'home-' + width)
  }
  await page.getByText('Sen household', { exact: true }).click()
  await button(page, 'Start new analysis').click()
  await complete(page)
  await expect(page.locator('.metrics b').first()).toHaveText('₹0')
  await button(page, 'Financial breakdown').click()
  for (const width of widths) {
    await page.setViewportSize({ width, height: 900 })
    await inspect(page, 'financial-' + width)
  }
  await page.getByLabel('Group contributions by').selectOption('company')
  await expect(page.getByRole('button', { name: /^Cedar Health/ })).toContainText('1,15,600')
  await button(page, 'Percentages').click()
  await page.getByLabel('Filter patient').selectOption({ index: 1 })
  await expect(page.getByRole('button', { name: /^Harbour Care/ })).toContainText('40.00%')
  await button(page, 'Compare scenarios').click()
  await page.getByLabel('Use only primary insurance').check()
  await button(page, 'Calculate comparison').click()
  await expect(page.getByText(/change in your share/i)).toContainText('12,000')
  await inspect(page, 'compare')
  await button(page, 'Restore original').click()
  await expect(page.getByText(/change in your share/i)).toHaveCount(0)
})

test('unsupported file and provider outage never release money', async ({ page }) => {
  await page.goto('/')
  await page
    .locator('input[type=file]')
    .setInputFiles({ name: 'bad.txt', mimeType: 'text/plain', buffer: Buffer.from('test') })
  await expect(page.getByRole('alert')).toContainText('JPEG')
  await button(page, 'Coordinate two plans').click()
  await page.getByLabel('Member ID').fill('M110')
  await page.getByLabel('Treatment').fill('MRI')
  await page.getByLabel('Bill total').fill('90000')
  await button(page, 'Run analysis').click()
  await expect(page.getByText(/unavailable after bounded retries/)).toBeVisible()
  await expect(page.getByText(/Combined bills/)).toHaveCount(0)
  await expect(page.locator('.metrics')).toHaveCount(0)
  await expect(page.getByText(/retry 2/).first()).toBeVisible()
})

test('sample files follow the evidence gate and sample comparison keeps the original', async ({
  page,
}) => {
  await page.goto('/#coordination')
  await page.getByText('Conflicting records', { exact: true }).click()
  await button(page, 'Run analysis').click()
  await expect(page.getByText('Review required before release')).toBeVisible()
  await page
    .locator('input[type=file]')
    .setInputFiles(['public/samples/clinical/corrected.pdf', 'public/samples/clinical/estimate.pdf'])
  await button(page, 'Resume analysis').click()
  await complete(page)
  await expect(page.getByText(/Combined bills/)).toContainText('1,64,325.20')
  await button(page, 'New case').click()
  await page.getByText('Single-policy comparison').click()
  await button(page, 'Run analysis').click()
  await expect(page.getByLabel('Use only primary insurance')).toBeChecked()
  await button(page, 'Calculate comparison').click()
  await expect(page.getByText(/change in your share/i)).toContainText('26,800')
  await button(page, 'Restore original').click()
  await button(page, 'Overview').click()
  await expect(page.locator('.metrics b').first()).toHaveText('₹0')
})

test('member details alone start a case and the sidebar returns to its conversation', async ({
  page,
}) => {
  await page.goto('/')
  await button(page, 'Add member or policy details').click()
  await page.getByLabel('Member ID').fill('M103')
  await page.getByLabel('Treatment').fill('MRI')
  await page.getByLabel('Bill total').fill('0.01')
  await button(page, 'Start new analysis').click()
  await complete(page)
  await expect(page.locator('.metrics b').first()).toHaveText('₹0.01')
  await nav(page, 'AI Assistant')
  await button(page, 'Overview').click()
  await nav(page, 'AI Assistant')
  await expect(page.getByLabel('Follow-up question')).toBeVisible()
})

test('real server restart and injected invalid planner response', async ({ page }, info) => {
  test.skip(info.project.name !== 'desktop', 'Isolated server restart runs once')
  const port = 18131
  const origin = 'http://127.0.0.1:' + port
  const launch = () =>
    spawn(command, ['-m', 'tests.browser_server', String(port)], {
      cwd: '..',
      windowsHide: true,
      env: {
        ...process.env,
        GEMINI_API_KEY: 'synthetic-test-only',
        CLAIMDESK_LIVE: '1',
        GEMINI_MODEL: 'local-invalid',
      },
    })
  let child = launch()
  const wait = () =>
    expect
      .poll(
        async () => {
          try {
            return (await page.request.get(origin + '/api/intelligence/status')).status()
          } catch {
            return 0
          }
        },
        { timeout: 30000 },
      )
      .toBe(200)
  try {
    await wait()
    await page.goto(origin + '/#assistant')
    await page.getByLabel('Your question').fill('What is a deductible?')
    await button(page, 'Ask assistant').click()
    await expect(page.getByText(/General information/)).toBeVisible()
    await send(page, 'How does coinsurance work?')
    await expect(page.getByText(/Coinsurance is your percentage/)).toBeVisible()
    child.kill()
    await once(child, 'exit')
    child = launch()
    await wait()
    await page.reload()
    await expect(page.getByText(/Coinsurance is your percentage/)).toBeVisible()
    await button(page, 'New case').click()
    await page.getByText('Try household').click()
    await page.getByLabel(/Allow Gemini/).check()
    await button(page, 'Run analysis').click()
    await expect(page.getByText(/Live plan failed validation/)).toBeVisible()
    await expect(page.locator('.metrics')).toHaveCount(0)
  } finally {
    child.kill()
  }
})
