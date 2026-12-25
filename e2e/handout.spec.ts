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

async function openPatientPage(page: Page) {
  await page.getByRole('button', { name: 'Share' }).click();
  const patientLink = await page.getByRole('dialog').getByText('/h/').innerText();
  await page.goto(patientLink);
}

function failureMessage(page: Page) {
  return page.getByRole('alert').filter({ hasText: `Could not generate the ${PROCEDURE} handout` });
}

test('a generated handout opens on its patient page', async ({ page }) => {
  await requestHandout(page);
  await openPatientPage(page);

  await expect(page.getByRole('main').getByText(`After Your ${PROCEDURE}`)).toBeVisible();
  await expect(page.getByText(FAKE_REPLY)).toBeVisible();
});

for (const media of ['screen', 'print'] as const) {
  test(`the clinician sees the draft label (${media})`, async ({ page }) => {
    await requestHandout(page);
    await page.emulateMedia({ media });

    await expect(page.getByText(DRAFT_LABEL)).toBeVisible();
  });

  test(`the patient sees the draft label (${media})`, async ({ page }) => {
    await requestHandout(page);
    await openPatientPage(page);
    await page.emulateMedia({ media });

    await expect(page.getByText(DRAFT_LABEL)).toBeVisible();
  });
}

test('copied handout text carries the draft label', async ({ page, context }) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write']);
  await requestHandout(page);
  await page.getByRole('button', { name: 'Copy' }).click();
  await expect(page.getByRole('button', { name: 'Copied!' })).toBeVisible();

  expect(await page.evaluate(() => navigator.clipboard.readText())).toContain(DRAFT_LABEL);
});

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
