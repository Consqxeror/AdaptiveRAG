import { test, expect } from '@playwright/test';
test('foundation handles unavailable backend and navigates', async ({page}) => {
  // Controlled browser fixture tests error presentation, not actual backend availability.
  await page.route('**/api/v1/health/ready', route => route.fulfill({status:503, body:'unavailable'}));
  await page.goto('/#/foundation');
  await expect(page.getByRole('heading', {name:'Runtime readiness'})).toBeVisible();
  await expect(page.getByRole('alert')).toBeVisible();
  if (await page.getByRole('button',{name:'Menu'}).isVisible()) await page.getByRole('button',{name:'Menu'}).click();
  await page.getByRole('link',{name:'Stack',exact:true}).click();
  await expect(page.getByRole('heading',{name:'Built to evolve.'})).toBeVisible();
  await page.getByLabel('Appearance').selectOption('light');
  await expect(page.locator('html')).toHaveAttribute('data-theme','light');
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-theme','light');
});

test('design gallery and session gate', async ({page}) => {
  await page.route('**/api/v1/auth/me', route => route.fulfill({status:401,contentType:'application/json',body:'{"detail":"Sign in required"}'}));
  await page.goto('/#/design');
  await page.getByRole('button',{name:'Open example dialog'}).click();
  await expect(page.getByRole('dialog',{name:'Component preview'})).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).not.toBeVisible();
  await page.goto('/#/workspace');
  await expect(page.getByRole('heading',{name:'Sign in required'})).toBeVisible();
});
