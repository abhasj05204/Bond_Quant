const { test, expect } = require('@playwright/test');

test('pricing workstation uses the real API and invalidates obsolete results', async ({ page }) => {
  await page.goto('http://localhost:3000/pricing');
  await expect(page.getByRole('status')).toContainText('API online');
  await page.getByRole('button', { name: 'Calculate bond price' }).click();
  await expect(page.getByText('Calculated', { exact: true })).toBeVisible();
  await expect(page.getByText('10 remaining payments')).toBeVisible();
  const response = await page.request.post('http://localhost:8000/v1/price', {
    data: { request: require('../lib/samples.json').fixed_rate },
  });
  expect(response.ok()).toBeTruthy();
  const price = await response.json();
  await expect(page.locator('.metric').first().locator('strong')).toHaveAttribute(
    'title', price.clean_price.split('.').map((part, i) => i === 0 ? part.replace(/\B(?=(\d{3})+(?!\d))/g, ',') : part).join('.'));
  const [download] = await Promise.all([
    page.waitForEvent('download'), page.getByRole('button', { name: 'Export CSV' }).click(),
  ]);
  expect(download.suggestedFilename()).toBe('cashflows.csv');
  await page.getByRole('button', { name: 'Zero coupon', exact: true }).click();
  await expect(page.getByText('No valuation yet')).toBeVisible();
  await page.getByRole('button', { name: 'Calculate bond price' }).click();
  await expect(page.getByText('1 remaining payments')).toBeVisible();
  await page.getByLabel('Face value').fill('-1');
  await page.getByRole('button', { name: 'Calculate bond price' }).click();
  await expect(page.getByRole('alert').filter({ hasText: 'Valuation failed' })).toContainText('face_value');
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBeTruthy();
});
