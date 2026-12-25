import { expect, Page, test } from '@playwright/test';

// FAKE_REPLY in src/backend/tests/fake_openai.py
const FAKE_REPLY = 'This is a test reply from the fake model.';
const DRAFT_LABEL = 'Draft. Written without sources. Not reviewed.';
const PROCEDURE = 'Total Hip Replacement';
const GENERATE_ENDPOINT = '**/api/generate-handout';

async function requestHandout(page: Page) {
  await page.goto('/');
  await page.getByRole('combobox').click();
  await page.getByRole('option', { name: PROCEDURE }).click();
  await page.getByRole('button', { name: 'Generate Handout' }).click();
}

function failureMessage(page: Page) {
  return page.getByRole('alert').filter({ hasText: `Could not generate the ${PROCEDURE} handout` });
}

test('a generated handout shows the reply from the model', async ({ page }) => {
  await requestHandout(page);

  await expect(page.getByText(FAKE_REPLY)).toBeVisible();
});

test('a draft cannot be shared, copied or printed', async ({ page }) => {
  await requestHandout(page);
  await expect(page.getByText(DRAFT_LABEL)).toBeVisible();

  await expect(page.getByRole('button', { name: /share|copy|print/i })).toHaveCount(0);
  await expect(page.locator('a[href*="/h/"], img')).toHaveCount(0);
});

for (const media of ['screen', 'print'] as const) {
  test(`the clinician sees the draft label (${media})`, async ({ page }) => {
    await requestHandout(page);
    await page.emulateMedia({ media });

    await expect(page.getByText(DRAFT_LABEL)).toBeVisible();
  });
}

test('a failed request shows the reason the API gave', async ({ page }) => {
  const reason = 'The AI model could not write the Overview section.';
  await page.route(GENERATE_ENDPOINT, (route) =>
    route.fulfill({ status: 502, json: { detail: reason } })
  );

  await requestHandout(page);

  await expect(failureMessage(page)).toContainText(reason);
});

test('an unreachable API is named in the failure message', async ({ page }) => {
  await page.route(GENERATE_ENDPOINT, (route) => route.abort());

  await requestHandout(page);

  await expect(failureMessage(page)).toContainText('No answer from the PostopCare API');
});

test('Retry after a failure generates the handout', async ({ page }) => {
  await page.route(GENERATE_ENDPOINT, (route) => route.abort(), { times: 1 });
  await requestHandout(page);

  await page.getByRole('button', { name: 'Retry' }).click();

  await expect(page.getByText(`After Your ${PROCEDURE}`)).toBeVisible();
  await expect(failureMessage(page)).toBeHidden();
});
