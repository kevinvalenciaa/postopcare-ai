import { expect, test } from '@playwright/test';
import { expectNoViolations } from './accessibility';

const PAGE = '<html lang="en"><head></head><body><main><h1>Your guide</h1></main></body></html>';

test('a title that is missing for a moment is no violation', async ({ page }) => {
  await page.setContent(PAGE);
  await page.evaluate(() => {
    setTimeout(() => (document.title = 'Your guide'), 1_000);
  });
  await expectNoViolations(page);
});

test('a title that stays missing is a violation', async ({ page }) => {
  await page.setContent(PAGE);
  await expect(expectNoViolations(page)).rejects.toThrow('document-title');
});
