import { expect, Page, Route, test } from '@playwright/test';
import { DEVICES } from './accessibility';
import {
  expectGoodPage,
  fillIn,
  GUIDES_API,
  openSample,
  REVIEW_PAGE,
  sheetField,
  sheetLines,
  SHORT_SHEET,
} from './clinic';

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

const mostTheyMayLift = (page: Page) => numbers(page).getByLabel('The most they may lift');

async function openLiftingLimit(page: Page) {
  await page.getByRole('button', { name: /No heavy lifting/ }).click();
}

async function typeLiftingLimit(page: Page) {
  await openSample(page);
  await openLiftingLimit(page);
  await mostTheyMayLift(page).fill('10');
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
    await openLiftingLimit(page);
    await mostTheyMayLift(page).fill('1e1');
    await appName(page).click();
    await expect(question(page)).toContainText('You haven’t saved what you filled in.');
    await question(page).getByRole('button', { name: 'Stay on this page' }).click();
    await expect(numbers(page)).toBeFocused();
  });

  test('asks about numbers in a problem that isn’t open any more', async ({ page }) => {
    await typeLiftingLimit(page);
    await page.getByRole('button', { name: /bleeding/ }).click();
    await expect(numbers(page)).toHaveCount(0);
    await appName(page).click();
    await expect(question(page)).toContainText('You haven’t saved what you filled in.');
    await question(page).getByRole('button', { name: 'Stay on this page' }).click();
    await expect(numbers(page)).toBeFocused();
    await expect(mostTheyMayLift(page)).toHaveValue('10');
  });
});

test.describe('Leaving the page for a new guide', () => {
  const NEW_GUIDE = '/guides/new?surgery=knee-replacement';

  test('asks about a pasted sheet, and goes back to where the person was', async ({ page }) => {
    await fillIn(page);
    await appName(page).click();
    await expect(question(page)).toContainText('You haven’t saved your sheet.');
    await question(page).getByRole('button', { name: 'Stay on this page' }).click();
    await expect(sheetField(page)).toHaveValue(SHORT_SHEET);
    await expect(appName(page)).toBeFocused();
  });

  test('makes the browser ask before a reload', async ({ page }) => {
    await fillIn(page);
    await reloadAndStay(page);
    await expect(sheetField(page)).toHaveValue(SHORT_SHEET);
  });

  test('asks about phone numbers', async ({ page }) => {
    await page.goto(NEW_GUIDE);
    await page.getByLabel('Daytime phone').fill('402-555-0136');
    await appName(page).click();
    await expect(question(page)).toContainText('You haven’t saved the phone numbers.');
  });

  test('asks while the person looks for another surgery, too', async ({ page }) => {
    await fillIn(page);
    await page.getByRole('button', { name: 'Change the surgery' }).click();
    await appName(page).click();
    await expect(question(page)).toContainText('You haven’t saved your sheet.');
  });

  test('asks nothing about an empty form', async ({ page }) => {
    await fillIn(page);
    await sheetField(page).fill('');
    await leaveFreely(page, page.getByRole('heading', { name: 'New guide: Knee replacement' }));
  });
});

test.describe('Leaving while a guide is being made', () => {
  const questionMeanwhile = (page: Page) => page.getByRole('dialog', { name: 'Leave this page?' });

  /** The test then lets the request go on, or fail. */
  function holdRequest(page: Page, api: string) {
    return new Promise<Route>((resolve) => page.route(api, resolve, { times: 1 }));
  }

  async function sendSheet(page: Page) {
    await fillIn(page);
    const request = holdRequest(page, GUIDES_API);
    await page.getByRole('button', { name: 'Check this sheet' }).click();
    return request;
  }

  test('says that the guide goes on, which then stands in the list', async ({ page }) => {
    const request = await sendSheet(page);
    await appName(page).click();
    await expect(questionMeanwhile(page)).toContainText(
      'Your guide is still being made. If you leave, it goes on, and you’ll find it in the list of guides. If it fails, you’ll have to paste your sheet again.'
    );
    await questionMeanwhile(page).getByRole('button', { name: 'Leave this page' }).click();
    await expect(page).toHaveURL('/');
    await request.continue();
    await expect(page.getByRole('region', { name: 'Guides made on' })).toContainText(
      'Knee replacement'
    );
  });

  test('says that the sheet is lost, once the guide has failed', async ({ page }) => {
    const request = await sendSheet(page);
    await appName(page).click();
    await expect(questionMeanwhile(page)).toBeVisible();
    await request.abort();
    await expect(question(page)).toContainText('You haven’t saved your sheet.');
  });

  /** The guide is then in the browser's list, too. */
  async function finish(page: Page, request: Route) {
    await request.continue();
    await page.waitForFunction(() => JSON.stringify(localStorage).includes('Knee replacement'));
  }

  test('says the same while the person looks for another surgery', async ({ page }) => {
    const request = await sendSheet(page);
    await page.getByRole('button', { name: 'Change the surgery' }).click();
    await appName(page).click();
    await expect(questionMeanwhile(page)).toBeVisible();
    await questionMeanwhile(page).getByRole('button', { name: 'Stay on this page' }).click();
    await finish(page, request);
    await appName(page).click();
    await expect(page).toHaveURL('/');
  });

  test('says that the sheet is lost if it was changed for another guide', async ({ page }) => {
    const request = await sendSheet(page);
    await page.getByRole('button', { name: 'Change the surgery' }).click();
    await page.getByRole('button', { name: 'Keep Knee replacement' }).click();
    await finish(page, request);
    await sheetField(page).fill('Rest often.');
    await appName(page).click();
    await expect(question(page)).toContainText('You haven’t saved your sheet.');
  });

  test('asks nothing once the guide is made, before its page opens', async ({ page }) => {
    const request = await sendSheet(page);
    await page.route(/\/guides\/\w{12}\/review/, () => {}); // never answers
    await finish(page, request);
    await appName(page).click();
    await expect(page).toHaveURL('/');
  });

  test('speaks of no sheet if the guide is made from published pages', async ({ page }) => {
    await page.goto('/guides/new?surgery=keyhole-gallbladder-removal');
    await page.getByRole('radio', { name: 'Published sources' }).check();
    await page.getByLabel('Daytime phone').fill('402-555-0136');
    const request = holdRequest(page, '**/api/guides/drafts');
    await page.getByRole('button', { name: 'Draft and check' }).click();
    await request;
    await appName(page).click();
    await expect(questionMeanwhile(page)).toContainText('If it fails, you’ll have to start again.');
  });
});

/** Nobody is asked at a reload or a link. `content` shows that the page is back in between. */
async function leaveFreely(page: Page, content = sheetLines(page).first()) {
  page.on('dialog', (dialog) => {
    throw new Error(`Asked without a reason: ${dialog.type()}`);
  });
  await page.reload();
  await expect(content).toBeVisible();
  await appName(page).click();
  await expect(page).toHaveURL('/');
}

test.describe('Leaving a page without unsaved text', () => {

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
    await typeLiftingLimit(page);
    await mostTheyMayLift(page).fill('');
    await leaveFreely(page);
  });

  test('asks nothing about numbers in a problem that has no boxes any more', async ({ page }) => {
    await openSample(page);
    await page.getByRole('button', { name: /24 hours/ }).click();
    await page.getByRole('radio', { name: 'Another amount' }).check();
    await numbers(page).getByLabel('Number', { exact: true }).fill('3');
    await numbers(page).getByLabel('Unit').selectOption('days');
    await sheetLines(page).first().getByRole('button', { name: 'Edit line 1' }).click();
    await lineText(page).fill('You may shower on day 2.');
    await page.getByRole('button', { name: 'Save', exact: true }).click();
    await expect(lineText(page)).toHaveCount(0);
    await leaveFreely(page);
  });

  test('asks nothing about a unit without a number', async ({ page }) => {
    await openSample(page);
    await openLiftingLimit(page);
    await numbers(page).getByLabel('Unit').selectOption('weeks');
    await numbers(page).getByLabel('Number', { exact: true }).fill('2');
    await numbers(page).getByLabel('Number', { exact: true }).fill('');
    await leaveFreely(page);
  });
});

test('A link to a place on the page asks nothing', async ({ page }) => {
  await typeLiftingLimit(page);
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
