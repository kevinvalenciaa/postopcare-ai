import { readFileSync } from 'node:fs';
import { expect, Page, test } from '@playwright/test';
import { DEVICES } from './accessibility';
import {
  alert,
  answer,
  check,
  expectGoodPage,
  fillIn,
  GUIDES_API,
  REVIEW_PAGE,
  search,
  sheetField,
  sheetLines,
  SHORT_SHEET,
  turnModelOff,
} from './clinic';

const KNEE_SHEET = readFileSync(
  'src/backend/tests/fixtures/sheets/knee_replacement_bullets.txt',
  'utf8'
);

async function failOnce(page: Page, reason: string) {
  await page.route(
    GUIDES_API,
    (route) => route.fulfill({ status: 502, json: { detail: reason } }),
    { times: 1 }
  );
}

const SOUP_RECIPE = readFileSync('src/backend/tests/fixtures/soup_recipe.txt', 'utf8');
const SOURCE_PAGE = '/guides/new?surgery=knee-replacement';

const noSheetWarning = (page: Page) => alert(page, 'This doesn’t look like a recovery sheet');
const detailsWarning = (page: Page) => alert(page, 'Is any of this about a patient?');
const failure = (page: Page) => alert(page, 'We couldn’t check your sheet');

test.describe('A pasted sheet', () => {
  test('is shown line by line, with what stayed out', async ({ page }) => {
    await fillIn(page, { text: KNEE_SHEET });
    await check(page);
    await expect(page.getByRole('heading', { level: 1, name: 'Knee replacement' })).toBeVisible();
    await expect(sheetLines(page).filter({ hasText: 'Do not: lift more than 10 lb' })).toHaveCount(1);
    await page.reload();
    await expect(page.getByRole('region', { name: 'Left out of the guide' })).toContainText(
      'LAKESHORE ORTHOPEDICS'
    );
  });

  test('can be about a surgery without published sources', async ({ page }) => {
    await fillIn(page, { surgery: 'tonsil-removal' });
    await expect(page.getByText('we have no published source on this surgery')).toBeVisible();
    await check(page);
    await expect(page.getByRole('heading', { level: 1, name: 'Tonsil removal' })).toBeVisible();
    await expect(page.getByText('We have no published source for this surgery')).toBeVisible();
  });

  test('that is too long says by how much, and keeps every word', async ({ page }) => {
    const tooLong = 'word '.repeat(2_500);
    await fillIn(page, { text: tooLong });
    await expect(page.getByText('Too long by 500 characters.')).toBeVisible();
    await check(page);
    await expect(page).toHaveURL(SOURCE_PAGE);
    await expect(sheetField(page)).toHaveValue(tooLong);
  });

  test('says before it is sent which pages it is compared with', async ({ page }) => {
    await fillIn(page);
    const pages = page.getByRole('region', { name: 'We’ll compare your sheet with' });
    await expect(pages.getByRole('link', { name: 'Recovering from a knee replacement' })).toBeVisible();
    await expect(pages).toContainText('ibuprofen 200 mg caplets');
  });

  for (const name of [
    ' Total knee replacement ',
    'Right total knee replacement',
    'Total knee replacement (TKR)',
    'Total knee replacment',
  ]) {
    test(`can carry the clinic’s own name, such as “${name}”`, async ({ page }) => {
      await page.goto('/');
      await search(page, name);
      await answer(page).getByRole('link', { name: 'Start your own guide' }).click();
      await page.getByRole('checkbox', { name: `Call it “${name.trim()}” on the guide` }).check();
      await sheetField(page).fill(SHORT_SHEET);
      await check(page);
      await expect(page.getByRole('heading', { level: 1, name: name.trim() })).toBeVisible();
      await expect(page.getByText('We compared your sheet with sources on knee')).toBeVisible();
      await expect(page.getByText('We have no published source')).toHaveCount(0);
    });
  }

  test('has the name on the list if the clinic typed a short form', async ({ page }) => {
    await page.goto('/');
    await search(page, 'tkr');
    await answer(page).getByRole('link', { name: 'Start your own guide' }).click();
    await sheetField(page).fill(SHORT_SHEET);
    await expect(page.getByRole('checkbox')).toHaveCount(0);
    await check(page);
    await expect(page.getByRole('heading', { level: 1, name: 'Knee replacement' })).toBeVisible();
  });

  for (const phone of ['-', '0', '()', '+', 'ext 5', '555-010 ext. 1234']) {
    test(`is not sent with “${phone}” as a phone number`, async ({ page }) => {
      await fillIn(page);
      await page.getByLabel('Daytime phone').fill(phone);
      await check(page);
      await expect(page.getByLabel('Daytime phone')).toBeFocused();
      await expect(page).toHaveURL(SOURCE_PAGE);
    });
  }

  test('is sent with a phone number that has an extension', async ({ page }) => {
    await fillIn(page);
    await page.getByLabel('Daytime phone').fill('(402) 555-0136 ext. 12');
    await check(page);
    await expect(page.getByText('(402) 555-0136 ext. 12')).toBeVisible();
  });

  test('says what a phone number needs', async ({ page }) => {
    await fillIn(page);
    await expect(page.getByLabel('Daytime phone')).toHaveAccessibleDescription(
      /at least 7 digits, not counting an extension/
    );
  });
});

test.describe('Details that could identify a patient', () => {
  const REVISED = `${SHORT_SHEET}\nRevised March 2026`;

  test('are shown, and nothing opens until they are confirmed', async ({ page }) => {
    await fillIn(page, { text: REVISED });
    await check(page);
    await expect(detailsWarning(page)).toBeFocused();
    await expect(detailsWarning(page)).toContainText('Revised March 2026');
    await page.getByRole('button', { name: 'None of this is about a patient' }).click();
    await expect(page).toHaveURL(REVIEW_PAGE);
  });

  test('can be taken out of the text', async ({ page }) => {
    await fillIn(page, { text: `Patient name: Jane Roe\n${SHORT_SHEET}` });
    await check(page);
    await expect(detailsWarning(page)).toContainText('Patient name: Jane Roe');
    await sheetField(page).fill(SHORT_SHEET);
    await check(page);
    await expect(page).toHaveURL(REVIEW_PAGE);
  });

  test('that are added after a confirmation are shown too', async ({ page }) => {
    await fillIn(page, { text: REVISED });
    await check(page);
    await expect(detailsWarning(page)).toBeVisible();
    await sheetField(page).fill(`${REVISED}\nMRN: 12345678`);
    await page.getByRole('button', { name: 'None of this is about a patient' }).click();
    await expect(detailsWarning(page)).toContainText('MRN: 12345678');
    await expect(detailsWarning(page)).not.toContainText('Revised March 2026');
  });
});

test.describe('A text that is no recovery sheet', () => {
  test('is said so before the review, and can be used anyway', async ({ page }) => {
    await fillIn(page, { text: SOUP_RECIPE });
    await check(page);
    await expect(noSheetWarning(page)).toBeFocused();
    await expect(noSheetWarning(page)).toContainText('Nothing was saved.');
    await expect(sheetField(page)).toHaveValue(SOUP_RECIPE);
    await page.getByRole('button', { name: 'Use it anyway' }).click();
    await expect(page).toHaveURL(REVIEW_PAGE);
  });

  test('can be replaced with the right one', async ({ page }) => {
    await fillIn(page, { text: SOUP_RECIPE });
    await check(page);
    await expect(noSheetWarning(page)).toBeVisible();
    await sheetField(page).fill(SHORT_SHEET);
    await check(page);
    await expect(page).toHaveURL(REVIEW_PAGE);
  });
});

test.describe('A failure', () => {
  test('is explained, keeps the text and can be tried again', async ({ page }) => {
    await failOnce(page, 'The AI model refused to sort this sheet.');
    await fillIn(page);
    await check(page);
    await expect(failure(page)).toBeFocused();
    await expect(failure(page)).toContainText('The AI model refused to sort this sheet.');
    await expect(sheetField(page)).toHaveValue(SHORT_SHEET);
    await page.getByRole('button', { name: 'Try again' }).click();
    await expect(page).toHaveURL(REVIEW_PAGE);
  });

  test('of the server itself is explained too', async ({ page }) => {
    await page.route(GUIDES_API, (route) => route.abort());
    await fillIn(page);
    await check(page);
    await expect(failure(page)).toContainText('The app’s server didn’t answer.');
    await expect(sheetField(page)).toHaveValue(SHORT_SHEET);
  });

  test('of a text that would keep the app busy can’t be tried again as it is', async ({ page }) => {
    await fillIn(page, { text: `Walk${' \t'.repeat(4_000)}a little.` });
    await check(page);
    await expect(failure(page)).toContainText('goes on too long without a period');
    await expect(page.getByRole('button', { name: 'Try again' })).toHaveCount(0);
  });
});

test('without an OpenAI key, the page says why nothing can be started', async ({ page }) => {
  await turnModelOff(page);
  await page.goto('/guides/new?surgery=knee-replacement');
  await expect(page.getByRole('note')).toContainText('Drafting and pasting are off');
  await expect(sheetField(page)).toHaveCount(0);
});

for (const [device, viewport] of Object.entries(DEVICES)) {
  test.describe(`On a ${device}`, () => {
    test.use({ viewport });

    test('the page is accessible', async ({ page }) => {
      await fillIn(page, { surgery: 'tonsil-removal' });
      await expectGoodPage(page);
    });

    test('the page without a key is accessible', async ({ page }) => {
      await turnModelOff(page);
      await page.goto('/guides/new?surgery=knee-replacement');
      await expect(page.getByRole('note')).toBeVisible();
      await expectGoodPage(page);
    });

    test('the warning about another text is accessible', async ({ page }) => {
      await fillIn(page, { text: SOUP_RECIPE });
      await check(page);
      await expect(noSheetWarning(page)).toBeVisible();
      await expectGoodPage(page);
    });

    test('the warning about details is accessible', async ({ page }) => {
      await fillIn(page, { text: `MRN: 12345678\n${SHORT_SHEET}` });
      await check(page);
      await expect(detailsWarning(page)).toBeVisible();
      await expectGoodPage(page);
    });

    test('a failure is accessible', async ({ page }) => {
      await failOnce(page, 'The AI model refused to sort this sheet.');
      await fillIn(page);
      await check(page);
      await expect(failure(page)).toBeVisible();
      await expectGoodPage(page);
    });

    test('the results of a long sheet are accessible', async ({ page }) => {
      await fillIn(page, { text: KNEE_SHEET });
      await check(page);
      await expect(page).toHaveURL(REVIEW_PAGE);
      await expectGoodPage(page);
    });

    test('an address without a guide is accessible', async ({ page }) => {
      await page.goto('/guides/no-such-guide/review');
      await expectGoodPage(page);
    });
  });
}
