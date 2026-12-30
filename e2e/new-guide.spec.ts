import { expect, Page, test } from '@playwright/test';
import { DEVICES } from './accessibility';
import {
  alert,
  check,
  expectGoodPage,
  fillIn,
  REVIEW_PAGE,
  search,
  searchBox,
  sheetField,
  SHORT_SHEET,
} from './clinic';

const DRAFTS_API = '**/api/guides/drafts';
const GALLBLADDER_PAGE = '/guides/new?surgery=keyhole-gallbladder-removal';

const pages = (page: Page) => page.getByRole('region', { name: 'We’ll draft from these pages' });
const draftButton = (page: Page) => page.getByRole('button', { name: 'Draft and check' });
const confirmed = (page: Page, name: string) =>
  page.getByRole('heading', { level: 1, name: `New guide: ${name}`, exact: true });

async function choosePublished(page: Page) {
  await page.goto(GALLBLADDER_PAGE);
  await page.getByRole('radio', { name: 'Published sources' }).check();
}

test.describe('Published sources', () => {
  test('list every page before anything is written', async ({ page }) => {
    await choosePublished(page);
    await expect(pages(page).getByRole('listitem')).toHaveCount(6);
    const recovery = pages(page).getByRole('listitem').first();
    await expect(recovery).toContainText('NHS website. Reviewed July 3, 2025.');
    await expect(recovery).toContainText('Open Government Licence v3.0');
    await expect(
      recovery.getByRole('link', { name: 'Recovering from gallbladder removal' })
    ).toHaveAttribute(
      'href',
      'https://www.nhs.uk/tests-and-treatments/gallbladder-removal/recovery/'
    );
    await expect(pages(page)).not.toContainText('ibuprofen');
  });

  test('mark a page that is past its review date', async ({ page }) => {
    await choosePublished(page);
    const laparoscopy = pages(page).getByRole('listitem').filter({ hasText: 'Laparoscopy' });
    await expect(laparoscopy).toContainText('Past its review date');
  });

  test('say that limits stay blank for the surgeon', async ({ page }) => {
    await choosePublished(page);
    await expect(
      page.getByText('Limits such as lifting and driving stay blank for the surgeon.')
    ).toBeVisible();
  });

  test('are not offered where there are none', async ({ page }) => {
    await fillIn(page, { surgery: 'carpal-tunnel-release' });
    await expect(page.getByRole('radio')).toHaveCount(0);
  });

  test('give a draft with the clinic’s phone numbers', async ({ page }) => {
    await choosePublished(page);
    await page.getByLabel('Daytime phone').fill('402-555-0136');
    await page.getByLabel('After-hours phone').fill('402-555-0137');
    await draftButton(page).click();
    await expect(page).toHaveURL(REVIEW_PAGE);
    await expect(page.getByText('402-555-0136')).toBeVisible();
    await expect(page.getByText('402-555-0137')).toBeVisible();
  });
});

test.describe('While a guide is made', () => {
  test('the page says what is done and how long it takes', async ({ page }) => {
    await page.route(DRAFTS_API, () => {}); // never answers
    await choosePublished(page);
    await draftButton(page).click();
    await expect(page.getByRole('status')).toHaveText(
      'Drafting lines from the pages, then checking them with AI. This usually takes about 20 seconds.'
    );
    await expect(draftButton(page)).toBeDisabled();
  });

  test('someone who leaves isn’t called back, and finds the guide in the list', async ({
    page,
  }) => {
    let answer = () => {};
    const isAnswered = new Promise<void>((resolve) => (answer = resolve));
    await page.route(DRAFTS_API, async (route) => {
      await isAnswered;
      await route.continue();
    });
    await choosePublished(page);
    await draftButton(page).click();
    await page.getByRole('link', { name: 'PostopCare' }).click();
    await expect(searchBox(page)).toBeVisible();
    answer();
    await expect(page.getByRole('region', { name: 'Guides made on' })).toContainText(
      'Laparoscopic gallbladder removal'
    );
    await expect(page).toHaveURL('/');
  });

  test('a failure says why, keeps what was typed and can be tried again', async ({ page }) => {
    const reason = 'The AI model took too long, so we stopped.';
    await page.route(
      DRAFTS_API,
      (route) => route.fulfill({ status: 504, json: { detail: reason } }),
      { times: 1 }
    );
    await choosePublished(page);
    await page.getByLabel('Daytime phone').fill('402-555-0136');
    await draftButton(page).click();
    const failure = alert(page, 'We couldn’t draft this guide');
    await expect(failure).toBeFocused();
    await expect(failure).toContainText(reason);
    await expect(page.getByLabel('Daytime phone')).toHaveValue('402-555-0136');
    await page.getByRole('button', { name: 'Try again' }).click();
    await expect(page).toHaveURL(REVIEW_PAGE);
  });

  test('a phone number that looks like a birthday stops it until confirmed', async ({ page }) => {
    await choosePublished(page);
    await page.getByLabel('Daytime phone').fill('04-12-1960');
    await draftButton(page).click();
    await expect(alert(page, 'Is any of this about a patient?')).toContainText('04-12-1960');
    await page.getByRole('button', { name: 'None of this is about a patient' }).click();
    await expect(page).toHaveURL(REVIEW_PAGE);
  });
});

test.describe('The surgery', () => {
  test('can be changed, and what was typed stays', async ({ page }) => {
    await fillIn(page);
    await page.getByLabel('Daytime phone').fill('402-555-0136');
    await page.getByRole('button', { name: 'Change the surgery' }).click();
    await expect(searchBox(page)).toBeFocused();
    await search(page, 'carpal tunnel release');
    await page.getByRole('button', { name: 'Choose this surgery' }).click();
    await expect(confirmed(page, 'Carpal tunnel release')).toBeFocused();
    await expect(sheetField(page)).toHaveValue(SHORT_SHEET);
    await expect(page.getByLabel('Daytime phone')).toHaveValue('402-555-0136');
    await check(page);
    await expect(
      page.getByRole('heading', { level: 1, name: 'Carpal tunnel release' })
    ).toBeVisible();
  });

  test('can be changed to a name that isn’t on the list', async ({ page }) => {
    await fillIn(page);
    await page.getByRole('button', { name: 'Change the surgery' }).click();
    await search(page, 'Hip resurfacing');
    await page.getByRole('button', { name: 'Go on with this name' }).click();
    await expect(confirmed(page, 'Hip resurfacing')).toBeFocused();
    await expect(sheetField(page)).toHaveValue(SHORT_SHEET);
    await page.reload();
    await expect(confirmed(page, 'Hip resurfacing')).toBeVisible();
  });

  test('can be kept after all', async ({ page }) => {
    await fillIn(page);
    await page.getByRole('button', { name: 'Change the surgery' }).click();
    await page.getByRole('button', { name: 'Keep Knee replacement' }).click();
    await expect(confirmed(page, 'Knee replacement')).toBeFocused();
    await expect(sheetField(page)).toHaveValue(SHORT_SHEET);
  });

  test('is asked for if the address has none that is on the list', async ({ page }) => {
    for (const address of ['/guides/new', '/guides/new?surgery=whipple']) {
      await page.goto(address);
      await expect(searchBox(page)).toBeVisible();
      await expect(sheetField(page)).toHaveCount(0);
    }
  });
});

test('a page that can’t be loaded can be tried again', async ({ page }) => {
  await page.route('**/api/guides/options', (route) => route.abort(), { times: 1 });
  await page.goto(GALLBLADDER_PAGE);
  await expect(alert(page, 'We can’t show this page right now')).toBeVisible();
  await page.getByRole('button', { name: 'Try again' }).click();
  await expect(confirmed(page, 'Laparoscopic gallbladder removal')).toBeVisible();
});

for (const [device, viewport] of Object.entries(DEVICES)) {
  test.describe(`On a ${device}`, () => {
    test.use({ viewport });

    test('both sources are accessible', async ({ page }) => {
      await page.goto(GALLBLADDER_PAGE);
      await expect(sheetField(page)).toBeVisible();
      await expectGoodPage(page);
      await page.getByRole('radio', { name: 'Published sources' }).check();
      await expectGoodPage(page);
    });

    test('the page is accessible while a guide is made, and after a failure', async ({ page }) => {
      let fail = () => {};
      const hasFailed = new Promise<void>((resolve) => (fail = resolve));
      await page.route(DRAFTS_API, async (route) => {
        await hasFailed;
        await route.abort();
      });
      await choosePublished(page);
      await draftButton(page).click();
      await expect(page.getByRole('status')).toContainText('about 20 seconds');
      await expectGoodPage(page);
      fail();
      await expect(alert(page, 'We couldn’t draft this guide')).toBeVisible();
      await expectGoodPage(page);
    });

    test('changing the surgery is accessible', async ({ page }) => {
      await page.goto(GALLBLADDER_PAGE);
      await page.getByRole('button', { name: 'Change the surgery' }).click();
      await search(page, 'hernia repair');
      await expectGoodPage(page);
    });
  });
}
