import { test, expect, type Page } from '@playwright/test'
import { randomUUID } from 'node:crypto'
import { execFileSync } from 'node:child_process'

test('Company to HR to employee to private review', async ({ page, browser, baseURL }, info) => {
  test.skip(
    info.project.name !== 'desktop' ||
      process.env.CLAIMDESK_GROUP_TEST !== 'isolated' ||
      !baseURL?.endsWith(':18147'),
    'Requires disposable group workspace with public library',
  )
  test.setTimeout(75000)
  page.setDefaultTimeout(9000)
  const password = randomUUID()
  const root = baseURL + '/#group'
  const button = (p: Page, name: string) => p.getByRole('button', { name, exact: true })
  async function activate(parent: Page, email: string) {
    const code = parent.locator('.gp-invites code')
    await expect(code).toBeVisible()
    const p = await browser.newPage({ viewport: { width: 1440, height: 960 } })
    p.setDefaultTimeout(10000)
    await p.goto(root)
    await button(p, 'Use invitation').click()
    await p.getByLabel('Work email').fill(email)
    await p.getByLabel(/invitation code/).fill(await code.innerText())
    await p.getByLabel(/Choose a password/).fill(password)
    await button(p, 'Activate your account').click()
    await button(parent, 'Dismiss codes').click()
    return p
  }
  await page.goto(baseURL + '/')
  await page.locator('.gp-entry').click()
  await expect(button(page, 'Create administrator')).toBeVisible()
  await page.screenshot({ path: '../local-output/gp-access.png' })
  await page.getByLabel('Work email').fill('admin@example.org')
  await page.getByLabel(/Choose a password/).fill(password)
  await button(page, 'Create administrator').click()
  await page.getByLabel('Company name').fill('Saffron Test Labs')
  await page.getByLabel('HR administrator email').fill('hr@example.org')
  const selection = page.getByLabel('Policy edition')
  const key = await selection
    .locator('option')
    .filter({ hasText: 'PRUHealth Group' })
    .getAttribute('value')
  await selection.selectOption(key!)
  await page.getByLabel('Group policy reference').fill('LOCAL-Q71')
  await page.getByLabel('Valid from').fill('2026-01-01')
  await page.getByLabel('Valid through').fill('2026-12-31')
  await page.getByLabel(/Sum insured/).fill('3,50,000')
  await button(page, 'Create company & invite HR').click()
  const hr = await activate(page, 'hr@example.org')
  await hr.getByText('Import a roster from Excel').click()
  await hr.getByLabel('Roster CSV').setInputFiles({
    name: 'input.csv',
    mimeType: 'text/csv',
    buffer: Buffer.from('name,email,member\nNeel,neel@example.org,GH-13\n'),
  })
  await button(hr, 'Confirm enrollment for 1').click()
  const emp = await activate(hr, 'neel@example.org')
  await expect(emp.getByText('PRUHealth Group', { exact: true })).toBeVisible()
  await button(emp, 'Already paid').click()
  await expect(emp.getByLabel(/Your question/)).toHaveValue(/reimbursement/)
  await expect(emp.getByLabel(/Request a review/)).not.toBeChecked()
  await emp.getByLabel('Treatment', { exact: true }).fill('Hip replacement')
  await emp.getByLabel('Treatment date').fill('2026-06-18')
  await emp
    .getByLabel(/Your question/)
    .fill('Does a waiting period or exclusion apply to hip replacement?')
  await emp.getByLabel(/Request a review/).check()
  const python = process.platform === 'win32' ? '../.venv/Scripts/python.exe' : '../.venv/bin/python'
  const buffer = execFileSync(python, [
    '-c',
    'import pymupdf,sys;d=pymupdf.open();d.new_page().insert_text((50,50),sys.argv[1]);sys.stdout.buffer.write(d.tobytes())',
    'Hospital invoice\nPatient: Neel\nMember ID: GH-13\nTreatment: Hip replacement\nGrand total: INR 17352.25',
  ])
  await emp.getByText('Add a bill or settlement statement').click()
  await emp
    .getByLabel(/Supporting records/)
    .setInputFiles({ name: 'visit.pdf', mimeType: 'application/pdf', buffer })
  await emp.screenshot({ path: '../local-output/gp-member.png' })
  await button(emp, 'Check assigned policy').click()
  await expect(emp.getByText(/Review #1 saved/)).toBeVisible({ timeout: 30000 })
  await expect(
    emp.getByRole('heading', { name: 'Check whether a waiting period applies' }),
  ).toBeVisible()
  await expect(emp.getByText(/More policy details/)).toBeVisible()
  await emp.screenshot({ path: '../local-output/member-wait.png' })
  await expect(emp.getByText(/Insurer confirmation needed/)).toBeVisible()
  await button(page, 'Refresh').click()
  await expect(
    page
      .getByRole('paragraph')
      .filter({ hasText: 'Does a waiting period or exclusion apply to hip replacement?' }),
  ).toBeVisible()
  await button(page, 'Review with AI').click()
  const brief = page.getByRole('dialog', { name: 'Policy investigation' })
  await expect(brief.getByText('Check first')).toBeVisible({ timeout: 45000 })
  await expect(brief.getByRole('textbox')).toHaveCount(1)
  await expect(brief.getByText('Possible treatment limit')).toBeHidden()
  await page.screenshot({ path: '../local-output/reviewer-focus.png' })
  await brief.getByText('Policy evidence', { exact: false }).first().click()
  await expect(brief.getByText('24 months in the standard wording', { exact: true })).toBeVisible({
    timeout: 45000,
  })
  await expect(brief.getByText('Possible treatment limit')).toBeVisible()
  await expect(brief.getByText('Pre-existing conditions', { exact: true })).toBeVisible()
  await page.screenshot({ path: '../local-output/officer-ai.png' })
  await brief.getByText('View evidence · p. 32, p. 33').click()
  await expect(brief.getByText(/Joint Replacement Surgery/)).toBeVisible()
  await expect(brief.getByRole('link', { name: /Open page 32/ })).toHaveAttribute(
    'href',
    new RegExp(key + '/source#page=32$'),
  )
  await expect(brief.getByLabel('Draft for employee')).toHaveValue(/policy p. 58/)
  await expect(button(page, 'Use draft')).toHaveCount(0)
  await expect(button(page, 'Post response')).toBeDisabled()
  await page.getByLabel('I checked the evidence').check()
  await brief.getByLabel('Draft for employee').fill('Please confirm the referral date.')
  await expect(button(page, 'Post response')).toBeDisabled()
  await page.getByLabel('I checked the evidence').check()
  await button(page, 'Close investigation').click()
  await button(page, 'Resume review').click()
  await expect(brief.getByLabel('Draft for employee')).toHaveValue('Please confirm the referral date.', {
    timeout: 45000,
  })
  await expect(button(page, 'Post response')).toBeDisabled()
  await page.getByLabel('I checked the evidence').check()
  await button(page, 'Post response').click()
  await expect(brief).toBeHidden()
  await page.getByText(/Answered requests/).click()
  await expect(page.getByText('Reviewer response')).toBeVisible()
  await button(hr, 'Refresh').click()
  await expect(hr.getByText(/hip replacement/i)).toHaveCount(0)
  await button(emp, 'Refresh').click()
  await expect(emp.getByRole('status').getByText('Please confirm the referral date.')).toBeVisible()
  await button(emp, 'Edit treatment').click()
  await expect(emp.getByLabel(/Request a review/)).not.toBeChecked()
  await emp.reload()
  await expect(emp.getByText('Please confirm the referral date.')).toBeVisible()
  await emp.getByLabel('Treatment', { exact: true }).fill('Malaria treatment')
  await emp.getByLabel('Treatment date').fill('2026-06-19')
  await emp
    .getByLabel(/Your question/)
    .fill('How will it cover my expensse, what document i have to submit and whom to contack?')
  await emp.getByLabel(/Request a review/).check()
  await button(emp, 'Check assigned policy').click()
  await expect(emp.getByText(/Review #2 saved/)).toBeVisible({ timeout: 30000 })
  await button(page, 'Refresh').click()
  await button(page, 'Review with AI').click()
  await expect(brief.getByText('Check first')).toBeVisible()
  await expect(brief.getByText(/Confirm where the employee/)).toBeVisible()
  await page.screenshot({ path: '../local-output/officer-clarify.png' })
  await brief.getByText('Policy evidence', { exact: false }).first().click()
  await expect(brief.getByText('Coverage needs confirmation')).toBeVisible()
  await expect(brief.getByText('Reimbursement documents', { exact: true })).toBeVisible()
  await expect(brief.getByText('Who to contact', { exact: true })).toBeVisible()
  const text = await brief.getByLabel('Draft for employee').inputValue()
  expect(text).toContain('payment receipts')
  expect(text).toContain('outpatient')
  expect(text).toContain('insurer’s claims team')
  expect(text).not.toContain('procedure name')
  expect(text.length).toBeLessThanOrEqual(575)
  await page.screenshot({ path: '../local-output/claim-guidance.png' })
  await button(page, 'Close investigation').click()
  await expect(page.getByText('1 open')).toBeVisible()
  await expect(button(page, 'Review with AI')).toBeVisible()
  await page.screenshot({ path: '../local-output/officer-queue.png' })
  await emp.reload()
  await emp.getByLabel('Treatment date').fill('2026-07-12')
  await emp.getByLabel(/Hospital cost in INR/).fill('200000')
  await emp
    .getByLabel(/Your question/)
    .fill("I'm admitted with a fever. I haven't paid the bill. What is cashleass?")
  await emp.screenshot({ path: '../local-output/group-entry.png' })
  await button(emp, 'Check assigned policy').click()
  await expect(
    emp.getByRole('heading', { name: 'Ask the hospital to request cashless approval' }),
  ).toBeVisible()
  await expect(emp.getByText(/insurer pays the hospital directly/)).toBeVisible()
  await expect(emp.getByText(/health card or policy number/)).toBeVisible()
  await expect(emp.getByLabel('Question to copy')).toHaveValue(/request cashless approval/)
  await expect(emp.locator('.gp-estimate')).toContainText('₹2,00,000')
  await expect(emp.locator('.gp-estimate')).toContainText('Unknown')
  await expect(emp.locator('.gp-journey li')).toHaveCount(3)
  await emp.screenshot({ path: '../local-output/employee-route.png' })
  await button(page, 'Refresh').click()
  await expect(page.getByText(/fever/i)).toHaveCount(0)
  await button(emp, 'Edit treatment').click()
  await emp
    .getByLabel(/Your question/)
    .fill('I paid the full hospital bill. How do I get my money back?')
  await button(emp, 'Check assigned policy').click()
  await expect(emp.getByRole('heading', { name: 'Prepare a reimbursement request' })).toBeVisible()
  await expect(emp.getByText(/payment receipts/)).toBeVisible()
  await emp.screenshot({ path: '../local-output/employee-paid.png' })
  await button(emp, 'Edit treatment').click()
  await emp
    .getByLabel(/Your question/)
    .fill('The hospital got initial approval for cashless treatment. What happens at discharge?')
  await button(emp, 'Check assigned policy').click()
  await expect(emp.getByLabel('Question to copy')).toHaveValue(/final bill/)
  await expect(emp.getByRole('heading', { name: 'Prepare a reimbursement request' })).toHaveCount(0)
  await emp.screenshot({ path: '../local-output/employee-discharge.png' })
  await button(emp, 'Edit treatment').click()
  await emp.getByLabel('Treatment', { exact: true }).fill('Fever')
  await emp.getByLabel(/Your question/).fill('How much of the bill was my share?')
  await emp.getByText('Add a bill or settlement statement').click()
  await emp.getByLabel(/I have the insurer/).check()
  await emp.getByLabel('Eligible amount (INR)').fill('195000')
  await emp.getByLabel('Insurer payment (INR)').fill('169999.99')
  await emp.getByLabel(/I verified both/).check()
  await button(emp, 'Check assigned policy').click()
  await expect(emp.getByRole('heading', { name: 'How your bill was split' })).toBeVisible()
  await expect(emp.locator('.gc-price')).toContainText('₹30,000.01')
  await expect(emp.locator('.gc-payment').first()).toContainText('₹1,69,999.99')
  await expect(emp.getByRole('heading', { name: 'Pre-authorization' })).toHaveCount(0)
  await emp.screenshot({ path: '../local-output/employee-statement.png' })
  await button(emp, 'Sign out').click()
  await expect(emp.getByLabel('Work email')).toBeVisible()
  await emp.close()
  await hr.close()
})
