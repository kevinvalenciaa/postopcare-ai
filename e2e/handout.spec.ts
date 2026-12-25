import { expect, test } from '@playwright/test';

// FAKE_REPLY in src/backend/tests/fake_openai.py
const FAKE_REPLY = 'This is a test reply from the fake model.';

// No built-in demo handout exists for this procedure, so the page can't fall
// back to demo content and hide a broken API.
const PROCEDURE = 'Total Hip Replacement';

test('a generated handout opens on its patient page', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('combobox').click();
  await page.getByRole('option', { name: PROCEDURE }).click();
  await page.getByRole('button', { name: 'Generate Handout' }).click();

  await page.getByRole('button', { name: 'Share' }).click();
  const patientLink = await page.getByRole('dialog').getByText('/h/').innerText();
  await page.goto(patientLink);

  await expect(page.getByRole('main').getByText(`After Your ${PROCEDURE}`)).toBeVisible();
  await expect(page.getByText(FAKE_REPLY)).toBeVisible();
});
