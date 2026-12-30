import { expect, Page, test } from '@playwright/test';
import { DEVICES } from './accessibility';
import { check, expectGoodPage, fillIn, REVIEW_PAGE, sheetLines } from './clinic';

// No code can know whether "6." counts a list or ends the sentence above "Rivertown Ortho".
const LOST_NUMBER = 'You may drive after week\nRivertown Ortho\n6. You may shower after 2 days.';
const LOST_NUMBER_MESSAGE = '“6” from your sheet is in no line.';

const openProblem = (page: Page) => page.getByRole('article');

async function openLostNumber(page: Page) {
  await fillIn(page, { otherSurgery: 'Tonsil removal', text: LOST_NUMBER });
  await check(page);
  await expect(page).toHaveURL(REVIEW_PAGE);
  await page.getByRole('button', { name: LOST_NUMBER_MESSAGE }).click();
  await expect(openProblem(page)).toBeFocused();
}

test.describe('A number that got lost', () => {
  test('is shown with the rows of the sheet around it', async ({ page }) => {
    await openLostNumber(page);
    await expect(openProblem(page).getByRole('heading', { name: 'Your sheet says' })).toBeVisible();
    await expect(openProblem(page).getByRole('blockquote')).toHaveText(LOST_NUMBER);
    await expect(openProblem(page)).not.toContainText('No published source');
  });

  test('is no problem anymore once a line has it', async ({ page }) => {
    await openLostNumber(page);
    await openProblem(page).getByRole('button', { name: 'Edit line 1' }).click();
    const text = openProblem(page).getByLabel('What patients will read');
    await text.fill('You may drive after week 6.');
    await openProblem(page).getByRole('button', { name: 'Save', exact: true }).click();
    await expect(sheetLines(page).first()).toContainText('You may drive after week 6.');
    await expect(page.getByText(LOST_NUMBER_MESSAGE)).toHaveCount(0);
  });

  for (const [name, device] of Object.entries(DEVICES)) {
    test(`is easy to read on ${name}`, async ({ page }) => {
      await page.setViewportSize(device);
      await openLostNumber(page);
      await expectGoodPage(page);
    });
  }
});
