import { readFileSync } from 'node:fs';
import { APIRequestContext, expect, Page, Route, test } from '@playwright/test';
import { DEVICES } from './accessibility';
import {
  alert,
  answer,
  check,
  expectGoodPage,
  openSample,
  REVIEW_PAGE,
  search,
  searchBox,
  sheetField,
  SHORT_SHEET,
  turnModelOff,
} from './clinic';
import { gallbladderGuide, publish, publishGuide } from './patient';

const SEARCH_API = '**/api/surgeries/search';
const CARPAL_TUNNEL_SHEET = readFileSync(
  'src/backend/tests/fixtures/sheets/carpal_tunnel_by_day.txt',
  'utf8'
);
// No other test asks for it, and the whole run shares one database.
const APPROVED = { operation_name: 'Ear tube surgery, both ears', surgery_id: 'ear-tubes' };

const step = (page: Page, name: string) => answer(page).getByRole('link', { name });
const announced = (page: Page) => page.getByRole('status');
const list = (page: Page) => page.getByRole('region', { name: 'Guides made on this computer' });

async function publishApproved(request: APIRequestContext) {
  return publish(request, { ...gallbladderGuide, ...APPROVED }, { approved: true });
}

async function keepInBrowser(page: Page, guides: object[]) {
  await page.evaluate(
    (kept) => localStorage.setItem('guides-made-here', JSON.stringify(kept)),
    guides
  );
}

/** As if a surgery with published pages had no example yet. */
async function withoutExamples(page: Page) {
  await page.route(SEARCH_API, async (route) => {
    const found = await (await route.fetch()).json();
    await route.fulfill({ json: { ...found, result: 'can_be_drafted', guide: null } });
  });
}

test.beforeEach(({ page }) => page.goto('/'));

test.describe('An answer', () => {
  test('that a guide is ready opens it, under the clinic’s own name', async ({ page, request }) => {
    await publishApproved(request);
    await search(page, 'ear tubes');
    await expect(answer(page)).toContainText('Ear tube surgery, both ears');
    await expect(answer(page)).toContainText('approved by a clinician');
    await step(page, 'Open the guide').click();
    await expect(page.getByRole('heading', { name: 'After your surgery' })).toBeVisible();
  });

  test('says so if no clinician has reviewed the guide that is ready', async ({ page }) => {
    await search(page, 'tkr');
    await expect(answer(page)).toContainText('Ready');
    await expect(answer(page)).toContainText('No clinician has reviewed it.');
  });

  test('that it can be drafted names the publishers and leads to a draft', async ({ page }) => {
    await withoutExamples(page);
    await search(page, 'lap chole');
    await expect(answer(page)).toContainText('Laparoscopic gallbladder removal');
    await expect(answer(page)).toContainText('NHS website; Agency for Healthcare Research');
    await step(page, 'Start this guide').click();
    await page.getByRole('radio', { name: 'Published sources' }).check();
    await page.getByRole('button', { name: 'Draft and check' }).click();
    await expect(page).toHaveURL(REVIEW_PAGE);
    await expect(page.getByText('Drafted by AI from 6 published pages.')).toBeVisible();
  });

  test('that it needs a sheet leads to one with the surgery filled in', async ({ page }) => {
    await search(page, 'carpal tunnel release');
    await expect(answer(page)).toContainText('no published source with enough recovery advice');
    await step(page, 'Paste your sheet').click();
    await expect(
      page.getByRole('heading', { level: 1, name: 'New guide: Carpal tunnel release' })
    ).toBeVisible();
    await sheetField(page).fill(CARPAL_TUNNEL_SHEET);
    await check(page);
    await expect(
      page.getByRole('heading', { level: 1, name: 'Carpal tunnel release' })
    ).toBeVisible();
    await expect(page.getByRole('region', { name: 'Your sheet, line by line' })).toBeVisible();
  });

  test('that it is no operation leads nowhere', async ({ page }) => {
    await search(page, 'concussion');
    await expect(answer(page)).toContainText('This only covers recovery after surgery.');
    await expect(answer(page).getByRole('link')).toHaveCount(0);
    await expect(answer(page).getByRole('button')).toHaveCount(0);
  });

  test('that asks which one gives the answer for each choice', async ({ page }) => {
    await search(page, 'hernia repair');
    const choices = answer(page).getByRole('group', { name: 'Which one was it?' });
    await expect(choices.getByRole('button')).toHaveText([
      'Inguinal hernia repair',
      'Umbilical hernia repair',
      'Incisional hernia repair',
      'Hiatal hernia repair',
      'None of these',
    ]);
    await expect(answer(page).getByRole('link')).toHaveCount(0);

    await choices.getByRole('button', { name: 'Umbilical hernia repair' }).click();
    await expect(step(page, 'Paste your sheet')).toBeVisible();
    await choices.getByRole('button', { name: 'Inguinal hernia repair' }).click();
    await step(page, 'Start your own guide').click();
    await expect(
      page.getByRole('heading', { level: 1, name: 'New guide: Inguinal hernia repair' })
    ).toBeVisible();
  });

  test('to a body part asks which surgery on it was meant', async ({ page }) => {
    await search(page, 'hip');
    const choices = answer(page).getByRole('group', { name: 'Which one was it?' });
    await expect(choices.getByRole('button')).toHaveText([
      'Hip replacement',
      'Hip fracture repair',
      'None of these',
    ]);
  });

  test('that asks which one also lets none of them be right', async ({ page }) => {
    await search(page, 'hernia repair');
    await answer(page).getByRole('button', { name: 'None of these' }).click();
    await step(page, 'Paste your sheet').click();
    await expect(
      page.getByRole('heading', { level: 1, name: 'New guide: hernia repair' })
    ).toBeVisible();
  });

  test('that the name is unknown lets the clinic go on with it as typed', async ({ page }) => {
    await search(page, 'Hip resurfacing');
    await expect(answer(page)).toContainText('Check the spelling, or go on with this name');
    await step(page, 'Paste your sheet').click();
    await expect(page).not.toHaveURL(/resurfacing/i);
    await expect(
      page.getByRole('heading', { level: 1, name: 'New guide: Hip resurfacing' })
    ).toBeVisible();
    await sheetField(page).fill(SHORT_SHEET);
    await check(page);
    await expect(page.getByRole('heading', { level: 1, name: 'Hip resurfacing' })).toBeVisible();
  });
});

test.describe('The search', () => {
  test('can start with an example', async ({ page }) => {
    await page.getByRole('button', { name: 'knee replacement' }).click();
    await expect(searchBox(page)).toHaveValue('knee replacement');
    await expect(step(page, 'Open the guide')).toBeVisible();
  });

  test('never shows the answer to an earlier name', async ({ page }) => {
    await search(page, 'lap chole');
    await page.route(SEARCH_API, () => {}); // never answers
    await searchBox(page).fill('carpal tunnel release');
    await expect(answer(page)).toBeHidden();
  });

  test('announces each answer', async ({ page }) => {
    await search(page, 'lap chole');
    await expect(announced(page)).toHaveText(/^Laparoscopic gallbladder removal: Ready\./);
    await search(page, 'hernia repair');
    await expect(announced(page)).toHaveText(/^Which one was it\? Inguinal hernia repair, /);
    await answer(page).getByRole('button', { name: 'Umbilical hernia repair' }).click();
    await expect(announced(page)).toHaveText(/^Umbilical hernia repair: Needs your sheet\./);
    await search(page, 'Hip resurfacing');
    await expect(announced(page)).toHaveText(/^“Hip resurfacing”: Not on our list\./);
  });

  test('can be tried again after a failure', async ({ page }) => {
    await page.route(SEARCH_API, (route) => route.abort(), { times: 1 });
    await searchBox(page).fill('lap chole');
    await expect(alert(page, 'We can’t search right now')).toBeVisible();
    await page.getByRole('button', { name: 'Try again' }).click();
    await expect(step(page, 'Open the guide')).toBeVisible();
  });

  test('takes a surgery to a draft with the keyboard alone', async ({ page }) => {
    const press = async (role: 'link' | 'radio' | 'button', name: string, key: string) => {
      const target = page.getByRole(role, { name });
      await expect(target).toBeVisible();
      await expect(async () => {
        await page.keyboard.press('Tab');
        await expect(target).toBeFocused({ timeout: 50 });
      }).toPass({ intervals: [0] });
      await page.keyboard.press(key);
    };
    await press('link', 'PostopCare', 'Tab');
    await expect(searchBox(page)).toBeFocused();
    await page.keyboard.type('hernia repair');
    await press('button', 'Inguinal hernia repair', 'Space');
    await press('link', 'Start your own guide', 'Enter');
    await press('radio', 'Our own sheet', 'ArrowDown');
    await expect(page.getByRole('radio', { name: 'Published sources' })).toBeChecked();
    await press('button', 'Draft and check', 'Enter');
    await expect(page).toHaveURL(REVIEW_PAGE);
  });
});

test.describe('The clinic’s own sheet', () => {
  test('takes along the surgery that was found', async ({ page }) => {
    await search(page, 'TKR');
    await page.getByRole('link', { name: 'Use our own sheet' }).click();
    await expect(
      page.getByRole('heading', { level: 1, name: 'New guide: Knee replacement' })
    ).toBeVisible();
  });

  test('asks for the surgery if there is none yet', async ({ page }) => {
    await page.getByRole('link', { name: 'Use our own sheet' }).click();
    // Both pages have the search box, so typing must wait for the new one.
    await expect(page.getByRole('heading', { level: 1, name: 'New guide' })).toBeVisible();
    await search(page, 'carpal tunnel release');
    await page.getByRole('button', { name: 'Choose this surgery' }).click();
    await expect(
      page.getByRole('heading', { level: 1, name: 'New guide: Carpal tunnel release' })
    ).toBeFocused();
    await expect(sheetField(page)).toBeVisible();
  });
});

test.describe('The sample sheet', () => {
  test('can be opened with the keyboard', async ({ page }) => {
    await page.getByRole('button', { name: 'Try the sample sheet' }).focus();
    await page.keyboard.press('Enter');
    await expect(page).toHaveURL(REVIEW_PAGE);
  });

  test('can be tried again after a failure', async ({ page }) => {
    await page.route('**/api/guides/sample', (route) => route.abort(), { times: 1 });
    await page.getByRole('button', { name: 'Try the sample sheet' }).click();
    await expect(alert(page, 'We couldn’t open the sample')).toBeFocused();
    await page.getByRole('button', { name: 'Try again' }).click();
    await expect(page).toHaveURL(REVIEW_PAGE);
  });
});

test.describe('The guides made on this computer', () => {
  test('bring a guide back after its page is closed', async ({ page }) => {
    await expect(list(page)).toBeHidden();
    await openSample(page);
    const address = page.url();
    await expect(page.getByText('The start page lists this guide in this browser.')).toBeVisible();
    await page.goto('/');
    await expect(list(page)).toContainText('Draft');
    await expect(list(page)).toContainText(String(new Date().getFullYear()));
    await list(page).getByRole('link', { name: 'Laparoscopic gallbladder removal' }).click();
    await expect(page).toHaveURL(address);
  });

  test('are the last ten', async ({ page }) => {
    const kept = Array.from({ length: 10 }, (_, index) => ({
      id: `guide${index}`,
      name: `Guide ${index}`,
      madeOn: '2026-12-01',
    }));
    await keepInBrowser(page, kept);
    await openSample(page);
    await page.goto('/');
    await expect(list(page).getByRole('listitem')).toHaveCount(10);
    await expect(list(page).getByRole('listitem').first()).toContainText('Laparoscopic gallbladder');
    await expect(list(page)).toContainText('Guide 0');
    await expect(list(page)).not.toContainText('Guide 9');
  });

  test('say that a guide is approved, whoever approved it', async ({ page, request }) => {
    const { guideId } = await publishGuide(request);
    await keepInBrowser(page, [
      { id: guideId, name: 'Our guide', madeOn: '2026-12-01', status: 'draft' },
    ]);
    await page.goto('/');
    await expect(list(page).getByRole('listitem')).toContainText('Approved');
  });

  test('say so when a guide no longer exists', async ({ page }) => {
    await keepInBrowser(page, [{ id: 'nothing-here', name: 'Our guide', madeOn: '2026-12-01' }]);
    await page.goto('/');
    await expect(list(page).getByRole('listitem')).toContainText('No longer exists');
    await expect(list(page).getByRole('link')).toHaveCount(0);
    await expect(page.getByRole('button', { name: 'Remove Our guide' })).toBeVisible();
    await expectGoodPage(page);
  });

  for (const [reason, answer] of [
    ['doesn’t answer', (route: Route) => route.abort()],
    [
      'is older than the page',
      (route: Route) => route.fulfill({ status: 404, json: { detail: 'Not Found' } }),
    ],
    [
      'has an error page of its own',
      (route: Route) => route.fulfill({ status: 404, body: 'Oops' }),
    ],
  ] as const) {
    test(`claim nothing when the server ${reason}`, async ({ page }) => {
      await openSample(page);
      await page.route('**/api/guides/*/status', answer);
      await page.goto('/');
      await expect(list(page)).toContainText('We couldn’t check if it is approved');
      await expect(list(page)).not.toContainText('Draft');
      await expect(list(page).getByRole('link')).toBeVisible();
    });
  }

  test('can be taken off the list, which keeps the focus', async ({ page }) => {
    await openSample(page);
    await openSample(page);
    await page.goto('/');
    const remove = page.getByRole('button', { name: /^Remove Laparoscopic gallbladder removal/ });
    await remove.first().click();
    await expect(list(page).getByRole('listitem')).toHaveCount(1);
    await expect(page.getByRole('heading', { name: 'Guides made on' })).toBeFocused();
    await remove.click();
    await expect(list(page)).toBeHidden();
    await expect(searchBox(page)).toBeFocused();
    await page.reload();
    await expect(list(page)).toBeHidden();
  });

  test('don’t show up in another browser', async ({ page, browser }) => {
    await openSample(page);
    const address = page.url();
    const other = await (await browser.newContext()).newPage();
    await other.goto(address);
    await expect(other.getByText('It is the only way back to this guide.')).toBeVisible();
    await other.goto('/');
    await expect(searchBox(other)).toBeVisible();
    await expect(list(other)).toBeHidden();
    await other.context().close();
  });

  test('ignore what no guide could have left there', async ({ page }) => {
    for (const text of ['{not json', '{"id": 1}', '[null, {"id": "a"}]']) {
      await page.evaluate((kept) => localStorage.setItem('guides-made-here', kept), text);
      await page.reload();
      await expect(searchBox(page)).toBeVisible();
      await expect(list(page)).toBeHidden();
    }
  });
});

test.describe('Without an OpenAI key', () => {
  test.beforeEach(async ({ page }) => {
    await turnModelOff(page);
    await page.reload();
  });

  test('the page says what is off and why, before anyone clicks', async ({ page }) => {
    await expect(page.getByRole('note')).toContainText('Drafting and pasting are off');
    await expect(page.getByRole('note')).toContainText('no OpenAI key');
    await expect(page.getByRole('button', { name: 'Use our own sheet' })).toBeDisabled();
  });

  test('the search answers, but what needs the key is off', async ({ page }) => {
    await search(page, 'lap chole');
    await expect(answer(page).getByRole('button', { name: 'Start your own guide' })).toBeDisabled();
    await search(page, 'carpal tunnel release');
    await expect(answer(page).getByRole('button', { name: 'Paste your sheet' })).toBeDisabled();
  });

  test('a guide that is ready still opens', async ({ page, request }) => {
    await publishApproved(request);
    await search(page, 'ear tubes');
    await step(page, 'Open the guide').click();
    await expect(page.getByRole('heading', { name: 'After your surgery' })).toBeVisible();
  });
});

test.describe('On the narrowest phone', () => {
  test.use({ viewport: { width: 320, height: 640 } });

  test('a choice with a long name fits', async ({ page }) => {
    await search(page, 'spine');
    await expect(
      answer(page).getByRole('button', { name: 'Anterior cervical discectomy and fusion (ACDF)' })
    ).toBeVisible();
    await expectGoodPage(page);
  });
});

for (const [device, viewport] of Object.entries(DEVICES)) {
  test.describe(`On a ${device}`, () => {
    test.use({ viewport });

    test('every answer is accessible', async ({ page }) => {
      await openSample(page);
      await page.goto('/');
      await expect(list(page)).toBeVisible();
      await expectGoodPage(page);
      for (const name of ['lap chole', 'carpal tunnel release', 'concussion', 'Hip resurfacing']) {
        await search(page, name);
        await expectGoodPage(page);
      }
      await search(page, 'spine surgery');
      await answer(page).getByRole('button', { name: 'Lumbar fusion' }).click();
      await expectGoodPage(page);
    });

    test('the page without a key is accessible', async ({ page }) => {
      await turnModelOff(page);
      await page.reload();
      await expect(page.getByRole('note')).toBeVisible();
      await search(page, 'lap chole');
      await expectGoodPage(page);
    });
  });
}
