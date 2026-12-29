import { test, expect } from '@playwright/test'
import { execFileSync } from 'node:child_process'
test.beforeEach(async ({ page }, info) => {
  test.skip(
    info.project.name !== 'desktop' || process.env.CLAIMDESK_RECORDS_TEST !== '1',
    'Isolated records launcher, sizes set explicitly',
  )
  test.setTimeout(180000)
  page.setDefaultTimeout(18000)
  page.on('request', (r) => {
    if (r.method() === 'POST' && r.postData()?.includes('"mode":"live"'))
      throw Error('Unexpected live request')
  })
})
test('Hospital, follow-up, payments and accessible layout', async ({ page }) => {
  for (const width of [360, 390, 768, 1366, 1920]) {
    await page.setViewportSize({ width, height: width < 700 ? 844 : 960 })
    await page.goto('/#home')
    await page.getByText('Explore demo', { exact: true }).waitFor()
    await page.evaluate(() => document.fonts.ready)
    await page.screenshot({ path: '../local-output/reliable-home-' + width + '.png', fullPage: true })
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
    await page.getByRole('button', { name: /at the hospital now/ }).click()
    await expect(page.getByText(/Urgent care comes first/)).toBeVisible()
    await page.getByRole('button', { name: 'Pending', exact: true }).click()
    const check = page.getByRole('button', { name: 'Check my next step' })
    await check.focus()
    await page.keyboard.press('Enter')
    await expect(page.getByText('Follow up on the existing request')).toBeVisible({ timeout: 18000 })
    await expect(page.locator('.as-message')).toContainText('reference')
    await page.screenshot({ path: '../local-output/reliable-pending-' + width + '.png', fullPage: true })
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
    await page.getByText('Declined', { exact: true }).click()
    await expect(page.getByText('Follow up on the existing request')).toHaveCount(0)
    await check.click()
    await expect(page.locator('.as-message')).toContainText('reconsideration')
  }
  await page.goto('/#paid')
  await page.getByRole('button', { name: 'Check my next step' }).click()
  await expect(page.getByText('Prepare a reimbursement request')).toBeVisible()
  await page.getByLabel('Final invoice').selectOption('Available')
  await expect(page.getByText(/1 available/)).toBeVisible()
  await page.getByText('I have a settlement statement').click()
  for (const [label, value] of [
    ['Net hospital bill', '2 lakhs'],
    ['Eligible amount', '1,95,000'],
    ['Total insurer', '170000'],
    ['Patient payments', '20k'],
    ['Balance requested', '14,750'],
  ])
    await page.locator('.as-page').getByLabel(label, { exact: false }).fill(value)
  await page.getByRole('checkbox').check()
  await page.getByText('Reconcile payments', { exact: true }).click()
  await expect(page.locator('.as-price')).toContainText('10,000')
  await expect(page.getByText(/4,750.00 more/)).toBeVisible()
  await page.screenshot({ path: '../local-output/reliable-balance.png', fullPage: true })
  await page.getByLabel(/Net hospital bill/).fill('180000')
  await expect(page.locator('.as-price')).toHaveCount(0)
})
test('Explore demo, actual correction, artifacts and isolated officer', async ({ page }) => {
  await page.goto('/#demo')
  const button = (name: RegExp) => page.getByRole('button', { name }).first()
  await button(/Conflicting reports/).click()
  await button(/Check this case/).click()
  await expect(page.getByRole('alert')).toContainText(/laterality|conflict|side|match/i, {
    timeout: 30000,
  })
  await expect(page.locator('.gc-answer')).toHaveCount(0)
  await button(/Replace with corrected/).click()
  await button(/Check this case/).click()
  await expect(page.locator('.gc-answer')).toContainText('Covered in this simulation', {
    timeout: 45000,
  })
  await expect(page.locator('.gc-payment').first()).toContainText('1,43,392.68')
  await expect(page.locator('.gc-payment').nth(1)).toContainText('20,932.52')
  const pdf = page.locator('a[download$=".pdf"]').first()
  const [download] = await Promise.all([page.waitForEvent('download'), pdf.click()])
  await download.saveAs('../local-output/reliable-request.pdf')
  const sound = page.locator('audio').first()
  await sound.evaluate(async (el: HTMLAudioElement) => {
    await el.play()
  })
  await expect
    .poll(() => sound.evaluate((el: HTMLAudioElement) => el.currentTime), { timeout: 12000 })
    .toBeGreaterThan(0.15)
  const duration = await sound.evaluate((el: HTMLAudioElement) => {
    el.pause()
    return el.duration
  })
  expect(duration).toBeGreaterThan(2)
  const [wav] = await Promise.all([
    page.waitForEvent('download'),
    page.getByText('Download audio', { exact: true }).click(),
  ])
  await wav.saveAs('../local-output/reliable-summary.wav')
  console.log('Audio playback confirmed, seconds', duration)
  await page.screenshot({ path: '../local-output/reliable-agents.png', fullPage: true })
  await button(/All scenarios/).click()
  await button(/Cashless declined/).click()
  await button(/Review my letter/).click()
  await expect(page.getByLabel('Review request draft')).toBeVisible()
  await button(/All scenarios/).click()
  await button(/Officer review/).click()
  const select = page.getByLabel('Public policy')
  const key = await select.locator('option').filter({ hasText: 'PRUHealth Group' }).getAttribute('value')
  await select.selectOption(key!)
  await button(/Request practice review/).click()
  await expect(page.getByLabel('Review draft')).toHaveValue(/waiting period/i, { timeout: 55000 })
  await page.getByRole('checkbox').check()
  await page
    .getByLabel('Review draft')
    .fill('Please confirm the continuous cover date and any written waiver.')
  await expect(button(/Show reply/)).toBeDisabled()
  await page.getByRole('checkbox').check()
  await button(/Show reply/).click()
  await expect(page.locator('.as-message')).toContainText('waiver')
})
test('Edit one extracted value and recalculate from the same source', async ({ page }) => {
  await page.goto('/#bill')
  const buf = execFileSync(
    process.platform === 'win32' ? '../.venv/Scripts/python.exe' : '../.venv/bin/python',
    [
      '-c',
      'import pymupdf,sys;d=pymupdf.open();d.new_page().insert_text((50,50),"Hospital bill\\nGrand total: INR 23244.77\\nAdvance paid: INR 5000");sys.stdout.buffer.write(d.tobytes())',
    ],
  )
  await page
    .getByLabel('Document for review')
    .setInputFiles({ name: 'admission.pdf', mimeType: 'application/pdf', buffer: buf })
  await page.getByRole('button', { name: 'Check my bill', exact: true }).click()
  await expect(page.locator('.sp-total')).toContainText('18,244.77')
  await page.getByText('Check or correct extracted amounts').click()
  await page.getByLabel('Correct Deposit or advance').fill('6000')
  await expect(page.locator('.sp-total')).toHaveCount(0)
  await page.getByText('Confirm changes and check again').click()
  await expect(page.locator('.sp-total')).toContainText('17,244.77')
  await page.getByText('Check or correct extracted amounts').click()
  await expect(page.getByText(/Confirmed by user/).first()).toBeVisible()
})

test('Compare two permitted written estimates and invalidate on change', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: 'Statement calculator' }).click()
  await page.getByText('Can I compare which plan pays first?').click()
  const section = page.locator('details').filter({ hasText: 'Can I compare which plan pays first?' })
  for (const [key, value] of Object.entries({
    gross: '1 lakh',
    source_a: 'Appendix A p 8',
    source_b: 'Appendix B p 4',
    aa: '60000',
    ab: '25000.25',
    bb: '51000',
    ba: '37000',
  })) {
    await section.locator('input[name=' + key + ']').fill(value)
  }
  await section.getByRole('checkbox').check()
  await section.getByRole('button', { name: 'Compare my estimates' }).click()
  await expect(section.getByRole('status')).toContainText('12,000.00')
  await expect(section.getByRole('status')).toContainText('14,999.75')
  await section.locator('input[name=bb]').fill('44000')
  await expect(section.getByRole('status')).toHaveCount(0)
  await expect(section.getByRole('button', { name: 'Compare my estimates' })).toBeDisabled()
})
