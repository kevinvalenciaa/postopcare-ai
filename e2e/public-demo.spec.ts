import { expect, Page, test } from '@playwright/test';
import { DEVICES, expectNoViolations } from './accessibility';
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

// The API answers for this address as if its guide had ended. See src/backend/tests/offline_app.py.
const ENDED = 'has-ended';
const STAFF_PAGES = ['review', 'fit', 'hand-over'];
// And for this one as if its guide ended on January 1, 2027, at 18:20 UTC.
const HAND_OVER_BEFORE_THE_END = '/guides/ends-soon/hand-over';
const ENDS_AFTER = 'This is a public demo: a guide ends after 24 hours.';

const notice = (page: Page) => page.getByRole('region', { name: 'Daily limit' });
const aiCheck = (page: Page) => page.getByRole('region', { name: 'AI check' });

/** As if the public demo had no live guide left. */
async function reachTheLimit(page: Page) {
  await page.route('**/api/guides/options', (route) =>
    route.fulfill({ json: { canAskModel: false, maxSheetLength: 12_000, limit: LIMIT } })
  );
}

/** As if the app were a public demo that still has live guides. */
async function openPublicDemo(page: Page) {
  await page.route('**/api/guides/options', (route) =>
    route.fulfill({
      json: { canAskModel: true, maxSheetLength: 12_000, limit: null, guidesLastHours: 24 },
    })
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

test.describe('Before a visitor’s guide ends', () => {
  for (const address of ['/', '/guides/new?surgery=knee-replacement']) {
    test(`${address} says how long a guide lasts`, async ({ page }) => {
      await openPublicDemo(page);
      await page.goto(address);
      await expect(page.getByText(ENDS_AFTER)).toBeVisible();
    });
  }

  test.describe('in New York', () => {
    test.use({ timezoneId: 'America/New_York' });

    test('the page for handing over says when, in the visitor’s own time', async ({ page }) => {
      await page.goto(HAND_OVER_BEFORE_THE_END);
      const sentence = page.getByText('the QR code and the link work until');
      await expect(sentence).toContainText(/January 1\D+1:20\sPM EST\./);
    });
  });
});

test('Outside the public demo, no page says that a guide ends', async ({ page }) => {
  await page.goto('/guides/new?surgery=knee-replacement');
  await expect(sheetField(page)).toBeVisible();
  await expect(page.getByText('This is a public demo')).toHaveCount(0);
  await page.goto('/guides/knee-demo/hand-over');
  await expect(page.getByRole('heading', { name: 'Ready to give' })).toBeVisible();
  await expect(page.getByText('This is a public demo')).toHaveCount(0);
});

test.describe('Once a visitor’s guide has ended', () => {
  for (const name of STAFF_PAGES) {
    test(`its page “${name}” says so and what to do instead`, async ({ page }) => {
      await page.goto(`/guides/${ENDED}/${name}`);
      await expect(page.getByRole('heading', { name: 'This guide has ended' })).toBeVisible();
      await page.getByRole('link', { name: 'Go to the start page' }).click();
      await expect(page).toHaveURL('/');
    });
  }

  test('its patient link says so and whom to call', async ({ page }) => {
    await page.goto(`/h/${ENDED}`);
    const message = page.getByRole('heading', { name: /^This demo guide has ended/ });
    await expect(message).toContainText('In an emergency, call 911.');
    await page.getByRole('link', { name: 'Make a new one or open an example' }).click();
    await expect(page).toHaveURL('/');
  });

  test('the list on the start page says so', async ({ page }) => {
    await page.route(`**/api/guides/${ENDED}/status`, (route) =>
      route.fulfill({ status: 410, json: { detail: 'It has ended.', hasEnded: true } })
    );
    await page.addInitScript(
      (guides) => localStorage.setItem('guides-made-here', guides),
      JSON.stringify([{ id: ENDED, name: 'Our guide', madeOn: '2026-12-01' }])
    );
    await page.goto('/');
    const list = page.getByRole('region', { name: 'Guides made on this computer' });
    await expect(list.getByRole('listitem')).toContainText('Ended after a day');
    await expect(list.getByRole('link')).toHaveCount(0);
  });
});

for (const address of [
  ...STAFF_PAGES.map((name) => `/guides/knee-demo/${name}`),
  '/h/knee-demo',
]) {
  test(`Search engines are told not to list ${address}`, async ({ page }) => {
    await page.goto(address);
    await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', /noindex/);
  });
}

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

    test('the pages that say when a guide ends are accessible', async ({ page }) => {
      await openPublicDemo(page);
      for (const address of ['/', '/guides/new?surgery=knee-replacement']) {
        await page.goto(address);
        await expect(page.getByText(ENDS_AFTER)).toBeVisible();
        await expectGoodPage(page);
      }
      await page.goto(HAND_OVER_BEFORE_THE_END);
      await expectGoodPage(page);
    });

    test('the pages of a guide that has ended are accessible', async ({ page }) => {
      await page.goto(`/guides/${ENDED}/review`);
      await expectGoodPage(page);
      await page.goto(`/h/${ENDED}`);
      await expectNoViolations(page);
    });
  });
}
