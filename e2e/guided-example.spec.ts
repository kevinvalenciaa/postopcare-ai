import { expect, Locator, Page, test } from '@playwright/test';
import { DEVICES, expectNoViolations } from './accessibility';
import { expectGoodPage, openSample, turnModelOff } from './clinic';
import { pressTabTo } from './keyboard';
import { MAY_FREEZE } from './tags';

const PROBLEMS_IN_THE_SAMPLE = 4;
/** One of the suggested lines names ibuprofen, so its label's two warnings are asked for. */
const PROBLEMS_AFTER_THE_SUGGESTIONS = 2;

const bar = (page: Page) => page.getByRole('region', { name: 'Guided example' });
const approve = (page: Page) => page.getByRole('button', { name: 'Approve', exact: true });
const closeButton = (page: Page) => page.getByRole('button', { name: 'Close the guided example' });
const openPatientPage = (page: Page) => page.getByRole('link', { name: 'Open the patient page' });

async function expectStep(page: Page, number: number, title: string) {
  await expect(bar(page)).toContainText(`Step ${number} of 6: ${title}.`);
}

const click = (button: Locator) => button.click();

async function settleProblems(
  page: Page,
  { problems = PROBLEMS_IN_THE_SAMPLE, press = click } = {}
) {
  const whatIsLeft = page.getByRole('region', { name: 'Approve' }).getByRole('status');
  for (let left = problems; left > 0; left--) {
    await expect(whatIsLeft).toContainText(`${left} problem`);
    const settle = { name: /^(Not needed|Both are right|Keep )/ };
    await press(page.getByRole('article').getByRole('button', settle));
  }
  await expect(whatIsLeft).toHaveText('No problems left');
}

async function answerSuggestions(page: Page) {
  const add = page
    .getByRole('region', { name: /^Suggested lines/ })
    .getByRole('button', { name: 'Add', exact: true });
  for (let left = await add.count(); left > 0; left--) {
    await add.first().click();
    await expect(add).toHaveCount(left - 1);
  }
}

async function approveSample(page: Page) {
  await openSample(page);
  await settleProblems(page);
  await approve(page).click();
  await expectStep(page, 4, 'Fit it to a patient');
}

async function goToPatientPage(page: Page) {
  await page.getByRole('link', { name: 'Fit to a patient' }).click();
  await page.getByRole('button', { name: 'Hand over this copy' }).click();
  await openPatientPage(page).click();
  await expect(page.getByRole('heading', { name: 'After your surgery' })).toBeVisible();
}

for (const [device, viewport] of Object.entries(DEVICES)) {
  test.describe(`On a ${device}`, () => {
    test.use({ viewport });

    test('it leads from the start page to the patient page without a key', MAY_FREEZE, async ({
      page,
    }) => {
      await turnModelOff(page);
      test.slow(); // it takes 18 changes, and the server checks the whole guide again after each
      await openSample(page);
      await expectStep(page, 1, 'Settle the problems');
      await expectGoodPage(page);

      await settleProblems(page);
      await expectStep(page, 2, 'Answer the suggested lines');
      await answerSuggestions(page);
      await expectStep(page, 1, 'Settle the problems');
      await settleProblems(page, { problems: PROBLEMS_AFTER_THE_SUGGESTIONS });
      await expectStep(page, 3, 'Approve the guide');
      await approve(page).click();
      await expectStep(page, 4, 'Fit it to a patient');
      await expectGoodPage(page);

      await page.getByRole('link', { name: 'Fit to a patient' }).click();
      await expect(bar(page)).toContainText('Tap what applies');
      await page.getByRole('checkbox', { name: 'Stitches to take out' }).check();
      await expectGoodPage(page);

      await page.getByRole('button', { name: 'Hand over this copy' }).click();
      await expectStep(page, 5, 'Hand it over');
      await expectGoodPage(page);

      await openPatientPage(page).click();
      await expectStep(page, 6, 'Read it as the patient');
      await expectNoViolations(page);
      await bar(page).getByRole('link', { name: 'Start page' }).click();
      await expect(page).toHaveURL('/');
    });
  });
}

test('Nobody has to answer the suggested lines first', MAY_FREEZE, async ({ page }) => {
  await approveSample(page);
  await goToPatientPage(page);
  await expectStep(page, 6, 'Read it as the patient');
});

test('It leads to the patient page with the keyboard alone', MAY_FREEZE, async ({ page }) => {
  const press = async (target: Locator) => {
    await expect(target).toBeVisible();
    await pressTabTo(page, target);
    await page.keyboard.press('Enter');
  };
  await page.goto('/');
  await press(page.getByRole('button', { name: 'Try the sample sheet' }));
  await settleProblems(page, { press });
  await press(approve(page));
  await press(page.getByRole('link', { name: 'Fit to a patient' }));
  await press(page.getByRole('button', { name: 'Hand over this copy' }));
  await press(openPatientPage(page));
  await expectStep(page, 6, 'Read it as the patient');
});

test('Closing it lasts on every page and after a reload', MAY_FREEZE, async ({ page }) => {
  await approveSample(page);
  await closeButton(page).click();
  await expect(bar(page)).toBeHidden();
  await page.reload();
  await expect(page.getByRole('link', { name: 'Fit to a patient' })).toBeVisible();
  await expect(bar(page)).toBeHidden();
  await goToPatientPage(page);
  await expect(bar(page)).toBeHidden();
});

test('Closing it with the keyboard goes on with the page below', async ({ page }) => {
  await openSample(page);
  await closeButton(page).focus();
  await page.keyboard.press('Enter');
  await expect(bar(page)).toBeHidden();
  await expect(page.getByRole('main')).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(page.getByRole('main').locator(':focus')).toBeVisible();
});

test('It scrolls with the page, so it covers nothing', async ({ page }) => {
  await openSample(page);
  await expect(bar(page)).toBeInViewport();
  await page.mouse.wheel(0, 1000);
  await expect(bar(page)).not.toBeInViewport();
});

test('It isn’t printed with the patient’s guide', MAY_FREEZE, async ({ page }) => {
  await approveSample(page);
  await goToPatientPage(page);
  await expect(bar(page)).toBeVisible();
  await page.emulateMedia({ media: 'print' });
  await expect(bar(page)).toBeHidden();
});

test('A patient who opens the same page doesn’t see it', MAY_FREEZE, async ({ page, browser }) => {
  await approveSample(page);
  await goToPatientPage(page);
  const patient = await (await browser.newContext()).newPage();
  await patient.goto(page.url());
  await expect(patient.getByRole('heading', { name: 'After your surgery' })).toBeVisible();
  await expect(bar(patient)).toBeHidden();
  await patient.context().close();
});

test('Another guide in the same browser doesn’t have it', async ({ page }) => {
  await openSample(page);
  await page.goto('/guides/knee-demo/review');
  await expect(page.getByText('This example comes with the app.')).toBeVisible();
  await expect(bar(page)).toBeHidden();
});
