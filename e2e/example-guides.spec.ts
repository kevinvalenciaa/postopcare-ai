import { APIRequestContext, expect, Page, test } from '@playwright/test';
import { DEVICES, expectNoViolations } from './accessibility';
import { answer, expectGoodPage, REVIEW_PAGE, search, turnModelOff } from './clinic';
import { openGuide } from './patient';

const EXAMPLES = {
  'lap chole': 'gallbladder-demo',
  'inguinal hernia repair': 'hernia-demo',
  'knee replacement': 'knee-demo',
};
const KNEE = EXAMPLES['knee replacement'];
const reviewPath = (id: string) => `/guides/${id}/review`;

async function startCopy(page: Page) {
  await page.goto(reviewPath(KNEE));
  await page.getByRole('button', { name: 'Change this guide' }).click();
  await expect(page).toHaveURL(REVIEW_PAGE);
}

/** All that patients read, to see that nobody changed it. */
async function textsOf(request: APIRequestContext, id: string) {
  return JSON.stringify(await openGuide(request, `/h/${id}`));
}

for (const [name, address] of Object.entries(EXAMPLES)) {
  test(`Searching for “${name}” opens its example without a key`, async ({ page }) => {
    await turnModelOff(page);
    await page.goto('/');
    await search(page, name);
    await expect(answer(page)).toContainText('No clinician has reviewed it.');
    await answer(page).getByRole('link', { name: 'Open the guide' }).click();
    await expect(page).toHaveURL(`/h/${address}`);
    await expect(page.getByRole('heading', { name: 'After your surgery' })).toBeVisible();
    await expect(page.getByText('Not reviewed by a clinician').first()).toBeVisible();
  });
}

test('The search also shows how an example was checked', async ({ page }) => {
  await page.goto('/');
  await search(page, 'knee replacement');
  await answer(page).getByRole('link', { name: 'See how it was checked' }).click();
  await expect(page).toHaveURL(reviewPath(KNEE));
  await expect(page.getByText('This example comes with the app.')).toBeVisible();
  await expect(page.getByText('Don’t drive for 8 weeks after surgery')).toBeVisible();
});

test.describe('Changing an example', () => {
  test('starts a copy with nothing left to settle', async ({ page }) => {
    await startCopy(page);
    await expect(page.getByRole('heading', { level: 1, name: 'Knee replacement' })).toBeVisible();
    await expect(page.getByText('The start page lists this guide in this browser.')).toBeVisible();
    await expect(page.getByRole('button', { name: 'Approve', exact: true })).toBeEnabled();
  });

  test('never changes what everyone sees', async ({ page, request }) => {
    const before = await textsOf(request, KNEE);
    await startCopy(page);
    await page.getByRole('button', { name: 'Approve', exact: true }).click();
    const link = page.getByRole('link', { name: 'Open the patient page' });
    await expect(link).not.toHaveAttribute('href', `/h/${KNEE}`);
    expect(await textsOf(request, KNEE)).toBe(before);
  });

  test('can be tried again after a failure', async ({ page }) => {
    await page.route('**/api/guides/example-copies', (route) => route.abort(), { times: 1 });
    await page.goto(reviewPath(KNEE));
    await page.getByRole('button', { name: 'Change this guide' }).click();
    await expect(page.getByRole('alert').filter({ hasText: 'couldn’t start a copy' })).toBeFocused();
    await page.getByRole('button', { name: 'Try again' }).click();
    await expect(page).toHaveURL(REVIEW_PAGE);
  });
});

for (const [device, viewport] of Object.entries(DEVICES)) {
  test.describe(`On a ${device}`, () => {
    test.use({ viewport });

    for (const address of Object.values(EXAMPLES)) {
      test(`the example ${address} is accessible`, async ({ page }) => {
        await page.goto(`/h/${address}`);
        await expect(page.getByRole('heading', { name: 'After your surgery' })).toBeVisible();
        await expectNoViolations(page);
        await page.goto(reviewPath(address));
        await expectGoodPage(page);
      });
    }
  });
}
