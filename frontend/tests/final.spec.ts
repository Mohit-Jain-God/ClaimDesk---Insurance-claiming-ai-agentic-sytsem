import { test, expect, type Page } from '@playwright/test'
import { randomUUID } from 'node:crypto'
import { Buffer } from 'node:buffer'

const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
test('empty upload, removal, unsupported question and offline startup', async ({ page }) => {
  await page.goto('/')
  const input = page.locator('input[type=file]')
  await input.setInputFiles({ name: 'empty.pdf', mimeType: 'application/pdf', buffer: Buffer.alloc(0) })
  await expect(page.getByRole('alert')).toContainText('non-empty')
  await input.setInputFiles('public/samples/clinical/scan.pdf')
  await button(page, 'Remove scan.pdf').click()
  await expect(button(page, 'Remove scan.pdf')).toHaveCount(0)
  await page.getByLabel('Your question').fill('Should I take antibiotics?')
  await button(page, 'Start new analysis').click()
  await expect(page.getByText('Review required before release')).toBeVisible()
  await expect(page.locator('.metrics')).toHaveCount(0)
  await page.route('**/health', (route) => route.abort())
  await page.reload()
  await expect(page.getByRole('alert')).toContainText('unavailable')
  await expect(page.locator('.metrics')).toHaveCount(0)
})

test('amount correction preserves adjustments and every Sankey ribbon reconciles', async ({
  page,
  isMobile,
}) => {
  const errors: string[] = []
  page.on('pageerror', (error) => errors.push(error.message))
  page.on('console', (msg) => {
    if (msg.type() === 'error') errors.push(msg.text())
  })
  const key = randomUUID()
  const url = '/api/cases/' + key
  const bill = { gross: 90000000, advance: 20000, adjustment: 10000, nonpayable: 100, excluded: 1 }
  const request = {
    question: 'Estimate my share',
    entries: [{ member_id: 'M103', treatment: 'MRI', bill }],
  }
  expect(
    (await page.request.post(url, { multipart: { request: JSON.stringify(request) } })).status(),
  ).toBe(202)
  await page.goto('/#case/' + key + '/financial')
  await expect(page.locator('.sankey')).toBeVisible({ timeout: 15000 })
  const ribbons = page.locator('.sankey svg g[role=button]')
  await expect(ribbons).toHaveCount(6)
  const heights = await ribbons.evaluateAll((nodes) =>
    nodes.map((node) => Number(node.querySelector('rect')!.getAttribute('height'))),
  )
  const expected = [28000000, 38000000, 23989899, 1, 100, 10000]
  heights.forEach((h, i) => expect(h).toBeCloseTo((190 * expected[i]) / bill.gross, 9))
  const secondary = ribbons.nth(1).locator('rect').first()
  if (isMobile) await secondary.tap()
  else await secondary.hover()
  await expect(page.locator('.tooltip')).toContainText('3,80,000')
  await page.getByText('View flow table').click()
  await expect(page.locator('.sankey tbody tr')).toHaveCount(6)
  await expect(page.locator('.sankey tbody tr').nth(3)).toContainText('₹0.01')
  await page.getByText('View flow table').click()
  await ribbons.first().focus()
  await page.keyboard.press('Enter')
  await expect(page.locator('.tooltip')).toContainText('2,80,000')
  await button(page, 'Percentages').click()
  await expect(ribbons.nth(3)).toHaveAttribute('aria-label', /<0.01%/)
  await button(page, 'Edit details').click()
  await page.getByLabel('Bill total').fill('-1')
  await button(page, 'Recheck analysis').click()
  await expect(page.getByRole('alert')).toBeVisible()
  expect((await (await page.request.get(url)).json()).revision).toBe(0)
  await page.getByLabel('Bill total').fill('900001')
  await button(page, 'Recheck analysis').click()
  await expect
    .poll(async () => (await (await page.request.get(url)).json()).output?.ledgers[0]?.bill)
    .toEqual({ ...bill, gross: 90000100 })
  await button(page, 'Overview').click()
  await button(page, 'Compare scenarios').click()
  await page.getByLabel('Plan to change').selectOption('second')
  await page.getByLabel('Remaining cover').fill('0.01')
  await button(page, 'Calculate comparison').click()
  await expect(page.getByText(/change in your share/i)).toBeVisible()
  await button(page, 'Financial breakdown').click()
  await expect(ribbons.nth(1)).toHaveAttribute('aria-label', /Secondary.*₹0.01/)
  await button(page, 'Restore original').click()
  expect(errors).toEqual([])
})
