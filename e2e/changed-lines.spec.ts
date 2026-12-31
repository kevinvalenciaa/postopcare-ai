import { expect, Page, test } from '@playwright/test';
import { DEVICES } from './accessibility';
import {
  alert,
  check,
  choiceAbout,
  editLine,
  expectGoodPage,
  fillIn,
  inAnotherTab,
  LINE_TEXT,
  openSample,
  REVIEW_PAGE,
  sheetLines,
  writeLine,
} from './clinic';
import { pressTabTo } from './keyboard';

const MEALS = 'Eat small meals at first.';
const CORRECTED = 'Eat small meals for 3 days.';
const TYPED = 'Drink plenty of water.';
const NEW_LINE = 'Rest when you are tired.';
const NO_DRIVING = 'Driving and swimming are not OK for 2 weeks.';

const lineForm = (page: Page, number: number) =>
  page.getByRole('form', { name: `Edit line ${number}` });
const save = (page: Page) => page.getByRole('button', { name: 'Save', exact: true });
const hasChanged = (page: Page) =>
  alert(page, 'This guide has changed since you opened this page.');

async function correctLine(page: Page, number: number, text: string) {
  await editLine(page, number, text);
  await save(page).click();
  await expect(sheetLines(page).nth(number - 1)).toContainText(text);
  await expect(lineForm(page, number)).toHaveCount(0);
}

/** Someone types in line 6 while another tab corrects it. */
async function typeInCorrectedLine(page: Page) {
  await openSample(page);
  await editLine(page, 6, TYPED);
  await inAnotherTab(page, (otherTab) => correctLine(otherTab, 6, CORRECTED));
  await save(page).click();
  await expect(hasChanged(page)).toBeFocused();
}

/**
 * SQLite gives the id of a deleted last line to the next new one. Here another test may have added a
 * line in between, so the answer to the page says so in any case.
 */
async function giveLastLineTheIdOf(page: Page, deleted: string) {
  await page.route('**/lines', async (route) => {
    const response = await route.fetch();
    const refusal = await response.json();
    refusal.review.lines.at(-1).id = Number(deleted.replace('line-', ''));
    await route.fulfill({ response, json: refusal });
  });
}

test.describe('A line that changed while someone was typing', () => {
  test('stays as it is now, beside what was typed', async ({ page }) => {
    await typeInCorrectedLine(page);
    await expect(choiceAbout(page, 6)).toContainText(`The line now${CORRECTED}`);
    await expect(choiceAbout(page, 6)).toContainText(`What you typed${TYPED}`);
    await expect(save(page)).toHaveCount(0);
    await page.reload();
    await expect(sheetLines(page).nth(5)).toContainText(CORRECTED);
  });

  test('stays too if it is a new line with the number of a deleted one', async ({ page }) => {
    await openSample(page);
    const lastLine = await sheetLines(page).nth(9).getAttribute('id');
    await editLine(page, 10, TYPED);
    await inAnotherTab(page, async (otherTab) => {
      await otherTab.getByRole('button', { name: 'Delete line 10' }).click();
      await expect(sheetLines(otherTab)).toHaveCount(9);
      await writeLine(otherTab, NEW_LINE);
      await save(otherTab).click();
      await expect(sheetLines(otherTab)).toHaveCount(10);
    });
    await giveLastLineTheIdOf(page, lastLine!);
    await save(page).click();
    await expect(choiceAbout(page, 10)).toContainText(`The line now${NEW_LINE}`);
    await expect(save(page)).toHaveCount(0);
    await page.reload();
    await expect(sheetLines(page).nth(9)).toContainText(NEW_LINE);
  });

  test('can still get what was typed', async ({ page }) => {
    await typeInCorrectedLine(page);
    await choiceAbout(page, 6).getByRole('button', { name: 'Use it for this line' }).click();
    await expect(lineForm(page, 6).getByLabel(LINE_TEXT)).toBeFocused();
    await expect(lineForm(page, 6).getByLabel(LINE_TEXT)).toHaveValue(TYPED);
    await save(page).click();
    await expect(sheetLines(page).nth(5)).toContainText(TYPED);
    await expect(sheetLines(page)).toHaveCount(10);
  });

  test('can stay, with what was typed in a new line', async ({ page }) => {
    await typeInCorrectedLine(page);
    await choiceAbout(page, 6).getByRole('button', { name: 'Use it for a new line' }).click();
    const form = page.getByRole('form', { name: 'Add a line' });
    await expect(form.getByLabel(LINE_TEXT)).toBeFocused();
    await expect(form.getByLabel('Topic')).toHaveValue('food');
    await save(page).click();
    await expect(sheetLines(page)).toHaveCount(11);
    await expect(sheetLines(page).nth(5)).toContainText(CORRECTED);
    await expect(sheetLines(page).last()).toContainText(TYPED);
  });

  test('can stay, without what was typed', async ({ page }) => {
    await typeInCorrectedLine(page);
    await choiceAbout(page, 6).getByRole('button', { name: 'Drop it and keep the line' }).click();
    await expect(sheetLines(page).nth(5)).toBeFocused();
    await expect(sheetLines(page).nth(5)).toContainText(CORRECTED);
    await expect(choiceAbout(page, 6)).toHaveCount(0);
  });

  test('keeps the topic that another tab gave it', async ({ page }) => {
    await openSample(page);
    await editLine(page, 6, TYPED);
    await inAnotherTab(page, async (otherTab) => {
      await otherTab.getByRole('button', { name: 'Edit line 6' }).click();
      await lineForm(otherTab, 6).getByLabel('Topic').selectOption('medicines');
      await save(otherTab).click();
      await expect(sheetLines(otherTab).nth(5)).toContainText('Medicines');
    });
    await save(page).click();
    await expect(choiceAbout(page, 6)).toContainText(`The line now${MEALS}Medicines`);
    await choiceAbout(page, 6).getByRole('button', { name: 'Use it for this line' }).click();
    await expect(lineForm(page, 6).getByLabel('Topic')).toHaveValue('medicines');
  });

  test('asks nothing if both typed the same', async ({ page }) => {
    await openSample(page);
    await editLine(page, 6, CORRECTED);
    await inAnotherTab(page, (otherTab) => correctLine(otherTab, 6, CORRECTED));
    await save(page).click();
    await expect(hasChanged(page)).toBeFocused();
    await expect(choiceAbout(page, 6)).toHaveCount(0);
    await expect(lineForm(page, 6)).toHaveCount(0);
  });

  test('asks the same when its form is opened from a problem', async ({ page }) => {
    const [vague, corrected] = ['No heavy lifting.', 'No heavy lifting or pushing.'];
    await openSample(page);
    const problem = page.getByRole('article');
    await page.getByRole('button', { name: /No heavy lifting/ }).first().click();
    await expect(problem).toContainText(vague);
    await sheetLines(page).nth(1).getByRole('button', { name: 'Edit line 2' }).click();
    await lineForm(page, 2).getByLabel(LINE_TEXT).fill('Do not lift your child.');
    await inAnotherTab(page, async (otherTab) => {
      await sheetLines(otherTab).nth(1).getByRole('button', { name: 'Edit line 2' }).click();
      await lineForm(otherTab, 2).getByLabel(LINE_TEXT).fill(corrected);
      await save(otherTab).click();
      await expect(sheetLines(otherTab).nth(1)).toContainText(corrected);
    });
    await save(page).click();
    await expect(choiceAbout(page, 2)).toBeVisible();
    await page.getByRole('button', { name: /No heavy lifting or pushing/ }).first().click();
    await problem.getByRole('button', { name: 'Edit line 2' }).click();
    await expect(problem.getByRole('region', { name: /^Line 2 isn’t what it was/ })).toBeFocused();
    await expect(save(page)).toHaveCount(0);
  });
});

test.describe('A list that changed after a click on “Delete”', () => {
  test('has no question left about its old items', async ({ page }) => {
    await fillIn(page, { surgery: 'tonsil-removal', text: 'At home:\n• Driving\n• Swimming' });
    await check(page);
    await expect(page).toHaveURL(REVIEW_PAGE);
    const line = sheetLines(page).first();
    await line.getByRole('button', { name: 'Delete line 1' }).click();
    await expect(line).toContainText('We found no line about this');
    await inAnotherTab(page, async (otherTab) => {
      const first = sheetLines(otherTab).first();
      await first.getByRole('button', { name: 'Edit line 1' }).click();
      await first.getByLabel(LINE_TEXT).fill(NO_DRIVING);
      await save(otherTab).click();
      await expect(first).toContainText(NO_DRIVING);
    });
    await line.getByRole('button', { name: 'Leave them out' }).click();
    await expect(hasChanged(page)).toBeFocused();
    await expect(line).toContainText(NO_DRIVING);
    await expect(line).not.toContainText('We found no line about this');
  });
});

for (const [device, viewport] of Object.entries(DEVICES)) {
  test.describe(`On a ${device}`, () => {
    test.use({ viewport });

    test('the choice is accessible, and can be made with the keyboard', async ({ page }) => {
      await typeInCorrectedLine(page);
      await expectGoodPage(page);
      await page.keyboard.press('Tab');
      await expect(page.getByRole('button', { name: 'Go to what you typed' })).toBeFocused();
      await page.keyboard.press('Enter');
      await expect(choiceAbout(page, 6)).toBeFocused();
      await expect(choiceAbout(page, 6)).toBeInViewport({ ratio: 1 });
      await pressTabTo(page, page.getByRole('button', { name: 'Use it for a new line' }));
      await page.keyboard.press('Enter');
      const form = page.getByRole('form', { name: 'Add a line' });
      await expect(form.getByLabel(LINE_TEXT)).toBeFocused();
    });
  });
}
