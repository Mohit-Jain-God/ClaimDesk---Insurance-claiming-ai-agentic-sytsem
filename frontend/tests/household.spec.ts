import { test, expect } from '@playwright/test'
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { execFileSync } from 'node:child_process'

const python = process.platform === 'win32' ? '../.venv/Scripts/python.exe' : '../.venv/bin/python'
const question =
  'My husband needs knee surgery costing 4.5 lakh and I have physiotherapy bills of 30 thousand. We have two corporate insurance policies. How much will we need to pay?'
test.setTimeout(100000)

test('renamed household records, scoped drafts and verified payment flows', async ({ page }, info) => {
  const folder = '../local-output/household-' + info.project.name + '/'
  mkdirSync(folder, { recursive: true })
  const click = (name: string) => page.getByRole('button', { name, exact: true }).click()
  await page.goto('/')
  const files = ['invoice.png', 'report.pdf', 'estimate.jpg'].map((name, i) => ({
    name: 'upload-' + (i + 1) + name.slice(name.indexOf('.')),
    mimeType: ['image/png', 'application/pdf', 'image/jpeg'][i],
    buffer: readFileSync('public/samples/household/' + name),
  }))
  await page.locator('input[type=file]').setInputFiles(files)
  await page.locator('textarea[name=question]').fill(question)
  await click('Start new analysis')
  await expect(page.getByText('Analysis complete', { exact: true })).toBeVisible({ timeout: 35000 })
  await expect(page.getByText(/Combined bills/)).toContainText('4,80,000')
  const id = page.url().match(/case\/([a-f0-9-]+)/)![1]
  const v = await (await page.request.get('/api/cases/' + id)).json()
  expect(v.document_groups).toEqual([[1], [2, 3]])
  expect(v.output.ledgers.map((x: any) => [x.primary, x.secondary, x.patient])).toEqual([
    [1800000, 1200000, 0],
    [35240000, 9760000, 0],
  ])
  expect(v.events.some((e: any) => e.tool === 'reconcile')).toBeTruthy()
  writeFileSync(
    folder + 'ledger.json',
    JSON.stringify(
      {
        case_id: id,
        revision: v.revision,
        units: 'integer paise',
        totals: v.totals,
        ledgers: v.output.ledgers,
        document_groups: v.document_groups,
        codes: v.codes,
      },
      null,
      2,
    ),
  )
  await click('Financial breakdown')
  await page.locator('.sankey').screenshot({ path: folder + 'sankey.png' })
  await click('Documents and evidence')
  await expect(page.getByText(/Review-only suggestion · CPT 97110/)).toBeVisible()
  await click('Agent activity')
  await page.screenshot({ path: folder + 'activity.png', fullPage: true })
  await click('Generated outputs')
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy()
  await page.screenshot({ path: folder + 'outputs.png', fullPage: true })
  for (const pattern of [
    /Financial analysis report/,
    /Priya · Primary pre-authorization draft · Cedar Health/,
    /Priya · Secondary coordination draft · Harbour Care/,
    /Aarav · Primary pre-authorization draft · Harbour Care/,
    /Aarav · Secondary coordination draft · Cedar Health/,
  ]) {
    const waiting = page.waitForEvent('download')
    await page.getByRole('button', { name: pattern }).click()
    const file = await waiting
    const path = folder + file.suggestedFilename()
    await file.saveAs(path)
    const contents = execFileSync(python, [
      '-X',
      'utf8',
      '-c',
      'import sys,pymupdf;d=pymupdf.open(sys.argv[1]);print(" ".join(p.get_text() for p in d))',
      path,
    ]).toString()
    if (path.includes('M101')) {
      expect(contents).toContain('left knee stiffness')
      expect(contents).not.toMatch(/Aarav|Lakeside|M102|4,50,000/)
    } else if (path.includes('M102')) {
      expect(contents).toContain('right knee ACL tear')
      expect(contents).not.toMatch(/Priya|Willow|M101|97110/)
    } else expect(contents).toContain('4,80,000')
  }
  await page.getByLabel('Language').selectOption('en')
  await click('Generate audio')
  const wav = page.waitForEvent('download')
  await page.getByText(/Download audio/).click()
  await (await wav).saveAs(folder + 'summary.wav')
  expect(
    readFileSync(folder + 'summary.wav')
      .subarray(0, 4)
      .toString(),
  ).toBe('RIFF')
})

test('household clarification can resume through chat', async ({ page }) => {
  await page.goto('/')
  await page.locator('textarea[name=question]').fill(question)
  await page.getByRole('button', { name: 'Start new analysis' }).click()
  await expect(page.getByText(/needs an ID/).first()).toBeVisible({ timeout: 20000 })
  await page.getByRole('button', { name: 'Assistant', exact: true }).click()
  await page.getByLabel('Follow-up question').fill('Physiotherapy M101, knee surgery M102')
  await page.getByRole('button', { name: 'Send message' }).click()
  await expect(page.getByText('Analysis complete', { exact: true })).toBeVisible({ timeout: 20000 })
  await expect(page.getByText(/Combined bills/)).toContainText('4,80,000')
})
