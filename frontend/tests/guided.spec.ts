import { test, expect } from '@playwright/test'
import { execFileSync } from 'node:child_process'

test.beforeEach(async ({ page }, info) => {
  test.skip(
    info.project.name !== 'desktop' || process.env.CLAIMDESK_RECORDS_TEST !== '1',
    'Desktop records launcher only',
  )
  test.setTimeout(150000)
  await page.goto('/#check')
  await expect(page.getByRole('heading', { name: 'Can I claim this treatment?' })).toBeVisible()
})

test('Explicit sample selections, verified cost, attachments and hold after edit', async ({ page }) => {
  const box = page.locator('.gc')
  await expect(box.getByLabel('Health plan 1')).toHaveValue('')
  await expect(box.locator('option').filter({ hasText: 'ICICI Lombard' })).toHaveCount(1)
  await expect(box.getByText(/Cedar Health/)).toHaveCount(0)
  await page.screenshot({ path: '../local-output/guide-home.png', fullPage: true })
  await box.getByRole('button', { name: 'Try sample plans' }).click()
  await box.getByLabel('Health plan 1').selectOption('harbour')
  await box.getByRole('button', { name: 'Add a second plan' }).click()
  await box.getByLabel('Health plan 2').selectOption('cedar')
  await box.getByLabel(/own employer plan/).selectOption('1')
  await box.getByText('Continue to treatment').click()
  await box.getByLabel('Treatment date').fill('2026-05-19')
  const python = process.platform === 'win32' ? '../.venv/Scripts/python.exe' : '../.venv/bin/python'
  const buffer = execFileSync(python, [
    '-c',
    'import pymupdf,sys;d=pymupdf.open();d.new_page().insert_text((50,50),sys.argv[1]);sys.stdout.buffer.write(d.tobytes())',
    'Surgery estimate\nPatient: Dana\nHospital: Willow Centre\nTreatment: Knee surgery\nFindings: left knee pain\nEstimated cost: INR 56,872.41',
  ])
  await box
    .getByLabel('Medical documents')
    .setInputFiles({ name: 'estimate.pdf', mimeType: 'application/pdf', buffer })
  await box.getByLabel('Your question').fill('Can I claim knee surgery?')
  await page.screenshot({ path: '../local-output/guide-treatment.png', fullPage: true })
  await box.getByText('Check coverage', { exact: true }).click()
  await expect(box.locator('.gc-answer')).toContainText('Covered in this simulation', { timeout: 40000 })
  await expect(box.locator('.gc-payment').first()).toContainText('Cedar Health₹46,685.17')
  await expect(box.locator('.gc-payment').nth(1)).toContainText('Harbour Care₹10,187.24')
  await expect(box.locator('.gc-price strong')).toHaveText('₹0')
  await expect(box.locator('.gc-file')).toHaveCount(2)
  const dl = page.waitForEvent('download')
  await box.locator('.gc-file').first().click()
  expect((await dl).suggestedFilename()).toMatch(/pdf$/)
  await box.locator('audio').evaluate(async (a: HTMLAudioElement) => {
    a.muted = true
    await a.play()
    a.pause()
    if (!(a.duration > 1)) throw Error('invalid audio')
  })
  await page.screenshot({ path: '../local-output/guide-result.png', fullPage: true })
  await box.getByText('Edit treatment').click()
  await box.getByLabel('Hospital cost').fill('1621')
  await box.getByText('Check coverage', { exact: true }).click()
  await expect(box.getByRole('alert')).toContainText('must agree', { timeout: 30000 })
  await expect(box.locator('.gc-price,audio,.gc-file')).toHaveCount(0)
})

test('Choose wording, keep plan through library visit, no assumed payments', async ({ page }) => {
  const box = page.locator('.gc')
  const choice = box.getByLabel('Health plan 1')
  const key = await choice
    .locator('option')
    .filter({ hasText: 'ICICI Lombard' })
    .first()
    .getAttribute('value')
  await choice.selectOption(key!)
  await box.getByText('My plan isn’t listed').click()
  await page.getByText('Back to my plans').click()
  await expect(choice).toHaveValue(key!)
  await box.getByText('Continue to treatment').click()
  await box.getByText('Check coverage', { exact: true }).click()
  await expect(box.getByLabel('Treatment name')).toBeFocused()
  await expect(box.getByRole('alert')).toContainText('No bill or medical code')
  await expect(box.locator('.ag-progress')).toHaveCount(0)
  await box.getByLabel('Your question').fill('Is an MRI covered?')
  await box.getByText('Check coverage', { exact: true }).click()
  await expect(box.locator('.gc-answer')).toContainText('Insurer confirmation needed', {
    timeout: 90000,
  })
  await expect(box.getByText('Open original page').first()).toBeVisible()
  await expect(box.locator('.gc-price,audio')).toHaveCount(0)
  await page.screenshot({ path: '../local-output/guide-wording.png', fullPage: true })
  await box.getByText('Start over').click()
  await expect(choice).toHaveValue('')
})

test('A date or exclusion can block a simulated estimate', async ({ page }) => {
  const box = page.locator('.gc')
  await box.getByRole('button', { name: 'Try sample plans' }).click()
  await box.getByLabel('Health plan 1').selectOption('cedar')
  await box.getByLabel(/How is the patient covered/).selectOption('employee')
  await box.getByText('Continue to treatment').click()
  await box.getByLabel('Treatment name').fill('Cosmetic surgery')
  await box.getByLabel('Treatment date').fill('2026-07-01')
  await box.getByLabel('Hospital cost').fill('39999.10')
  await box.getByText('Check coverage', { exact: true }).click()
  await expect(box.locator('.gc-answer')).toContainText('Excluded in this simulation')
  await expect(box.locator('.gc-price,audio,.gc-file')).toHaveCount(0)
})

test('Practice PDFs enter the same flow after explicit selection', async ({ page }) => {
  const box = page.locator('.gc')
  await box.getByRole('button', { name: 'Try sample plans' }).click()
  await box.getByLabel('Health plan 1').selectOption('harbour')
  await box.getByLabel(/How is the patient covered/).selectOption('dependent')
  await box.getByText('Continue to treatment').click()
  await box.getByText('Use a fictional estimate and report', { exact: true }).click()
  await expect(box.getByText('Fictional report.pdf', { exact: true })).toBeVisible()
  await box.getByLabel('Treatment date').fill('2026-08-22')
  await box.getByRole('button', { name: 'Check coverage', exact: true }).click()
  await expect(box.locator('.gc-answer')).toContainText('Knee surgery', { timeout: 30000 })
  await expect(box.locator('.gc-file')).toHaveCount(1)
  await expect(box.locator('.gc-payment')).toHaveCount(2)
})

test('Two public editions require a confirmed order and statement values for a personal estimate', async ({
  page,
}) => {
  const box = page.locator('.gc')
  const first = box.getByLabel('Health plan 1')
  const second = box.getByLabel('Health plan 2')
  await first.selectOption(
    (await first.locator('option').filter({ hasText: 'ICICI Lombard' }).first().getAttribute('value'))!,
  )
  await box.getByRole('button', { name: 'Add a second plan' }).click()
  await second.selectOption(
    (await second.locator('option').filter({ hasText: 'HDFC ERGO' }).first().getAttribute('value'))!,
  )
  const order = box.getByLabel(/Which plan did your insurers/)
  await order.selectOption('unknown')
  await box.getByText('Continue to treatment').click()
  await expect(box.getByText(/I have confirmed benefit/)).toHaveCount(0)
  await box.getByText('Change plans').click()
  await order.selectOption('1')
  await box.getByText('Continue to treatment').click()
  await box.getByLabel('Treatment name').fill('MRI')
  await box.getByLabel('Hospital cost').fill('13874.15')
  await box.getByLabel(/I have confirmed benefit/).check()
  await box.getByLabel(/Amount the policy considers eligible/).fill('12000')
  await box.getByLabel(/Payment from HDFC ERGO/).fill('8176.50')
  await box.getByLabel(/What ICICI Lombard would pay/).fill('5935')
  await box.getByRole('button', { name: 'Check coverage', exact: true }).click()
  await expect(box.locator('.gc-price strong')).toHaveText('₹1,874.15', { timeout: 90000 })
  await expect(box.locator('.gc-payment').nth(1)).toHaveText('ICICI Lombard₹3,823.50')
  await expect(box.locator('.gc-answer')).toContainText('Insurer confirmation needed')
  await expect(box.locator('.gc-file')).toHaveCount(0)
  await box.getByRole('button', { name: 'Edit treatment' }).click()
  await box.getByText('Change plans').click()
  await order.selectOption('0')
  await box.getByText('Continue to treatment').click()
  await expect(box.getByLabel(/I have confirmed benefit/)).not.toBeChecked()
  await box.getByLabel(/I have confirmed benefit/).check()
  await expect(box.getByLabel(/Payment from ICICI Lombard/)).toHaveValue('')
  await expect(box.getByLabel(/What HDFC ERGO would pay/)).toHaveValue('')
})
