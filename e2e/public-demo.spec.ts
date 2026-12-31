import { expect, Page, test } from '@playwright/test';
import { DEVICES } from './accessibility';
import { expectGoodPage, REVIEW_PAGE, sheetField, sheetLines } from './clinic';

const REASON = 'Today’s live AI is used up.';
const LIMIT = {
  reason: REASON,
  examples: [
    { operationName: 'Laparoscopic gallbladder removal', patientSlug: 'gallbladder-demo' },
    { operationName: 'Inguinal hernia repair', patientSlug: 'hernia-demo' },
    { operationName: 'Knee replacement', patientSlug: 'knee-demo' },
  ],
};

const notice = (page: Page) => page.getByRole('region', { name: 'Daily limit' });
const aiCheck = (page: Page) => page.getByRole('region', { name: 'AI check' });

/** As if the public demo had no live guide left. */
async function reachTheLimit(page: Page) {
  await page.route('**/api/guides/options', (route) =>
    route.fulfill({ json: { canAskModel: false, maxSheetLength: 12_000, limit: LIMIT } })
  );
}

/** As if the app were a public demo when it shows a guide after a change. */
async function limitLiveAi(page: Page) {
  await page.route('**/lines', async (route) => {
    const response = await route.fetch();
    await route.fulfill({ response, json: { ...(await response.json()), isLiveAiLimited: true } });
  });
}

async function openSampleAndAddLine(page: Page) {
  await page.goto('/');
  await page.getByRole('button', { name: 'Try the sample sheet' }).click();
  await expect(page).toHaveURL(REVIEW_PAGE);
  await page.getByRole('button', { name: 'Add a line' }).click();
  const form = page.getByRole('form', { name: 'Add a line' });
  await form.getByLabel('What patients will read').fill('Rest for 2 days.');
  await form.getByRole('button', { name: 'Save', exact: true }).click();
  await expect(sheetLines(page).last()).toContainText('Rest for 2 days.');
}

test.describe('Once the daily limit is reached', () => {
  test.beforeEach(({ page }) => reachTheLimit(page));

  test('the start page says so before anyone clicks', async ({ page }) => {
    await page.goto('/');
    await expect(notice(page)).toContainText(REASON);
    await expect(page.getByRole('button', { name: 'Use our own sheet' })).toBeDisabled();
  });

  test('the source page says so instead of asking for a sheet', async ({ page }) => {
    await page.goto('/guides/new?surgery=knee-replacement');
    await expect(notice(page)).toContainText(REASON);
    await expect(sheetField(page)).toHaveCount(0);
  });

  test('the sample still opens', async ({ page }) => {
    await page.goto('/');
    await notice(page).getByRole('button', { name: 'Try the sample sheet' }).click();
    await expect(page).toHaveURL(REVIEW_PAGE);
  });

  for (const { operationName, patientSlug } of LIMIT.examples) {
    test(`the example ${patientSlug} still opens`, async ({ page }) => {
      await page.goto('/');
      await notice(page).getByRole('link', { name: operationName }).click();
      await expect(page).toHaveURL(`/h/${patientSlug}`);
      await expect(page.getByRole('heading', { name: 'After your surgery' })).toBeVisible();
    });
  }

  test('the review page gives the reason instead of a button for the AI check', async ({
    page,
  }) => {
    await limitLiveAi(page);
    await openSampleAndAddLine(page);
    await expect(aiCheck(page)).toContainText(REASON);
    await expect(aiCheck(page).getByRole('button')).toHaveCount(0);
  });
});

test('Below the daily limit, the public demo can check a guide with AI', async ({ page }) => {
  await limitLiveAi(page);
  await openSampleAndAddLine(page);
  await expect(aiCheck(page).getByRole('button', { name: 'Check with AI' })).toBeVisible();
});

for (const [device, viewport] of Object.entries(DEVICES)) {
  test.describe(`On a ${device}`, () => {
    test.use({ viewport });

    test('the pages at the daily limit are accessible', async ({ page }) => {
      await reachTheLimit(page);
      for (const address of ['/', '/guides/new']) {
        await page.goto(address);
        await expect(notice(page)).toBeVisible();
        await expectGoodPage(page);
      }
    });
  });
}
