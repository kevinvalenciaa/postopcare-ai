import { expect, Page, test } from '@playwright/test';
import testResults from '../src/data/testResults.json';
import { DEVICES } from './accessibility';
import { expectGoodPage } from './clinic';
import { pressTabTo } from './keyboard';

const ADDRESS = '/how-we-tested';
const { blind, realGuides, drafts } = testResults;

const section = (page: Page, name: string) => page.getByRole('region', { name, exact: true });

test('The start page leads there with the keyboard', async ({ page }) => {
  await page.goto('/');
  await pressTabTo(page, page.getByRole('link', { name: 'How we tested the check' }));
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL(ADDRESS);
  await expect(page.getByRole('heading', { level: 1, name: 'How we tested' })).toBeVisible();
});

test.describe('How we tested', () => {
  test.beforeEach(({ page }) => page.goto(ADDRESS));

  test('starts with what nobody has tested', async ({ page }) => {
    await expect(page.getByRole('heading', { level: 2 }).first()).toHaveText(
      'What nobody has tested yet'
    );
  });

  test('says how many planted mistakes were found, and whether that is enough', async ({
    page,
  }) => {
    const test = section(page, 'Does the check find mistakes?');
    await expect(test).toContainText(`${blind.caught} of ${blind.mistakes}`);
    await expect(test).toContainText(/It (misses|reaches) our goal of 95%/);
  });

  test('shows every planted mistake that was missed, word for word', async ({ page }) => {
    const missed = blind.missed.flatMap(({ lines }) => lines.map((line) => `“${line}”`));
    const quotes = section(page, 'Does the check find mistakes?').getByRole('blockquote');
    await expect(quotes).toHaveText(missed);
  });

  test('shows each false alarm of the AI', async ({ page }) => {
    const alarms = section(page, 'How often is the check wrong?');
    for (const { says } of realGuides.eachFalseAlarm.byAi) {
      await expect(alarms.getByText(`The check said: ${says}`)).toBeVisible();
    }
  });

  test('shows each drafted line that differs from its passage', async ({ page }) => {
    const lines = section(page, 'Do drafts say what their sources say?').getByRole('listitem');
    await expect(lines).toHaveCount(drafts.different.length);
  });

  test('opens a longer list with the keyboard', async ({ page }) => {
    const alarm = page.getByText(realGuides.eachFalseAlarm.byRules[0].says);
    await expect(alarm).toBeHidden();
    await pressTabTo(page, page.locator('summary', { hasText: 'The rules’ false alarms' }));
    await page.keyboard.press('Enter');
    await expect(alarm).toBeVisible();
  });
});

for (const [device, viewport] of Object.entries(DEVICES)) {
  test.describe(`On a ${device}`, () => {
    test.use({ viewport });

    test('the page with every list open is accessible', async ({ page }) => {
      await page.goto(ADDRESS);
      for (const summary of await page.locator('summary').all()) await summary.click();
      await expectGoodPage(page);
    });
  });
}
