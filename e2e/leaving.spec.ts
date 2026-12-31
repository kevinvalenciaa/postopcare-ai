import { expect, Page, test } from '@playwright/test';
import { DEVICES } from './accessibility';
import { expectGoodPage, openSample, REVIEW_PAGE, sheetLines } from './clinic';

const TYPED = 'Eat small meals for 2 days.';

const lineText = (page: Page) => page.getByLabel('What patients will read');
const question = (page: Page) => page.getByRole('dialog', { name: 'Leave without saving?' });
const appName = (page: Page) => page.getByRole('link', { name: /^PostopCare/ });
const numbers = (page: Page) => page.getByRole('form', { name: 'Fill in the numbers' });

async function typeInLine6(page: Page) {
  await openSample(page);
  await page.getByRole('button', { name: 'Edit line 6' }).click();
  await lineText(page).fill(TYPED);
}

/** The browser asks this one itself, and only shows its own words. */
async function reloadAndStay(page: Page) {
  const asked = page.waitForEvent('dialog');
  const reload = page.evaluate(() => window.location.reload()).catch(() => {});
  const dialog = await asked;
  expect(dialog.type()).toBe('beforeunload');
  await dialog.dismiss();
  await reload;
}

async function goBack(page: Page) {
  await page.evaluate(() => window.history.back());
}

test.describe('Leaving a page with unsaved text', () => {
  test('makes the browser ask before a reload', async ({ page }) => {
    await typeInLine6(page);
    await reloadAndStay(page);
    await expect(lineText(page)).toHaveValue(TYPED);
  });

  test('makes the browser ask before the tab is closed', async ({ page }) => {
    await typeInLine6(page);
    const asked = page.waitForEvent('dialog');
    await page.close({ runBeforeUnload: true });
    expect((await asked).type()).toBe('beforeunload');
  });

  test('asks at the app’s name, and says what isn’t saved', async ({ page }) => {
    await typeInLine6(page);
    await appName(page).click();
    await expect(question(page)).toContainText('You haven’t saved line 6.');
    await expect(page).toHaveURL(REVIEW_PAGE);
  });

  test('goes back to the text if the person stays', async ({ page }) => {
    await typeInLine6(page);
    await appName(page).click();
    await question(page).getByRole('button', { name: 'Stay on this page' }).click();
    await expect(question(page)).toHaveCount(0);
    await expect(lineText(page)).toBeFocused();
    await expect(lineText(page)).toHaveValue(TYPED);
  });

  test('goes on to the link if the person leaves', async ({ page }) => {
    await typeInLine6(page);
    await appName(page).click();
    await question(page).getByRole('button', { name: 'Leave without saving' }).click();
    await expect(page).toHaveURL('/');
  });

  test('can be answered with the keyboard', async ({ page }) => {
    await typeInLine6(page);
    await appName(page).focus();
    await page.keyboard.press('Enter');
    await expect(question(page).getByRole('button', { name: 'Stay on this page' })).toBeFocused();
    await page.keyboard.press('Escape');
    await expect(lineText(page)).toBeFocused();
    await appName(page).focus();
    await page.keyboard.press('Enter');
    await expect(question(page)).toBeVisible();
  });

  test('asks at the Back button, and goes back if the person leaves', async ({ page }) => {
    await typeInLine6(page);
    await goBack(page);
    await expect(question(page)).toBeVisible();
    await expect(page).toHaveURL(REVIEW_PAGE);
    await question(page).getByRole('button', { name: 'Leave without saving' }).click();
    await expect(page).toHaveURL('/');
  });

  test('asks about phone numbers', async ({ page }) => {
    await openSample(page);
    await page.getByRole('button', { name: 'Change the numbers' }).click();
    await page.getByLabel('Daytime phone').fill('402-555-0136');
    await appName(page).click();
    await expect(question(page)).toContainText('You haven’t saved the phone numbers.');
  });

  test('asks about a number box, even with a mistake in it', async ({ page }) => {
    await openSample(page);
    await page.getByRole('button', { name: /No heavy lifting/ }).click();
    await numbers(page).getByLabel('The most they may lift').fill('1e1');
    await appName(page).click();
    await expect(question(page)).toContainText('You haven’t saved what you filled in.');
    await question(page).getByRole('button', { name: 'Stay on this page' }).click();
    await expect(numbers(page)).toBeFocused();
  });
});

test.describe('Leaving a page without unsaved text', () => {
  async function leaveFreely(page: Page) {
    page.on('dialog', (dialog) => {
      throw new Error(`Asked without a reason: ${dialog.type()}`);
    });
    await page.reload();
    await expect(sheetLines(page).first()).toBeVisible();
    await appName(page).click();
    await expect(page).toHaveURL('/');
  }

  test('asks nothing', async ({ page }) => {
    await openSample(page);
    await leaveFreely(page);
  });

  test('asks nothing about an open form that is unchanged', async ({ page }) => {
    await openSample(page);
    await page.getByRole('button', { name: 'Edit line 6' }).click();
    await leaveFreely(page);
  });

  test('asks nothing once the text is saved', async ({ page }) => {
    await typeInLine6(page);
    await page.getByRole('button', { name: 'Save', exact: true }).click();
    await expect(lineText(page)).toHaveCount(0);
    await leaveFreely(page);
  });

  test('asks nothing once the form is cancelled', async ({ page }) => {
    await typeInLine6(page);
    await page.getByRole('button', { name: 'Cancel' }).click();
    await leaveFreely(page);
  });

  test('asks nothing about a number box that is empty again', async ({ page }) => {
    await openSample(page);
    await page.getByRole('button', { name: /No heavy lifting/ }).click();
    await numbers(page).getByLabel('The most they may lift').fill('10');
    await numbers(page).getByLabel('The most they may lift').fill('');
    await leaveFreely(page);
  });
});

test('A link to a place on the page asks nothing', async ({ page }) => {
  await openSample(page);
  await page.getByRole('button', { name: /No heavy lifting/ }).click();
  await numbers(page).getByLabel('The most they may lift').fill('10');
  await page.getByRole('link', { name: 'Line 2' }).click();
  await expect(question(page)).toHaveCount(0);
  await expect(page).toHaveURL(/#line-/);
});

for (const [device, viewport] of Object.entries(DEVICES)) {
  test.describe(`On a ${device}`, () => {
    test.use({ viewport });

    test('the question before leaving is accessible', async ({ page }) => {
      await typeInLine6(page);
      await appName(page).click();
      await expect(question(page)).toBeVisible();
      await expectGoodPage(page);
    });
  });
}
