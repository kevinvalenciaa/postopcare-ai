import { expect, Page, test } from '@playwright/test';
import type { DraftReview } from '../src/types/clinicGuide';
import { DEVICES } from './accessibility';
import {
  alert,
  check,
  expectGoodPage,
  fillIn,
  openSample,
  REVIEW_PAGE,
  sheetLines,
} from './clinic';

// The fake model finds mistakes in these lines only. See src/backend/tests/ai_checks.py.
const VAGUE_LINE = 'Don’t overdo it at home.';
const CONTRADICTION =
  'Keep the bandage on until your visit.\nChange the bandage each morning.';
const TORN_DONT =
  'Wound care\nDo\n\nQuestions? Call the office: 402-555-0136\n\nnot put cream near the wound.';
const MAKES_THE_CHECK_FAIL = 'A sheet that no model can check.';

const openProblem = (page: Page) => page.getByRole('article');
const aiCheck = (page: Page) => page.getByRole('region', { name: 'AI check' });
const problemsFoundByAi = (page: Page) =>
  page.getByRole('region', { name: /to settle$/ }).getByText('Found by AI');

async function openPasted(page: Page, text: string) {
  await fillIn(page, { otherSurgery: 'Tonsil removal', text });
  await check(page);
  await expect(page).toHaveURL(REVIEW_PAGE);
}

async function openFinding(page: Page, message: RegExp) {
  await page.getByRole('button', { name: message }).click();
  await expect(openProblem(page)).toBeFocused();
  await expect(openProblem(page)).toContainText('Found by AI');
}

/** From now on, adding a line gets a guide whose problems have no passages. */
async function leaveOutPassages(page: Page) {
  await page.route('**/lines', async (route) => {
    const response = await route.fetch();
    const review: DraftReview = await response.json();
    const problems = review.problems.map((problem) => ({ ...problem, passages: [] }));
    await route.fulfill({ response, json: { ...review, problems } });
  });
}

async function addLine(page: Page, text: string) {
  await page.getByRole('button', { name: 'Add a line' }).click();
  const form = page.getByRole('form', { name: 'Add a line' });
  await form.getByLabel('What patients will read').fill(text);
  await form.getByRole('button', { name: 'Save', exact: true }).click();
  await expect(sheetLines(page).last()).toContainText(text);
}

test.describe('What AI finds', () => {
  test('shows the line beside the part of the sheet it comes from', async ({ page }) => {
    await openPasted(page, TORN_DONT);

    await openFinding(page, /may be only a part of what your sheet says/);

    const line = openProblem(page).getByRole('region', { name: 'Patients read under “Do”' });
    await expect(line.locator('mark')).toHaveText('Do: not put cream');
    const sheet = openProblem(page).getByRole('region', { name: 'Your sheet says' });
    await expect(sheet).toContainText('Questions? Call the office: 402-555-0136');
    await expect(sheet.locator('mark')).toHaveText('not put cream near the wound');
  });

  test('shows two lines that contradict each other side by side', async ({ page }) => {
    await openPasted(page, CONTRADICTION);

    await openFinding(page, /may contradict each other/);

    await expect(openProblem(page).locator('mark')).toHaveText(['until your visit', 'each morning']);
  });

  test('is gone once its line is changed', async ({ page }) => {
    await openPasted(page, VAGUE_LINE);
    await openFinding(page, /“Don’t overdo it”/);

    await openProblem(page).getByRole('button', { name: 'Edit line 1' }).click();
    await openProblem(page).getByLabel('What patients will read').fill('Rest for 2 days.');
    await openProblem(page).getByRole('button', { name: 'Save', exact: true }).click();

    await expect(problemsFoundByAi(page)).toHaveCount(0);
  });

  test('is gone once its line has other capitals, because it lost its basis', async ({ page }) => {
    await openPasted(page, TORN_DONT);
    await openFinding(page, /may be only a part of what your sheet says/);

    await openProblem(page).getByRole('button', { name: /^Edit line/ }).click();
    await openProblem(page)
      .getByLabel('What patients will read')
      .fill('DO: not put cream near the wound.');
    await openProblem(page).getByRole('button', { name: 'Save', exact: true }).click();

    await expect(aiCheck(page)).toContainText('AI hasn’t checked 1 new or changed line.');
    await expect(problemsFoundByAi(page)).toHaveCount(0);
  });

  test('stays on the page when its basis is missing', async ({ page }) => {
    await openPasted(page, TORN_DONT);
    await openFinding(page, /may be only a part of what your sheet says/);
    await leaveOutPassages(page);

    await addLine(page, 'Drink water.');

    await expect(openProblem(page)).toContainText('Found by AI');
    await expect(openProblem(page).getByRole('region', { name: /^Patients read/ })).toBeVisible();
    await expect(openProblem(page).getByRole('region', { name: 'Your sheet says' })).toHaveCount(0);
  });

  test('can be kept as it is', async ({ page }) => {
    await openPasted(page, VAGUE_LINE);
    await openFinding(page, /“Don’t overdo it”/);

    await openProblem(page).getByRole('button', { name: 'Keep as it is' }).click();

    await expect(problemsFoundByAi(page)).toHaveCount(0);
    await expect(page.getByRole('region', { name: 'Your changes' })).toContainText('Kept as it is');
  });
});

test.describe('The AI check', () => {
  test('covers a new line once it runs again', async ({ page }) => {
    await openPasted(page, 'Drink water.');
    await expect(aiCheck(page)).toContainText('AI checked every line.');
    await addLine(page, VAGUE_LINE);
    await expect(aiCheck(page)).toContainText('AI hasn’t checked 1 new or changed line.');

    await aiCheck(page).getByRole('button', { name: 'Check again' }).click();

    await expect(aiCheck(page)).toBeFocused();
    await expect(aiCheck(page)).toContainText('AI checked every line.');
    await expect(problemsFoundByAi(page)).toHaveCount(1);
  });

  test('says that it didn’t run, and the guide opens anyway', async ({ page }) => {
    await openPasted(page, MAKES_THE_CHECK_FAIL);

    await expect(aiCheck(page)).toContainText('The AI check didn’t run: the AI service had a problem.');
    await expect(aiCheck(page)).toContainText('Only the app’s own rules have checked this guide.');
  });

  test('says why when it fails again', async ({ page }) => {
    await openPasted(page, MAKES_THE_CHECK_FAIL);

    await aiCheck(page).getByRole('button', { name: 'Check with AI' }).click();

    await expect(alert(page, 'The AI check didn’t run')).toContainText('The AI service had a problem.');
  });

  test('doesn’t run on the sample sheet unless it is asked for', async ({ page }) => {
    await openSample(page);
    await expect(aiCheck(page)).toContainText('No AI has checked this guide.');
  });
});

for (const [device, viewport] of Object.entries(DEVICES)) {
  test.describe(`On a ${device}`, () => {
    test.use({ viewport });

    test('a finding is accessible', async ({ page }) => {
      await openPasted(page, TORN_DONT);
      await openFinding(page, /may be only a part of what your sheet says/);
      await expectGoodPage(page);
    });
  });
}
