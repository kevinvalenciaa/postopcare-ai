import { readFileSync } from 'node:fs';
import { expect, Page, test } from '@playwright/test';
import { DEVICES, expectNoViolations } from './accessibility';

const GUIDES_API = '**/api/guides';
const OPTIONS_API = '**/api/guides/options';
const REVIEW_PAGE = /\/guides\/\w{12}\/review$/;
const BANNER = 'Demo clinic. Not for real patients.';
const KNEE_SHEET = readFileSync(
  'src/backend/tests/fixtures/sheets/knee_replacement_bullets.txt',
  'utf8'
);
const KNEE_SOURCES = 'We compare your sheet with sources on knee replacement from: NHS website';
const SHORT_SHEET = 'Do not:\n• lift more than 10 lb\n• drive for 2 weeks';

interface Sheet {
  surgery?: string;
  otherSurgery?: string;
  text?: string;
}

async function fillIn(page: Page, { surgery, otherSurgery, text = SHORT_SHEET }: Sheet = {}) {
  await page.goto('/');
  if (otherSurgery) {
    await page.getByRole('radio', { name: 'Another surgery' }).check();
    await page.getByLabel('Name of the surgery').fill(otherSurgery);
  } else {
    await page.getByRole('radio', { name: surgery ?? 'Knee replacement' }).check();
  }
  await sheetField(page).fill(text);
}

async function check(page: Page) {
  await page.getByRole('button', { name: 'Check this sheet' }).click();
}

async function openSample(page: Page) {
  await page.goto('/');
  await page.getByRole('button', { name: 'Try the sample sheet' }).click();
  await expect(page).toHaveURL(REVIEW_PAGE);
}

async function failOnce(page: Page, reason: string) {
  await page.route(
    GUIDES_API,
    (route) => route.fulfill({ status: 502, json: { detail: reason } }),
    { times: 1 }
  );
}

async function turnPastingOff(page: Page) {
  await page.route(OPTIONS_API, (route) =>
    route.fulfill({ json: { canPaste: false, surgeries: [], maxSheetLength: 12_000 } })
  );
}

function sheetField(page: Page) {
  return page.getByLabel('Recovery sheet');
}

function alert(page: Page, title: string) {
  return page.getByRole('alert').filter({ hasText: title });
}

function problemCards(page: Page) {
  return page.getByRole('article');
}

function sheetLines(page: Page) {
  return page.getByRole('region', { name: 'Your sheet, line by line' }).getByRole('listitem');
}

const detailsWarning = (page: Page) => alert(page, 'Is any of this about a patient?');
const failure = (page: Page) => alert(page, 'We couldn’t check your sheet');

test.describe('The sample sheet', () => {
  test('shows its four problems', async ({ page }) => {
    await openSample(page);
    await expect(page.getByRole('heading', { name: '4 problems to settle' })).toBeVisible();
    await expect(problemCards(page).getByRole('heading', { level: 3 })).toHaveText([
      'No line says to call the clinic for bleeding.',
      '2 lines give different times for getting the cuts wet: “24 hours” and “2 days”.',
      '“No heavy lifting.” doesn’t say how many pounds or when the limit ends.',
      'No source we loaded sets a limit on this: “Avoid stairs for 2 days.”',
    ]);
  });

  test('works without an OpenAI key', async ({ page }) => {
    await turnPastingOff(page);
    await openSample(page);
    await expect(problemCards(page)).toHaveCount(4);
  });

  test('can be opened with the keyboard', async ({ page }) => {
    await page.goto('/');
    await page.getByRole('button', { name: 'Try the sample sheet' }).focus();
    await page.keyboard.press('Enter');
    await expect(page).toHaveURL(REVIEW_PAGE);
  });

  test('can be tried again after a failure', async ({ page }) => {
    await page.route('**/api/guides/sample', (route) => route.abort(), { times: 1 });
    await page.goto('/');
    await page.getByRole('button', { name: 'Try the sample sheet' }).click();
    await expect(alert(page, 'We couldn’t open the sample')).toBeFocused();
    await page.getByRole('button', { name: 'Try again' }).click();
    await expect(page).toHaveURL(REVIEW_PAGE);
  });
});

test.describe('A pasted sheet', () => {
  test('is shown line by line, with what stayed out', async ({ page }) => {
    await fillIn(page, { surgery: 'Knee replacement', text: KNEE_SHEET });
    await check(page);
    await expect(page.getByRole('heading', { level: 1, name: 'Knee replacement' })).toBeVisible();
    await expect(sheetLines(page).filter({ hasText: 'Do not: lift more than 10 lb' })).toHaveCount(1);
    await page.reload();
    await expect(page.getByRole('region', { name: 'Left out of the guide' })).toContainText(
      'LAKESHORE ORTHOPEDICS'
    );
  });

  test('can be about a surgery without published sources', async ({ page }) => {
    await fillIn(page, { otherSurgery: 'Tonsil removal' });
    await check(page);
    await expect(page.getByRole('heading', { level: 1, name: 'Tonsil removal' })).toBeVisible();
    await expect(page.getByText('We have no published source for this surgery')).toBeVisible();
  });

  test('is not sent without a surgery', async ({ page }) => {
    await page.goto('/');
    await sheetField(page).fill(SHORT_SHEET);
    await check(page);
    await expect(page.getByRole('radio').first()).toBeFocused();
    await expect(page).toHaveURL('/');
  });

  test('that is too long says by how much, and keeps every word', async ({ page }) => {
    const tooLong = 'word '.repeat(2_500);
    await fillIn(page, { text: tooLong });
    await expect(page.getByText('Too long by 500 characters.')).toBeVisible();
    await check(page);
    await expect(page).toHaveURL('/');
    await expect(sheetField(page)).toHaveValue(tooLong);
  });

  test('says before it is sent which sources it is compared with', async ({ page }) => {
    await fillIn(page, { surgery: 'Knee replacement' });
    await expect(page.getByText(KNEE_SOURCES)).toBeVisible();
    await page.getByRole('radio', { name: 'Another surgery' }).check();
    await expect(page.getByText(KNEE_SOURCES)).toBeHidden();
    for (const name of ['Tonsil removal', 'Right', 'Total knee replacement (revision)']) {
      await page.getByLabel('Name of the surgery').fill(name);
      await expect(page.getByText('We have no published source under this name')).toBeVisible();
    }
  });

  for (const name of [
    'Total knee replacement',
    ' tkr ',
    'Right total knee replacement',
    'Total knee replacement (TKR)',
    'Both knee replacements',
  ]) {
    test(`finds the published sources for “${name}”`, async ({ page }) => {
      await fillIn(page, { otherSurgery: name });
      await expect(page.getByText(KNEE_SOURCES)).toBeVisible();
      await check(page);
      await expect(page.getByRole('heading', { level: 1, name: name.trim() })).toBeVisible();
      await expect(page.getByText('We compared your sheet with sources on knee')).toBeVisible();
      await expect(page.getByText('We have no published source')).toHaveCount(0);
    });
  }

  for (const phone of ['-', '0', '()', '+', 'ext 5', '555-010 ext. 1234']) {
    test(`is not sent with “${phone}” as a phone number`, async ({ page }) => {
      await fillIn(page);
      await page.getByLabel('Daytime phone').fill(phone);
      await check(page);
      await expect(page.getByLabel('Daytime phone')).toBeFocused();
      await expect(page).toHaveURL('/');
    });
  }

  test('is sent with a phone number that has an extension', async ({ page }) => {
    await fillIn(page);
    await page.getByLabel('Daytime phone').fill('(402) 555-0136 ext. 12');
    await check(page);
    await expect(page.getByText('(402) 555-0136 ext. 12')).toBeVisible();
  });

  test('says what a phone number needs', async ({ page }) => {
    await page.goto('/');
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
});

test('without an OpenAI key, the page says why pasting is off', async ({ page }) => {
  await turnPastingOff(page);
  await page.goto('/');
  await expect(page.getByText('Pasting is off, because this app has no OpenAI key.')).toBeVisible();
  await expect(sheetField(page)).toHaveCount(0);
});

test.describe('The results page', () => {
  test('says that it is a draft, and offers no way to give it to a patient', async ({ page }) => {
    await openSample(page);
    await expect(page.getByText('This is a draft. No patient can open it.')).toBeVisible();
    await expect(page.getByRole('button', { name: /share|copy|print/i })).toHaveCount(0);
    await expect(page.locator('main a[href*="/h/"], main img')).toHaveCount(0);
  });

  test('shows what to give, and what the sources say', async ({ page }) => {
    await openSample(page);
    const lifting = problemCards(page).filter({ hasText: 'No heavy lifting.' });
    await expect(lifting).toContainText('the most the patient may lift, in pounds');
    await expect(lifting).toContainText(
      '“Do NOT lift anything heavy that would cause you to strain.”'
    );
    await expect(lifting).toContainText('Agency for Healthcare Research and Quality (AHRQ)');
  });

  test('adds no days to a line that gives its time in hours', async ({ page }) => {
    await openSample(page);
    const shower = sheetLines(page).filter({ hasText: 'You may shower after 24 hours.' });
    await expect(shower).toBeVisible();
    await expect(shower).not.toContainText('after surgery');
  });

  test('links a problem to its line, and back', async ({ page }) => {
    await openSample(page);
    await page.getByRole('link', { name: 'Line 2', exact: true }).focus();
    await page.keyboard.press('Enter');
    await expect(page.locator('#line-2')).toBeFocused();
    await page.locator('#line-2').getByRole('link', { name: 'Problem 3' }).focus();
    await page.keyboard.press('Enter');
    await expect(page.locator('#problem-3')).toBeFocused();
  });

  test('explains an address that has no guide', async ({ page }) => {
    await page.goto('/guides/no-such-guide/review');
    await expect(page.getByRole('heading', { name: 'We can’t find this guide' })).toBeVisible();
  });
});

for (const [device, viewport] of Object.entries(DEVICES)) {
  test.describe(`On a ${device}`, () => {
    test.use({ viewport });

    async function expectGoodPage(page: Page) {
      await expect(page.getByText(BANNER)).toBeVisible();
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth - document.documentElement.clientWidth
      );
      expect(overflow).toBe(0);
      await expectNoViolations(page);
    }

    test('the start screen is accessible', async ({ page }) => {
      await fillIn(page, { otherSurgery: 'Tonsil removal' });
      await expectGoodPage(page);
    });

    test('the start screen without a key is accessible', async ({ page }) => {
      await turnPastingOff(page);
      await page.goto('/');
      await expect(page.getByText('Pasting is off')).toBeVisible();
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

    test('the results are accessible', async ({ page }) => {
      await openSample(page);
      await page.getByText('more passage').first().click();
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
