import { test, expect } from '@playwright/test'
import { execFileSync } from 'node:child_process'

test('Choose a task, review a decision locally and return home', async ({ page }, info) => {
  test.skip(
    info.project.name !== 'desktop' || process.env.CLAIMDESK_RECORDS_TEST !== '1',
    'Desktop records launcher',
  )
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'What do you need help with?' })).toBeVisible()
  await page.screenshot({ path: '../local-output/support-home.png' })
  await page.getByText('See how the seven agents check a sample case').click()
  await page.getByRole('button', { name: 'Run sample case' }).click()
  await expect(page.getByText('7 of 7 agents ran')).toBeVisible({ timeout: 20000 })
  await page.getByRole('button', { name: /Independent check Complete/ }).click()
  await expect(page.locator('.ag-finding')).toContainText('reconciled every paisa')
  await expect(page.locator('.gc-file')).toHaveCount(2)
  await page.getByText('Close sample').click()
  await page.getByRole('button', { name: /I heard from my insurer/ }).click()
  await page.getByText('Paste text', { exact: true }).click()
  await page.getByLabel('Decision and reason').fill('Reason for rejection: Missing discharge summary')
  await page.getByRole('button', { name: 'Review my letter' }).click()
  await expect(page.getByLabel('Review request draft')).toHaveValue(
    /Which pages of the discharge summary/,
  )
  await page.goBack()
  await page.getByRole('button', { name: /I have a hospital bill/ }).click()
  await expect(page.getByText('Add your itemised bill')).toBeVisible()
  await page.getByRole('button', { name: 'All tasks' }).click()
  await page.getByRole('button', { name: /planning treatment/ }).click()
  await expect(page.getByText('Can I claim this treatment?')).toBeVisible()
})

test('Discharge payments, message and replacement approval stay separate', async ({ page }, info) => {
  test.skip(
    info.project.name !== 'desktop' || process.env.CLAIMDESK_RECORDS_TEST !== '1',
    'Desktop records launcher',
  )
  const python = process.platform === 'win32' ? '../.venv/Scripts/python.exe' : '../.venv/bin/python'
  function document(name: string, body: string) {
    return {
      name,
      mimeType: 'application/pdf',
      buffer: execFileSync(python, [
        '-c',
        'import pymupdf,sys;d=pymupdf.open();d.new_page().insert_text((50,50),sys.argv[1]);sys.stdout.buffer.write(d.tobytes())',
        body,
      ]),
    }
  }
  await page.goto('/#bill')
  const upload = page.getByLabel('Document for review')
  await page.getByLabel(/hospital asking/).fill('37400')
  await upload.setInputFiles([
    document('bill.pdf', 'Hospital invoice\nGrand total: INR 186400\nAdvance paid: 25000'),
    document('credit.pdf', 'Cashless payment received: 124000'),
  ])
  await page.getByLabel(/same patient/).check()
  await page
    .getByLabel(/Insurer message \(optional\)/)
    .fill('Please supply the discharge summary by 14 January 2027.')
  const submit = page.getByRole('button', { name: 'Check my bill', exact: true })
  await submit.click()
  await expect(page.locator('.sp-total')).toContainText('₹37,400.00')
  await expect(page.getByText(/Document 2 .*Cashless payment received/)).toBeVisible()
  await expect(page.locator('.sp-insurer').getByText(/Timing mentioned/)).toContainText(
    '14 January 2027',
  )
  await page.screenshot({ path: '../local-output/reconciled.png' })
  await page.getByText('Edit documents').click()
  await page.getByLabel('Remove file 2').click()
  await upload.setInputFiles(document('approval.pdf', 'Cashless amount approved: 124000'))
  await page.getByLabel(/same patient/).check()
  await submit.click()
  await expect(page.locator('.sp-total')).toContainText('Payment still needs confirmation')
  await expect(page.locator('.sp-total')).not.toContainText('37,400')
  await page.getByRole('button', { name: 'Start over' }).click()
  await expect(page.getByLabel(/hospital asking/)).toHaveValue('')
  await expect(page.getByText('approval.pdf', { exact: false })).toHaveCount(0)
})

test('Scanned summary and manual comparison use separate sources', async ({ page }, info) => {
  test.skip(
    info.project.name !== 'desktop' || process.env.CLAIMDESK_RECORDS_TEST !== '1',
    'Desktop records launcher',
  )
  const python = process.platform === 'win32' ? '../.venv/Scripts/python.exe' : '../.venv/bin/python'
  const buffer = execFileSync(python, [
    '-c',
    "import sys;sys.path[:0]=['..','../tests'];from test_bill_summary import fictional_scan;sys.stdout.buffer.write(fictional_scan())",
  ])
  await page.goto('/#bill')
  await page
    .getByLabel('Document for review')
    .setInputFiles({ name: 'synthetic.jpg', mimeType: 'image/jpeg', buffer })
  await page.getByRole('button', { name: 'Check my bill', exact: true }).click()
  await expect(page.locator('.sp-total')).toContainText('₹60,400.00', { timeout: 15000 })
  await expect(page.locator('.sp-total')).toContainText('total receipts')
  await page.getByRole('button', { name: 'Enlarge' }).click()
  await expect(page.getByAltText('Your bill')).toBeVisible()
  await page.screenshot({ path: '../local-output/summary-check.png' })
  await page.getByRole('button', { name: 'Edit documents' }).click()
  await page.getByRole('button', { name: 'Enter printed totals' }).click()
  await expect(page.locator('.sp-total')).toHaveCount(0)
  await page.getByLabel('Bill total', { exact: true }).fill('1,00,120.75')
  await page.getByLabel('Total receipts', { exact: true }).fill('20000.50')
  await page.getByLabel('Outstanding amount', { exact: true }).fill('80,120.25')
  await page.getByRole('button', { name: 'Compare totals' }).click()
  await expect(page.locator('.sp-total')).toContainText('₹80,120.25')
  await expect(page.locator('.sp-total')).toContainText('figures you entered')
  await expect(page.locator('.sp-sources')).toHaveCount(0)
})

test('Unreadable scan opens one correction form without a stale answer', async ({ page }, info) => {
  test.skip(
    info.project.name !== 'desktop' || process.env.CLAIMDESK_RECORDS_TEST !== '1',
    'Desktop records launcher',
  )
  await page.goto('/#bill')
  const python = process.platform === 'win32' ? '../.venv/Scripts/python.exe' : '../.venv/bin/python'
  const buffer = execFileSync(python, [
    '-c',
    "from PIL import Image,ImageDraw;import sys;im=Image.new('RGB',(610,430),'white');ImageDraw.Draw(im).text((110,100),'BILL SUMMARY',fill='black',font_size=30);im.save(sys.stdout.buffer,'PNG')",
  ])
  await page
    .getByLabel('Document for review')
    .setInputFiles({ name: 'summary.png', mimeType: 'image/png', buffer })
  await page.getByRole('button', { name: 'Check my bill', exact: true }).click()
  await expect(page.getByText('We couldn’t read the amounts clearly.')).toBeVisible({ timeout: 12000 })
  await expect(page.getByLabel('Bill total', { exact: true })).toHaveValue('')
  await expect(page.locator('.sp-total')).toHaveCount(0)
  await expect(page.getByAltText('Your bill')).toBeVisible()
  await page.getByRole('button', { name: 'Upload a bill', exact: true }).click()
  await expect(page.getByRole('button', { name: 'Check my bill', exact: true })).toBeVisible()
})
