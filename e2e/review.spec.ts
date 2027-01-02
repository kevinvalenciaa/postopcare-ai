import { expect, Locator, Page, Route, test } from '@playwright/test';
import { DEVICES } from './accessibility';
import {
  alert,
  check,
  choiceAbout,
  editLine,
  expectGoodPage,
  fillIn,
  holdRequest,
  inAnotherTab,
  LINE_TEXT,
  openSample,
  REVIEW_PAGE,
  sheetLines,
  turnModelOff,
  writeLine,
} from './clinic';
import { DEMO_BANNER, joined, printedPages, withoutSpaces } from './printout';
import { MAY_FREEZE } from './tags';

const BLEEDING_LINE = 'Call us right away if there is bleeding around your cuts.';
const COMPANY_LINE = 'Have someone stay with you for the first 24 hours after surgery.';
const WALKING_LINE = 'Get exercise a few times a day. Walking is good.';
const NEW_LIMIT = 'Don’t lift more than 10 lb for 2 weeks.';
const OTHER_NUMBER_LINE = 'Call our office at 555-0142.';
const OTHER_NUMBER =
  '“Call our office at 555-0142.” gives 555-0142, which isn’t the daytime or the after-hours number.';
const DATED_LINE = 'Come back on March 3, 2027.';
const PASS_OUT_LINE = 'Call 911 if you pass out or can’t wake up fully.';

const UNCLEAR_FEVER = /not what temperature counts as one/;

const LINE_GROUP_API = '**/api/guides/line-group';

/** The problem that is open. */
const openProblem = (page: Page) => page.getByRole('article');
const problems = (page: Page) =>
  page.getByRole('region', { name: /to settle$/ }).getByRole('heading', { level: 3 });
const problemsLeft = (page: Page) =>
  page.getByRole('region', { name: 'Approve' }).getByRole('status');
const approveButton = (page: Page) => page.getByRole('button', { name: 'Approve', exact: true });
const changes = (page: Page) => page.getByRole('region', { name: 'Your changes' });
const suggestions = (page: Page) => page.getByRole('region', { name: /^Suggested lines/ });
const suggestion = (page: Page, text: string) =>
  suggestions(page).getByRole('listitem', { name: text });

async function openProblemAbout(page: Page, message: string | RegExp) {
  if (!(await openProblem(page).getByRole('heading', { name: message }).isVisible())) {
    await problems(page).getByRole('button', { name: message }).click();
  }
  await expect(openProblem(page)).toBeFocused();
}

async function openAnotherProblem(page: Page) {
  await problems(page).getByRole('button').first().click();
  await expect(openProblem(page)).toBeFocused();
}

async function rewordInAnotherTab(page: Page, number: number, text: string) {
  await inAnotherTab(page, async (otherTab) => {
    await editLine(otherTab, number, text);
    await otherTab.getByRole('button', { name: 'Save', exact: true }).click();
    await expect(sheetLines(otherTab).nth(number - 1)).toContainText(text);
    await expect(otherTab.getByRole('form', { name: `Edit line ${number}` })).toHaveCount(0);
  });
}

async function openProblemAboutStairs(page: Page) {
  await openSample(page);
  await openProblemAbout(page, /Avoid stairs/);
}

async function openVagueLimit(page: Page) {
  await openSample(page);
  await openProblemAbout(page, /No heavy lifting/);
}

async function giveTime(page: Page, number: string, unit: string) {
  await openProblem(page).getByLabel('Number', { exact: true }).fill(number);
  await openProblem(page).getByLabel('Unit').selectOption(unit);
}

async function setLiftingLimit(page: Page) {
  await openProblem(page).getByLabel('The most they may lift').fill('10');
  await giveTime(page, '2', 'weeks');
  await openProblem(page).getByRole('button', { name: 'Save this line' }).click();
}

/** Settles the sample's four problems, and leaves every other suggested line unanswered. */
async function settleSample(page: Page) {
  await openProblem(page).getByRole('button', { name: 'Add this line' }).click();
  await openProblem(page).getByRole('radio', { name: '2 days' }).check();
  await openProblem(page).getByRole('button', { name: 'Save 2 lines' }).click();
  await expect(openProblem(page)).toContainText('No heavy lifting.');
  await setLiftingLimit(page);
  await openProblem(page).getByRole('button', { name: 'Keep as our own rule' }).click();
  await expect(problemsLeft(page)).toHaveText('No problems left');
}

async function approveSample(page: Page) {
  await openSample(page);
  await settleSample(page);
  await approveButton(page).click();
  await expect(page.getByText('Version 1 is approved and locked')).toBeVisible();
}

/** Every line of the sheet gets its own line in the guide, under "Other". */
async function rewordFeverLimit(page: Page, text: string, limit = 'Call us if you have a fever.') {
  await openPasted(page, limit);
  await openProblemAbout(page, UNCLEAR_FEVER);
  await openProblem(page).getByLabel('Temperature').fill('101');
  await openProblem(page).getByRole('button', { name: 'Change the wording' }).click();
  await openProblem(page).getByLabel('Patients will read').fill(text);
}

async function openPasted(page: Page, text: string) {
  await fillIn(page, { surgery: 'tonsil-removal', text });
  await check(page);
  await expect(page).toHaveURL(REVIEW_PAGE);
}

async function openOtherNumber(page: Page) {
  await fillIn(page, { surgery: 'tonsil-removal', text: OTHER_NUMBER_LINE });
  await page.getByLabel('Daytime phone').fill('402-555-0136');
  await page.getByLabel('After-hours phone').fill('402-555-0137');
  await check(page);
  await expect(page).toHaveURL(REVIEW_PAGE);
  await openProblemAbout(page, OTHER_NUMBER);
}

test.describe('From the home page to the patient, without a key', () => {
  test('every answer reaches the screens it belongs on, and no other line does', MAY_FREEZE, async ({
    page,
  }) => {
    await turnModelOff(page);
    await openSample(page);
    await settleSample(page);
    await suggestion(page, COMPANY_LINE).getByRole('button', { name: 'Add' }).click();
    await expect(suggestion(page, COMPANY_LINE)).toContainText('Added');
    await suggestion(page, WALKING_LINE).getByRole('button', { name: 'Skip' }).click();
    await expect(suggestion(page, WALKING_LINE)).toContainText('Skipped');
    const notAdded = await suggestions(page)
      .getByRole('listitem')
      .filter({ has: page.getByRole('button', { name: 'Add' }) })
      .evaluateAll((items) =>
        items.map((item) => document.getElementById(`${item.id}-text`)!.textContent!)
      );
    expect(notAdded).toContain(WALKING_LINE);
    expect(notAdded.length).toBeGreaterThan(4);

    await approveButton(page).click();
    await page.getByRole('link', { name: 'Open the patient page' }).click();
    await expect(page.getByRole('heading', { name: 'After your surgery' })).toBeVisible();

    const belongOn = {
      '#today': [NEW_LIMIT, COMPANY_LINE],
      '#help': [BLEEDING_LINE],
      '#guide': [NEW_LIMIT, COMPANY_LINE, BLEEDING_LINE],
    };
    for (const [screen, lines] of Object.entries(belongOn)) {
      await page.goto(`${new URL(page.url()).pathname}${screen}`);
      const shown = await page.getByRole('main').innerText();
      for (const line of lines) expect(shown).toContain(line);
      for (const line of [...notAdded, 'No heavy lifting.']) expect(shown).not.toContain(line);
    }
    const printout = joined(await printedPages(page));
    for (const line of belongOn['#guide']) expect(printout).toContain(withoutSpaces(line));
    for (const line of notAdded) expect(printout).not.toContain(withoutSpaces(line));
    expect((await printedPages(page))[0]).toContain(withoutSpaces(DEMO_BANNER));
  });
});

test.describe('The problems', () => {
  test('are one row each, with the riskiest open', async ({ page }) => {
    await openSample(page);
    await expect(problems(page)).toHaveText([
      'No line says to call the clinic for bleeding.',
      '2 lines give different times for getting the cuts wet: “24 hours” and “2 days”.',
      '“No heavy lifting.” doesn’t say how many pounds or when the limit ends.',
      'No source we loaded sets a limit on this: “Avoid stairs for 2 days.”',
    ]);
    await expect(openProblem(page)).toHaveCount(1);
    await expect(openProblem(page)).toContainText('No line says to call the clinic for bleeding.');
  });

  test('open the next one with the focus on it, and count down', async ({ page }) => {
    await openSample(page);
    await expect(problemsLeft(page)).toHaveText('4 problems left');
    await openProblem(page).getByRole('button', { name: 'Not needed' }).click();
    await expect(problemsLeft(page)).toHaveText('3 problems left');
    await expect(openProblem(page)).toContainText('2 lines give different times');
    await expect(openProblem(page)).toBeFocused();
  });

  test('can be settled in any order', async ({ page }) => {
    await openSample(page);
    await openProblemAbout(page, /Avoid stairs/);
    await expect(openProblem(page)).toHaveCount(1);
    await openProblem(page).getByRole('button', { name: 'Keep as our own rule' }).click();
    await expect(problems(page)).toHaveCount(3);
  });

  test('open with their message in view on a phone', async ({ page }) => {
    await page.setViewportSize(DEVICES.phone);
    await openVagueLimit(page);
    await expect(openProblem(page).getByRole('heading', { level: 3 })).toBeInViewport();
    await openProblem(page).getByRole('button', { name: 'Keep as it is' }).click();
    await expect(openProblem(page)).toContainText('No line says to call the clinic for bleeding.');
    await expect(openProblem(page).getByRole('heading', { level: 3 })).toBeInViewport();
  });

  test('show the part of a source about the subject, and the rest on request', async ({ page }) => {
    await openSample(page);
    const card = openProblem(page);
    await expect(card).toContainText('bleeding or pus or redness around your wounds');
    await expect(card.getByText('Past its review date')).toBeVisible();
    const whole = card.locator('details blockquote').first();
    await expect(whole).toBeHidden();
    await card.getByText('Show the whole passage').first().click();
    await expect(whole).toBeVisible();
  });

  test('say when published sources disagree', async ({ page }) => {
    await openSample(page);
    await openProblemAbout(page, /2 lines give different times/);
    await expect(openProblem(page)).toContainText(
      'Published sources disagree on this: When can they first shower?'
    );
  });

  test('link to their line, and back', async ({ page }) => {
    await openVagueLimit(page);
    await openProblem(page).getByRole('link', { name: 'Line 2' }).focus();
    await page.keyboard.press('Enter');
    const line = sheetLines(page).nth(1);
    await expect(line).toBeFocused();
    await sheetLines(page).nth(2).getByRole('button', { name: 'Problem: No source' }).click();
    await expect(openProblem(page)).toContainText('Avoid stairs for 2 days.');
    await expect(openProblem(page)).toBeFocused();
  });
});

test.describe('A missing warning sign', () => {
  test('is settled with the suggested line', async ({ page }) => {
    await openSample(page);
    await openProblem(page).getByRole('button', { name: 'Add this line' }).click();
    await expect(problems(page)).toHaveCount(3);
    await expect(sheetLines(page).last()).toContainText(BLEEDING_LINE);
    await expect(suggestion(page, BLEEDING_LINE)).toContainText('Added');
  });

  test('is settled with a line of your own, already in the right group', async ({ page }) => {
    await openSample(page);
    await openProblem(page).getByRole('button', { name: 'Write your own line' }).click();
    const form = page.getByRole('form', { name: 'Write a line' });
    await expect(form.getByLabel('What patients will read')).toBeFocused();
    await expect(form.getByLabel('Topic')).toHaveValue('bleeding');
    await expect(form.getByRole('radio', { name: 'Call us' })).toBeChecked();
    await form.getByLabel('What patients will read').fill('Call us if your cuts keep bleeding.');
    await form.getByRole('button', { name: 'Save' }).click();
    await expect(problems(page)).toHaveCount(3);
    await expect(sheetLines(page).last()).toContainText('Bleeding · Call us');
  });

  test('can be marked as not needed', async ({ page }) => {
    await openSample(page);
    await openProblem(page).getByRole('button', { name: 'Not needed' }).click();
    await expect(changes(page)).toContainText('No line says to call the clinic for bleeding.');
  });
});

test('a missing phone number is typed in, and can’t be skipped', async ({ page }) => {
  await openPasted(page, 'Drink plenty of water.');
  await openProblemAbout(page, 'The guide has no daytime or after-hours phone number.');
  await expect(openProblem(page).getByRole('button')).toHaveText(['Save the numbers']);
  await openProblem(page).getByLabel('Daytime phone').fill('402-555-0136');
  await openProblem(page).getByLabel('After-hours phone').fill('402-555-0137');
  await openProblem(page).getByRole('button', { name: 'Save the numbers' }).click();
  await expect(problems(page).filter({ hasText: 'phone number' })).toHaveCount(0);
  await expect(page.getByText('402-555-0137')).toBeVisible();
});

test.describe('A vague limit', () => {
  test('starts with empty boxes', async ({ page }) => {
    await openVagueLimit(page);
    await expect(openProblem(page).getByLabel('The most they may lift')).toHaveValue('');
    await expect(openProblem(page).getByLabel('Number', { exact: true })).toHaveValue('');
    await expect(openProblem(page).getByLabel('Unit')).toHaveValue('');
  });

  test('shows the finished line before it is saved', async ({ page }) => {
    await openVagueLimit(page);
    await openProblem(page).getByLabel('The most they may lift').fill('10');
    await giveTime(page, '2', 'weeks');
    await expect(openProblem(page).getByText('Patients will read:').locator('..')).toContainText(
      NEW_LIMIT
    );
    await expect(sheetLines(page).nth(1)).toContainText('No heavy lifting.');
    await openProblem(page).getByRole('button', { name: 'Save this line' }).click();
    await expect(sheetLines(page).nth(1)).toContainText(NEW_LIMIT);
    await expect(sheetLines(page).nth(1)).toContainText('Day of surgery to 13 days after surgery');
  });

  test('can still be reworded before it is saved', async ({ page }) => {
    await openVagueLimit(page);
    await openProblem(page).getByLabel('The most they may lift').fill('10');
    await giveTime(page, '1', 'weeks');
    await openProblem(page).getByRole('button', { name: 'Change the wording' }).click();
    const wording = openProblem(page).getByLabel('Patients will read');
    await expect(wording).toHaveValue('Don’t lift more than 10 lb for 1 week.');
    await wording.fill('Lift nothing over 10 lb for 1 week.');
    await openProblem(page).getByRole('button', { name: 'Save this line' }).click();
    await expect(sheetLines(page).nth(1)).toContainText('Lift nothing over 10 lb for 1 week.');
  });

  test('is not saved with a box empty', async ({ page }) => {
    await openVagueLimit(page);
    await openProblem(page).getByRole('button', { name: 'Save this line' }).click();
    await expect(openProblem(page).getByLabel('The most they may lift')).toBeFocused();
    await expect(problems(page)).toHaveCount(4);
  });

  for (const typed of ['1e1', '010', '0', '-5', '501', '10.5']) {
    test(`takes plain numbers only, not ${typed}`, async ({ page }) => {
      await openVagueLimit(page);
      const box = openProblem(page).getByLabel('The most they may lift');
      await box.pressSequentially(typed);
      await giveTime(page, '2', 'weeks');
      await openProblem(page).getByRole('button', { name: 'Save this line' }).click();
      await expect(box).toBeFocused();
      await expect(openProblem(page)).toContainText('Don’t lift more than ___ for 2 weeks.');
      await expect(sheetLines(page).nth(1)).toContainText('No heavy lifting.');
    });
  }

  for (const [number, unit] of [
    ['365', 'months'],
    ['105', 'weeks'],
    ['1e1', 'days'],
  ]) {
    test(`takes no time that nobody can mean, such as ${number} ${unit}`, async ({ page }) => {
      await openVagueLimit(page);
      await openProblem(page).getByLabel('The most they may lift').fill('10');
      await giveTime(page, number, unit);
      await openProblem(page).getByRole('button', { name: 'Save this line' }).click();
      await expect(openProblem(page).getByLabel('Number', { exact: true })).toBeFocused();
      await expect(openProblem(page)).toContainText('Don’t lift more than 10 lb for ___.');
    });
  }

  test('of time takes a length', async ({ page }) => {
    await openPasted(page, 'Don’t drive for a while.');
    await openProblemAbout(page, /Don’t drive for a while/);
    await giveTime(page, '10', 'days');
    await openProblem(page).getByRole('button', { name: 'Save this line' }).click();
    await expect(sheetLines(page).first()).toContainText('Don’t drive for 10 days.');
  });

  test('of a fever takes a temperature', async ({ page }) => {
    await openPasted(page, 'Call us if you have a fever.');
    await openProblemAbout(page, /not what temperature counts as one/);
    await openProblem(page).getByLabel('Temperature').fill('101');
    await openProblem(page).getByRole('button', { name: 'Save this line' }).click();
    await expect(sheetLines(page).first()).toContainText('Call us if you have a fever over 101°F.');
  });
});

test.describe('Two lines with different amounts', () => {
  test.beforeEach(async ({ page }) => {
    await openSample(page);
    await openProblemAbout(page, /2 lines give different times/);
  });

  test('both get the amount that is picked', async ({ page }) => {
    await openProblem(page).getByRole('radio', { name: '24 hours' }).check();
    await openProblem(page).getByRole('button', { name: 'Save 2 lines' }).click();
    await expect(sheetLines(page).nth(0)).toContainText('You may shower after 24 hours.');
    await expect(sheetLines(page).nth(4)).toContainText('Keep the cuts dry for 24 hours.');
  });

  test('both get another amount', async ({ page }) => {
    await openProblem(page).getByRole('radio', { name: 'Another amount' }).check();
    await giveTime(page, '3', 'days');
    await openProblem(page).getByRole('button', { name: 'Save 2 lines' }).click();
    await expect(sheetLines(page).nth(0)).toContainText('You may shower after 3 days.');
    await expect(sheetLines(page).nth(4)).toContainText('Keep the cuts dry for 3 days.');
  });

  test('can both be right', async ({ page }) => {
    await openProblem(page).getByRole('button', { name: 'Both are right' }).click();
    await expect(changes(page)).toContainText('Both are right');
    await expect(problems(page)).toHaveCount(3);
  });
});

test.describe('A line without a published source', () => {
  test.beforeEach(async ({ page }) => {
    await openSample(page);
    await openProblemAbout(page, /Avoid stairs/);
  });

  test('can stay as your own rule', async ({ page }) => {
    await openProblem(page).getByRole('button', { name: 'Keep as our own rule' }).click();
    await expect(changes(page)).toContainText('Kept as our own rule');
  });

  test('can be edited', async ({ page }) => {
    await openProblem(page).getByRole('button', { name: 'Edit line 3' }).click();
    const form = page.getByRole('form', { name: 'Edit line 3' });
    await form.getByLabel('What patients will read').fill('Take the stairs slowly.');
    await form.getByRole('button', { name: 'Save' }).click();
    await expect(sheetLines(page).nth(2)).toContainText('Take the stairs slowly.');
    await expect(problems(page).filter({ hasText: 'Avoid stairs' })).toHaveCount(0);
  });

  test('can be deleted, and the page says that this leaves a gap', async ({ page }) => {
    await openProblem(page).getByRole('button', { name: 'Delete line 3' }).click();
    await expect(problemsLeft(page)).toContainText('4 problems left');
    await expect(problemsLeft(page)).toContainText(
      'New problem: No line is about how active to be.'
    );
  });
});

test.describe('A blank', () => {
  test.beforeEach(async ({ page }) => {
    await openPasted(page, 'See Dr. ____ in 2 weeks.');
    await openProblemAbout(page, /blank/i);
  });

  test('can’t be kept', async ({ page }) => {
    await expect(openProblem(page).getByRole('button')).toHaveText(['Edit', 'Delete']);
  });

  test('is filled in', async ({ page }) => {
    await openProblem(page).getByRole('button', { name: 'Edit line 1' }).click();
    await openProblem(page)
      .getByLabel('What patients will read')
      .fill('See Dr. Okafor in 2 weeks.');
    await openProblem(page).getByRole('button', { name: 'Save' }).click();
    await expect(sheetLines(page).first()).toContainText('See Dr. Okafor in 2 weeks.');
    await expect(problems(page).filter({ hasText: /blank/i })).toHaveCount(0);
  });

  test('goes away with its line', async ({ page }) => {
    await openProblem(page).getByRole('button', { name: 'Delete line 1' }).click();
    await expect(sheetLines(page)).toHaveCount(0);
    await expect(problems(page).filter({ hasText: /blank/i })).toHaveCount(0);
  });
});

test.describe('A table that lost its columns', () => {
  test.beforeEach(async ({ page }) => {
    await openPasted(page, "DO DON'T\nRest often Lift a child\nUse a walker Climb ladders");
    await openProblemAbout(page, /lost its columns/);
  });

  test('can’t be kept', async ({ page }) => {
    await expect(openProblem(page).getByRole('button')).toHaveText(['Write out', 'Delete']);
  });

  test('says nothing about published sources', async ({ page }) => {
    await expect(openProblem(page)).not.toContainText('published source');
  });

  test('is written out as what is OK and what isn’t', async ({ page }) => {
    await openProblem(page).getByRole('button', { name: 'Write out line 1' }).click();
    await openProblem(page)
      .getByLabel(LINE_TEXT)
      .fill('Rest often, and use a walker.\nDo not lift a child or climb ladders.');
    await openProblem(page).getByRole('button', { name: 'Save lines' }).click();
    await expect(sheetLines(page).last()).toContainText('Do not lift a child or climb ladders.');
    await expect(problems(page).filter({ hasText: /lost its columns/ })).toHaveCount(0);
  });

  test('goes away with its line', async ({ page }) => {
    await openProblem(page).getByRole('button', { name: 'Delete line 1' }).click();
    await openProblem(page).getByRole('button', { name: 'Leave them out' }).click();
    await expect(sheetLines(page)).toHaveCount(0);
    await expect(problems(page).filter({ hasText: /lost its columns/ })).toHaveCount(0);
  });
});

test.describe('A table that kept its columns', () => {
  test.beforeEach(async ({ page }) => {
    await openPasted(page, 'Activity\tWeeks 1 to 2\tWeeks 3 to 6\nDriving\tNo\tYes');
    await openProblemAbout(page, /Patients can’t read this table as it is/);
  });

  test('has every answer below its heading', async ({ page }) => {
    await expectAnswerBelowItsHeading(sheetLines(page).getByRole('table'));
    await expectAnswerBelowItsHeading(openProblem(page).getByRole('table'));
  });

  test('is still a table in the changes', async ({ page }) => {
    await openProblem(page).getByRole('button', { name: 'Write out line 1' }).click();
    await openProblem(page).getByLabel(LINE_TEXT).fill('Do not drive for 2 weeks.');
    await openProblem(page).getByRole('button', { name: 'Save lines' }).click();
    await expect(changes(page)).toContainText('Do not drive for 2 weeks.');
    await expectAnswerBelowItsHeading(changes(page).getByRole('table'));
  });
});

async function expectAnswerBelowItsHeading(table: Locator) {
  const heading = await table.getByRole('cell', { name: 'Weeks 3 to 6' }).boundingBox();
  const answer = await table.getByRole('cell', { name: 'Yes' }).boundingBox();
  expect(answer?.x).toBe(heading?.x);
}

test.describe('A phone number that isn’t one of the clinic’s two', () => {
  test.beforeEach(async ({ page }) => {
    await openOtherNumber(page);
  });

  test('is settled by editing the line', async ({ page }) => {
    await openProblem(page).getByRole('button', { name: 'Edit line 1' }).click();
    await openProblem(page)
      .getByLabel('What patients will read')
      .fill('Call our office at (402) 555-0136.');
    await openProblem(page).getByRole('button', { name: 'Save', exact: true }).click();
    await expect(problems(page).filter({ hasText: '555-0142' })).toHaveCount(0);
  });

  test('is settled by changing the two numbers', async ({ page }) => {
    await expect(openProblem(page)).toContainText('Daytime phone:402-555-0136');
    await openProblem(page).getByRole('button', { name: 'Change the numbers' }).click();
    await expect(page.getByRole('form', { name: 'Phone numbers' })).toBeFocused();
    await page.getByLabel('Daytime phone').fill('402-555-0142');
    await openProblem(page).getByRole('button', { name: 'Save the numbers' }).click();
    await expect(problems(page).filter({ hasText: '555-0142' })).toHaveCount(0);
    await expect(openProblem(page)).toBeFocused();
  });

  test('can be kept, up to the patient page', MAY_FREEZE, async ({ page }) => {
    await openProblem(page).getByRole('button', { name: 'Keep as it is' }).click();
    await expect(changes(page)).toContainText(OTHER_NUMBER);
    for (let left = await problems(page).count(); left > 0; left--) {
      await openProblem(page).getByRole('button', { name: 'Not needed' }).click();
      await expect(problems(page)).toHaveCount(left - 1);
    }
    await approveButton(page).click();
    await page.getByRole('link', { name: 'Open the patient page' }).click();
    await expect(page.getByText(OTHER_NUMBER_LINE).first()).toBeVisible();
  });
});

test.describe('Any other problem', () => {
  const FOREIGN_LINE = 'Take paracetamol for pain.';

  test.beforeEach(async ({ page }) => {
    await openPasted(page, FOREIGN_LINE);
    await openProblemAbout(page, /paracetamol/);
  });

  test('is settled by editing the line', async ({ page }) => {
    await openProblem(page).getByRole('button', { name: 'Edit line 1' }).click();
    await openProblem(page)
      .getByLabel('What patients will read')
      .fill('Take acetaminophen for pain.');
    await openProblem(page).getByRole('button', { name: 'Save' }).click();
    await expect(problems(page).filter({ hasText: 'paracetamol' })).toHaveCount(0);
  });

  test('is settled by deleting the line', async ({ page }) => {
    await openProblem(page).getByRole('button', { name: 'Delete line 1' }).click();
    await expect(problems(page).filter({ hasText: 'paracetamol' })).toHaveCount(0);
  });

  test('can be kept as it is', async ({ page }) => {
    await openProblem(page).getByRole('button', { name: 'Keep as it is' }).click();
    await expect(problems(page).filter({ hasText: 'paracetamol' })).toHaveCount(0);
    await expect(sheetLines(page).first()).toContainText(FOREIGN_LINE);
  });
});

test.describe('The sheet', () => {
  test('takes a new line', async ({ page }) => {
    await openSample(page);
    await page.getByRole('button', { name: 'Add a line' }).click();
    const form = page.getByRole('form', { name: 'Add a line' });
    await form.getByLabel('What patients will read').fill('Some soreness is normal.');
    await form.getByLabel('Topic').selectOption('Pain');
    await form.getByRole('radio', { name: 'Usually normal' }).check();
    await form.getByRole('button', { name: 'Save' }).click();
    await expect(sheetLines(page).last()).toContainText('Some soreness is normal.');
    await expect(sheetLines(page).last()).toContainText('Pain · Usually normal');
    await expect(sheetLines(page).last()).toBeFocused();
  });

  test('shows the group that the words give, before a line is saved', async ({ page }) => {
    await openSample(page);
    await writeLine(page, PASS_OUT_LINE);
    const form = page.getByRole('form', { name: 'Add a line' });
    await expect(form.getByRole('radio', { name: 'Call 911' })).toBeChecked();
    await expect(form.getByRole('radio', { name: 'Plain advice' })).toBeDisabled();
    await expect(form).toContainText('These words send patients to 911');
    await form.getByRole('button', { name: 'Save' }).click();
    await expect(sheetLines(page).last()).toContainText('Other · Call 911');
  });

  test('puts a typed “Call 911” line on Get help', MAY_FREEZE, async ({ page }) => {
    await openSample(page);
    await settleSample(page);
    await writeLine(page, PASS_OUT_LINE);
    await page.getByRole('button', { name: 'Save', exact: true }).click();
    await expect(sheetLines(page).last()).toContainText(PASS_OUT_LINE);
    await approveButton(page).click();
    await page.getByRole('link', { name: 'Open the patient page' }).click();
    await page.getByRole('link', { name: 'Get help' }).click();
    await expect(page.getByRole('main')).toContainText(PASS_OUT_LINE);
  });

  test('moves an edited line up when its new words ask for it', async ({ page }) => {
    await openSample(page);
    await editLine(page, 6, PASS_OUT_LINE);
    const form = page.getByRole('form', { name: 'Edit line 6' });
    await expect(form.getByRole('radio', { name: 'Call 911' })).toBeChecked();
    await form.getByRole('button', { name: 'Save' }).click();
    await expect(form).toHaveCount(0);
    await expect(sheetLines(page).nth(5)).toContainText('Food and drink · Call 911');
  });

  test.describe('whose new words send nobody for help', () => {
    const NEW_WORDS = 'Walk every day.';
    const form = (page: Page) => page.getByRole('form', { name: 'Edit line 1' });
    const chosenGroup = (page: Page) => form(page).getByRole('radio', { checked: true });

    test.beforeEach(async ({ page }) => {
      await openPasted(page, 'Call 911 if you have chest pain.');
      await editLine(page, 1, NEW_WORDS);
    });

    test('asks for its group before it is saved', async ({ page }) => {
      await expect(form(page)).toContainText(
        'We can’t tell from these words whether patients should get help. The line was under “Call 911”.'
      );
      await expect(chosenGroup(page)).toHaveCount(0);
      await expectGoodPage(page);
      await form(page).getByRole('button', { name: 'Save' }).click();
      await expect(form(page).getByRole('radio', { name: 'Call 911' })).toBeFocused();
      await page.keyboard.press('ArrowUp');
      await expect(form(page).getByRole('radio', { name: 'Plain advice' })).toBeChecked();
      await page.keyboard.press('Enter');
      await expect(form(page)).toHaveCount(0);
      await expect(sheetLines(page).first()).toContainText(NEW_WORDS);
      await expect(sheetLines(page).first()).not.toContainText('Call 911');
    });

    test('can stay in its group', async ({ page }) => {
      await expect(chosenGroup(page)).toHaveCount(0);
      await form(page).getByRole('radio', { name: 'Call 911' }).check();
      await form(page).getByRole('button', { name: 'Save' }).click();
      await expect(form(page)).toHaveCount(0);
      await expect(sheetLines(page).first()).toContainText('Other · Call 911');
    });

    test('has its group back when an undo makes it urgent again', async ({ page }) => {
      await form(page).getByRole('radio', { name: 'Plain advice' }).check();
      await form(page).getByRole('button', { name: 'Save' }).click();
      await editLine(page, 1, 'Walk twice a day.');
      await expect(form(page).getByRole('radio', { name: 'Plain advice' })).toBeChecked();
      await changes(page).getByRole('button', { name: /^Undo/ }).click();
      await choiceAbout(page, 1).getByRole('button', { name: 'Use it for this line' }).click();
      await expect(form(page)).toContainText('The line was under “Call 911”. Choose where it goes');
      await expect(chosenGroup(page)).toHaveCount(0);
    });

    test('has its group back when the words send for help again', async ({ page }) => {
      await expect(chosenGroup(page)).toHaveCount(0);
      await form(page).getByLabel(LINE_TEXT).fill('Call 911 if you have bad chest pain.');
      await expect(form(page).getByRole('radio', { name: 'Call 911' })).toBeChecked();
    });
  });

  test('is not saved under its old group before the page could ask', async ({ page }) => {
    await page.route(LINE_GROUP_API, () => {}); // never answers
    await openPasted(page, 'Call 911 if you have chest pain.');
    await editLine(page, 1, 'Walk every day.');
    const form = page.getByRole('form', { name: 'Edit line 1' });
    await form.getByRole('button', { name: 'Save' }).click();
    await expect(alert(page, 'We couldn’t save this')).toContainText('Choose a group for the line');
    await form.getByRole('radio', { name: 'Plain advice' }).check();
    await form.getByRole('button', { name: 'Save' }).click();
    await expect(form).toHaveCount(0);
    await expect(sheetLines(page).first()).toContainText('Walk every day.');
  });

  test('can keep its old group after it was refused', async ({ page }) => {
    await page.route(LINE_GROUP_API, () => {}); // never answers
    await openPasted(page, 'Call 911 if you have chest pain.');
    await editLine(page, 1, 'Walk every day.');
    const form = page.getByRole('form', { name: 'Edit line 1' });
    await form.getByRole('button', { name: 'Save' }).click();
    await expect(alert(page, 'We couldn’t save this')).toBeVisible();
    await expect(form.getByRole('radio', { checked: true })).toHaveCount(0);
    await form.getByRole('radio', { name: 'Call 911' }).click();
    await form.getByRole('button', { name: 'Save' }).click();
    await expect(form).toHaveCount(0);
    await expect(sheetLines(page).first()).toContainText('Other · Call 911');
  });

  test('asks for the group of a reworded limit after it was refused', async ({ page }) => {
    await page.route(LINE_GROUP_API, () => {}); // never answers
    await rewordFeverLimit(page, 'Walk every day.');
    await openProblem(page).getByRole('button', { name: 'Save this line' }).click();
    await openProblem(page).getByRole('radio', { name: 'Call us' }).click();
    await openProblem(page).getByRole('button', { name: 'Save this line' }).click();
    await expect(sheetLines(page).first()).toContainText('Walk every day.');
    await expect(sheetLines(page).first()).toContainText('Call us');
  });

  test('keeps the group that a reworded limit shows, not one chosen for other words', async ({
    page,
  }) => {
    await rewordFeverLimit(page, 'Walk every day.', 'Call 911 if you have a high fever.');
    await openProblem(page).getByRole('radio', { name: 'Plain advice' }).check();
    const newWords = 'Call us if your fever is 101°F or higher.';
    await openProblem(page).getByLabel('Patients will read').fill(newWords);
    await expect(openProblem(page).getByRole('radio', { name: 'Call 911' })).toBeChecked();
    await openProblem(page).getByRole('button', { name: 'Save this line' }).click();
    await expect(sheetLines(page).first()).toContainText(newWords);
    await expect(sheetLines(page).first()).toContainText('Call 911');
  });

  test('keeps the group chosen for a reworded limit while another problem is open', async ({
    page,
  }) => {
    await rewordFeverLimit(page, 'Walk every day.');
    await openProblem(page).getByRole('radio', { name: 'Call 911' }).check();
    await openAnotherProblem(page);
    await openProblemAbout(page, UNCLEAR_FEVER);
    await expect(openProblem(page).getByLabel('Patients will read')).toHaveValue('Walk every day.');
    await expect(openProblem(page).getByRole('radio', { name: 'Call 911' })).toBeChecked();
    await openProblem(page).getByRole('button', { name: 'Save this line' }).click();
    await expect(sheetLines(page).first()).toContainText('Walk every day.');
    await expect(sheetLines(page).first()).toContainText('Call 911');
  });

  test('keeps the group chosen for a reworded limit when another tab deletes the line', async ({
    page,
  }) => {
    await rewordFeverLimit(page, 'Walk every day.');
    await openProblem(page).getByRole('radio', { name: 'Call 911' }).check();
    await inAnotherTab(page, async (otherTab) => {
      await otherTab.getByRole('button', { name: 'Delete line 1' }).first().click();
      await expect(sheetLines(otherTab)).toHaveCount(0);
    });
    await openProblem(page).getByRole('button', { name: 'Save this line' }).click();
    const form = page.getByRole('form', { name: 'Add what you typed' });
    await expect(form.getByLabel(LINE_TEXT)).toHaveValue('Walk every day.');
    await expect(form.getByRole('radio', { name: 'Call 911' })).toBeChecked();
  });

  test.describe('when the group of new words can’t be checked', () => {
    const CANNOT_CHECK = 'We couldn’t check which group these words fit. The line was under';

    test.beforeEach(({ page }) => page.route(LINE_GROUP_API, (route) => route.abort()));

    test('asks for the group of an urgent line', async ({ page }) => {
      await openPasted(page, 'Call 911 if you have chest pain.');
      await editLine(page, 1, 'Walk every day.');
      const form = page.getByRole('form', { name: 'Edit line 1' });
      await expect(form).toContainText(`${CANNOT_CHECK} “Call 911”`);
      await expect(form.getByRole('radio', { checked: true })).toHaveCount(0);
      await form.getByRole('radio', { name: 'Plain advice' }).check();
      await form.getByRole('button', { name: 'Save' }).click();
      await expect(form).toHaveCount(0);
      await expect(sheetLines(page).first()).not.toContainText('Call 911');
    });

    test('asks for the group of a reworded limit', async ({ page }) => {
      await rewordFeverLimit(page, 'Walk every day.');
      await expect(openProblem(page)).toContainText(`${CANNOT_CHECK} “Call us”`);
      await openProblem(page).getByRole('radio', { name: 'Plain advice' }).check();
      await openProblem(page).getByRole('button', { name: 'Save this line' }).click();
      await expect(sheetLines(page).first()).toContainText('Walk every day.');
      await expect(sheetLines(page).first()).not.toContainText('Call us');
    });

    test('keeps a line urgent if its words send for help, whatever was chosen', async ({ page }) => {
      await openPasted(page, 'Call 911 if you have chest pain.');
      await editLine(page, 1, PASS_OUT_LINE);
      const form = page.getByRole('form', { name: 'Edit line 1' });
      await expect(form).toContainText(CANNOT_CHECK);
      await form.getByRole('radio', { name: 'Plain advice' }).check();
      await form.getByRole('button', { name: 'Save' }).click();
      await expect(form).toHaveCount(0);
      await expect(sheetLines(page).first()).toContainText('Other · Call 911');
    });
  });

  test('asks for the group of a limit whose new wording sends nobody for help', async ({
    page,
  }) => {
    await rewordFeverLimit(page, 'Call us if your fever is 101°F or higher.');
    await expect(openProblem(page).getByRole('radio')).toHaveCount(0);
    await openProblem(page).getByLabel('Patients will read').fill('Walk every day.');
    await expect(openProblem(page)).toContainText('The line was under “Call us”');
    await openProblem(page).getByRole('radio', { name: 'Plain advice' }).check();
    await openProblem(page).getByRole('button', { name: 'Save this line' }).click();
    await expect(sheetLines(page).first()).toContainText('Walk every day.');
    await expect(sheetLines(page).first()).not.toContainText('Call us');
  });

  test('lets a line that only offers help be plain advice', async ({ page }) => {
    await openSample(page);
    await writeLine(page, 'Call us with questions.');
    const form = page.getByRole('form', { name: 'Add a line' });
    await expect(form.getByRole('radio', { name: 'Call us' })).toBeChecked();
    await form.getByRole('radio', { name: 'Plain advice' }).check();
    await form.getByRole('button', { name: 'Save' }).click();
    await expect(sheetLines(page).last()).toContainText('Call us with questions.');
    await expect(sheetLines(page).last()).not.toContainText('·');
  });

  test('shows the group of a limit whose new wording asks for another', async ({ page }) => {
    await openVagueLimit(page);
    await openProblem(page).getByLabel('The most they may lift').fill('10');
    await giveTime(page, '2', 'weeks');
    await openProblem(page).getByRole('button', { name: 'Change the wording' }).click();
    await openProblem(page).getByLabel('Patients will read').fill(PASS_OUT_LINE);
    await expect(openProblem(page)).toContainText('It will go under “Call 911”');
    await openProblem(page).getByRole('button', { name: 'Save this line' }).click();
    await expect(sheetLines(page).nth(1)).toContainText('Lifting · Call 911');
  });

  test('lets a line move to another topic and group', async ({ page }) => {
    await openSample(page);
    await page.getByRole('button', { name: 'Edit line 6' }).click();
    const form = page.getByRole('form', { name: 'Edit line 6' });
    await form.getByLabel('Topic').selectOption('Nausea');
    await form.getByRole('button', { name: 'Save' }).click();
    await expect(changes(page)).toContainText('From Food and drink to Nausea');
  });

  test('has phone numbers that can be changed later', async ({ page }) => {
    await openSample(page);
    await page.getByRole('button', { name: 'Change the numbers' }).click();
    await page.getByLabel('Daytime phone').fill('402-555-0136');
    await page.getByRole('button', { name: 'Save the numbers' }).click();
    await expect(page.getByText('402-555-0136')).toBeVisible();
  });

  test('says why a phone number that is too short isn’t saved', async ({ page }) => {
    await openSample(page);
    await page.getByRole('button', { name: 'Change the numbers' }).click();
    const phone = page.getByLabel('Daytime phone');
    await phone.fill('555-010 ext. 1234');
    await page.getByRole('button', { name: 'Save the numbers' }).click();
    await expect(phone).toBeFocused();
    await expect(phone).toHaveAccessibleDescription(
      /Each needs at least 7 digits, not counting an extension/
    );
    await page.getByRole('button', { name: 'Cancel' }).click();
    await expect(page.getByText('Daytime phone:555-0100')).toBeVisible();
  });

  test('files a typed warning sign under “Call us”', async ({ page }) => {
    await openSample(page);
    await writeLine(page, 'Warning signs: Yellow skin or eyes.');
    const form = page.getByRole('form', { name: 'Add a line' });
    await expect(form.getByRole('radio', { name: 'Call us' })).toBeChecked();
    await expect(form.getByRole('radio', { name: 'Plain advice' })).toBeDisabled();
    await expect(form).toContainText('With these words, patients should call you.');
  });

  test('adds no days to a line that gives its time in hours', async ({ page }) => {
    await openSample(page);
    const shower = sheetLines(page).filter({ hasText: 'You may shower after 24 hours.' });
    await expect(shower).toBeVisible();
    await expect(shower).not.toContainText('after surgery');
  });

  test('asks about typed details that may be about a patient', async ({ page }) => {
    await openSample(page);
    await page.getByRole('button', { name: 'Add a line' }).click();
    await page.getByLabel('What patients will read').fill(DATED_LINE);
    await page.getByRole('button', { name: 'Save' }).click();
    const warning = alert(page, 'Is any of this about a patient?');
    await expect(warning).toBeFocused();
    await expect(warning).toContainText('March 3, 2027');
    await expect(changes(page)).toContainText('You haven’t changed anything.');
    await warning.getByRole('button', { name: /^None of this/ }).click();
    await expect(sheetLines(page).last()).toContainText(DATED_LINE);
  });

  test('keeps what was typed when saving fails', async ({ page }) => {
    await openSample(page);
    await page.route('**/lines', (route) => route.abort(), { times: 1 });
    await page.getByRole('button', { name: 'Add a line' }).click();
    await page.getByLabel('What patients will read').fill('Rest.');
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(alert(page, 'We couldn’t save this')).toBeFocused();
    await expect(page.getByLabel('What patients will read')).toHaveValue('Rest.');
    await page.getByRole('button', { name: 'Try again' }).click();
    await expect(sheetLines(page).last()).toContainText('Rest.');
  });
});

test.describe('A text that would keep the app busy', () => {
  const TOO_LONG = `Walk${' \t'.repeat(4_000)}a little.`;
  const WHAT_TO_DO =
    'This text goes on too long without a period or a new row. ' +
    'Start each instruction on a new row. Nothing was changed.';

  test('stays in the form for a new line, which says what to do', async ({ page }) => {
    await openSample(page);
    await writeLine(page, TOO_LONG);
    await page.getByRole('button', { name: 'Save' }).click();

    await expect(alert(page, 'We couldn’t save this')).toContainText(WHAT_TO_DO);
    await expect(page.getByLabel(LINE_TEXT)).toHaveValue(TOO_LONG);
  });

  test('can’t be sent again as it is', async ({ page }) => {
    await openSample(page);
    await writeLine(page, TOO_LONG);
    await page.getByRole('button', { name: 'Save' }).click();

    await expect(alert(page, 'We couldn’t save this')).toBeFocused();
    await expect(page.getByRole('button', { name: 'Try again' })).toHaveCount(0);
  });

  test('stays in the form for an edited line, which says what to do', async ({ page }) => {
    await openSample(page);
    await editLine(page, 6, TOO_LONG);
    await page.getByRole('button', { name: 'Save' }).click();

    await expect(alert(page, 'We couldn’t save this')).toContainText(WHAT_TO_DO);
    await expect(page.getByLabel(LINE_TEXT)).toHaveValue(TOO_LONG);
  });
});

test.describe('What someone is still typing', () => {
  const NEW_WORDING = 'Eat small meals for 2 days.';

  test('stops approval, and takes the person to the line', async ({ page }) => {
    await openSample(page);
    await settleSample(page);
    await editLine(page, 6, NEW_WORDING);
    await approveButton(page).click();
    const form = page.getByRole('form', { name: 'Edit line 6' });
    await expect(form.getByLabel(LINE_TEXT)).toBeFocused();
    await expect(form.getByRole('alert')).toContainText('Save or cancel line 6 first');
    await expect(form.getByLabel(LINE_TEXT)).toHaveValue(NEW_WORDING);

    await form.getByRole('button', { name: 'Save' }).click();
    await expect(form).toHaveCount(0);
    await expect(sheetLines(page).nth(5)).toContainText(NEW_WORDING);
    await approveButton(page).click();
    await expect(page.getByText('Version 1 is approved and locked')).toBeVisible();
  });

  test('stops approval in a new line', async ({ page }) => {
    await openSample(page);
    await settleSample(page);
    await writeLine(page, 'Rest.');
    await approveButton(page).click();
    const form = page.getByRole('form', { name: 'Add a line' });
    await expect(form.getByRole('alert')).toContainText('Save or cancel the new line first');
    await form.getByRole('button', { name: 'Cancel' }).click();
    await approveButton(page).click();
    await expect(page.getByText('Version 1 is approved and locked')).toBeVisible();
  });

  test('stops approval in the phone numbers', async ({ page }) => {
    await openSample(page);
    await settleSample(page);
    await page.getByRole('button', { name: 'Change the numbers' }).click();
    await page.getByLabel('Daytime phone').fill('402-555-0136');
    await approveButton(page).click();
    const form = page.getByRole('form', { name: 'Phone numbers' });
    await expect(form.getByRole('alert')).toContainText('Save or cancel the phone numbers first');
    await form.getByRole('button', { name: 'Cancel' }).click();
    await expect(page.getByText('Daytime phone:555-0100')).toBeVisible();
    await approveButton(page).click();
    await expect(page.getByText('Version 1 is approved and locked')).toBeVisible();
  });

  test('leaves the phone number alone that only another tab changed', async ({ page }) => {
    await openSample(page);
    await changePhones(page, { daytime: '402-555-0136' });
    await inAnotherTab(page, async (otherTab) => {
      await changePhones(otherTab, { daytime: '402-555-0140', afterHours: '402-555-0141' });
      await saveNumbers(otherTab).click();
      await expect(otherTab.getByText('After-hours phone:402-555-0141')).toBeVisible();
    });
    await saveNumbers(page).click();
    await expect(alert(page, 'This guide has changed since you opened this page.')).toBeFocused();
    await expect(page.getByLabel('Daytime phone')).toHaveValue('402-555-0136');
    await expect(page.getByLabel('After-hours phone')).toHaveValue('402-555-0141');
    await saveNumbers(page).click();
    await expect(page.getByText('Daytime phone:402-555-0136')).toBeVisible();
    await expect(page.getByText('After-hours phone:402-555-0141')).toBeVisible();
  });

  const saveNumbers = (page: Page) => page.getByRole('button', { name: 'Save the numbers' });

  async function changePhones(page: Page, typed: { daytime: string; afterHours?: string }) {
    await page.getByRole('button', { name: 'Change the numbers' }).click();
    await page.getByLabel('Daytime phone').fill(typed.daytime);
    if (typed.afterHours) await page.getByLabel('After-hours phone').fill(typed.afterHours);
  }

  test('doesn’t stop approval in a form that is open but unchanged', async ({ page }) => {
    await openSample(page);
    await settleSample(page);
    await page.getByRole('button', { name: 'Edit line 6' }).click();
    await approveButton(page).click();
    await expect(page.getByText('Version 1 is approved and locked')).toBeVisible();
  });

  async function deleteInAnotherTab(page: Page, number: number) {
    await inAnotherTab(page, async (otherTab) => {
      await otherTab.getByRole('button', { name: `Delete line ${number}` }).first().click();
      await expect(sheetLines(otherTab)).toHaveCount(9);
    });
  }

  async function addWhatWasTyped(page: Page, text: string) {
    await expect(alert(page, 'This guide has changed since you opened this page.')).toBeFocused();
    const form = page.getByRole('form', { name: 'Add what you typed' });
    await expect(form.getByLabel(LINE_TEXT)).toHaveValue(text);
    await form.getByRole('button', { name: 'Add as a new line' }).click();
    await expect(sheetLines(page).last()).toContainText(text);
    await expect(form).toHaveCount(0);
  }

  test('stops approval until someone has chosen, if the line has changed', async ({ page }) => {
    await openSample(page);
    await settleSample(page);
    await editLine(page, 6, 'Drink plenty of water.');
    await rewordInAnotherTab(page, 6, NEW_WORDING);
    await page.getByRole('button', { name: 'Save', exact: true }).click();
    await expect(alert(page, 'This guide has changed since you opened this page.')).toBeFocused();
    await approveButton(page).click();
    await expect(choiceAbout(page, 6)).toBeFocused();
    await expect(choiceAbout(page, 6).getByRole('alert')).toContainText(
      'The guide isn’t approved yet. Choose below'
    );
  });

  test('is kept when another tab deletes the line', async ({ page }) => {
    await openSample(page);
    await editLine(page, 6, NEW_WORDING);
    await deleteInAnotherTab(page, 6);
    await page.getByRole('button', { name: 'Save', exact: true }).click();
    await addWhatWasTyped(page, NEW_WORDING);
  });

  test('is kept when another tab deletes the line of a problem', async ({ page }) => {
    await openVagueLimit(page);
    await openProblem(page).getByRole('button', { name: 'Edit line 2' }).click();
    await openProblem(page).getByLabel(LINE_TEXT).fill('Don’t lift your child for 2 weeks.');
    await deleteInAnotherTab(page, 2);
    await openProblem(page).getByRole('button', { name: 'Save', exact: true }).click();
    await addWhatWasTyped(page, 'Don’t lift your child for 2 weeks.');
  });

  test('is kept when another tab deletes the line of a filled-in limit', async ({ page }) => {
    await openVagueLimit(page);
    await deleteInAnotherTab(page, 2);
    await setLiftingLimit(page);
    await addWhatWasTyped(page, NEW_LIMIT);
  });

  /** Someone types in line 6, and saves it after another tab has approved the guide. */
  async function saveAfterApproval(page: Page) {
    await openSample(page);
    await settleSample(page);
    await editLine(page, 6, NEW_WORDING);
    const otherTab = await page.context().newPage();
    await otherTab.goto(page.url());
    await approveButton(otherTab).click();
    await expect(otherTab.getByText('Version 1 is approved and locked')).toBeVisible();
    await page.getByRole('button', { name: 'Save', exact: true }).click();
    await expect(alert(page, 'What you typed is kept.')).toBeVisible();
  }

  test('is kept when another tab approves the guide', async ({ page }) => {
    await saveAfterApproval(page);
    await page.getByRole('button', { name: 'Change this guide' }).click();
    const form = page.getByRole('form', { name: 'Add what you typed' });
    await expect(form.getByLabel(LINE_TEXT)).toHaveValue(NEW_WORDING);
  });

  test('isn’t called a deleted line when another tab approves the guide', async ({ page }) => {
    await saveAfterApproval(page);
    await page.getByRole('link', { name: /^PostopCare/ }).click();
    await expect(page.getByRole('dialog')).toContainText('You haven’t saved the line you changed.');
  });

  test('is kept when another tab deletes the line of a limit that isn’t open', async ({ page }) => {
    await openVagueLimit(page);
    await openProblem(page).getByLabel('The most they may lift').fill('10');
    await giveTime(page, '2', 'weeks');
    await openProblemAbout(page, /bleeding/);
    await deleteInAnotherTab(page, 2);
    await openProblem(page).getByRole('button', { name: 'Add this line' }).click();
    await addWhatWasTyped(page, NEW_LIMIT);
  });

  test('is kept in number boxes while another problem is open', async ({ page }) => {
    await openVagueLimit(page);
    await openProblem(page).getByLabel('The most they may lift').fill('10');
    await giveTime(page, '2', 'weeks');
    await openProblemAbout(page, /bleeding/);
    await openProblemAbout(page, /No heavy lifting/);
    await openProblem(page).getByRole('button', { name: 'Save this line' }).click();
    await expect(sheetLines(page).nth(1)).toContainText(NEW_LIMIT);
  });

  test.describe('in the wording of a limit, when the line is corrected meanwhile', () => {
    const CORRECTED = 'No heavy lifting. You may shower after 3 days.';
    const mostTheyMayLift = (page: Page) => openProblem(page).getByLabel('The most they may lift');

    async function correctLine(page: Page) {
      await sheetLines(page).first().getByRole('button', { name: 'Edit line 1' }).click();
      const form = page.getByRole('form', { name: 'Edit line 1' });
      await form.getByLabel(LINE_TEXT).fill(CORRECTED);
      await form.getByRole('button', { name: 'Save' }).click();
      await expect(form).toBeHidden();
      await expect(sheetLines(page).first()).toContainText('3 days');
    }

    async function expectNewBoxes(page: Page) {
      await expect(mostTheyMayLift(page)).toHaveValue('');
      await mostTheyMayLift(page).fill('10');
      await openProblem(page).getByRole('button', { name: 'Save this line' }).click();
      await expect(sheetLines(page).first()).toContainText('10 lb');
      await expect(sheetLines(page).first()).toContainText('3 days');
    }

    test.beforeEach(async ({ page }) => {
      await openPasted(page, 'No heavy lifting.');
      await openProblemAbout(page, /No heavy lifting/);
      await mostTheyMayLift(page).fill('10');
      await giveTime(page, '2', 'weeks');
      await openProblem(page).getByRole('button', { name: 'Change the wording' }).click();
    });

    test('doesn’t undo a correction in the sheet', async ({ page }) => {
      await openAnotherProblem(page);
      await correctLine(page);
      await openProblemAbout(page, /No heavy lifting/);
      await expectNewBoxes(page);
    });

    test('doesn’t undo a correction in another tab', async ({ page }) => {
      await inAnotherTab(page, correctLine);
      await openProblem(page).getByRole('button', { name: 'Save this line' }).click();
      await expect(alert(page, 'This guide has changed since you opened this page.')).toBeFocused();
      await expect(choiceAbout(page, 1)).toContainText(CORRECTED);
      await expect(choiceAbout(page, 1)).toContainText('Don’t lift more than 10 lb for 2 weeks.');
      await choiceAbout(page, 1).getByRole('button', { name: /^Drop it/ }).click();
      await expectNewBoxes(page);
    });
  });

  test('doesn’t turn up in the boxes for another line with the same problem', async ({ page }) => {
    const [fever, babysFever] = ['Call us if you have a fever.', 'Call us if your baby has a fever.'];
    await openPasted(page, fever);
    await openProblemAbout(page, UNCLEAR_FEVER);
    await openProblem(page).getByLabel('Temperature').fill('101');
    await inAnotherTab(page, async (otherTab) => {
      await writeLine(otherTab, babysFever);
      await otherTab.getByRole('button', { name: 'Save', exact: true }).click();
      await expect(sheetLines(otherTab)).toHaveCount(2);
      await otherTab.getByRole('button', { name: 'Delete line 1' }).first().click();
      await expect(sheetLines(otherTab)).toHaveCount(1);
    });
    await openProblem(page).getByRole('button', { name: 'Save this line' }).click();
    await expect(openProblem(page)).toContainText(babysFever);
    await expect(openProblem(page).getByLabel('Temperature')).toHaveValue('');
    await expect(
      page.getByRole('form', { name: 'Add what you typed' }).getByLabel(LINE_TEXT)
    ).toHaveValue(/you have a fever.*101°F/);
  });

  test.describe('for one of two lines with the same problem', () => {
    const [FEVER, BABYS_FEVER] = [
      'Call us if you have a fever.',
      'Call us if your baby has a fever.',
    ];
    const TYPED = 'Call us if your baby has a fever of 100.4°F or higher.';

    /** Someone rewords the second line, and saves both after another tab has changed the guide. */
    async function rewordTheSecond(page: Page, meanwhile: (otherTab: Page) => Promise<void>) {
      await openPasted(page, `${FEVER}\n${BABYS_FEVER}`);
      await openProblemAbout(page, UNCLEAR_FEVER);
      await openProblem(page).getByLabel('Temperature').fill('101');
      await openProblem(page).getByRole('button', { name: 'Change the wording' }).click();
      await openProblem(page).getByLabel('Patients will read').last().fill(TYPED);
      await inAnotherTab(page, meanwhile);
      await openProblem(page).getByRole('button', { name: 'Save 2 lines' }).click();
      await expect(alert(page, 'This guide has changed since you opened this page.')).toBeFocused();
    }

    const typedFor = (page: Page, number: number) =>
      page.getByRole('form', { name: `Edit line ${number}` }).getByLabel(LINE_TEXT);

    test('is kept when another tab deletes the other line', async ({ page }) => {
      await rewordTheSecond(page, async (otherTab) => {
        await otherTab.getByRole('button', { name: 'Delete line 1' }).first().click();
        await expect(sheetLines(otherTab)).toHaveCount(1);
      });
      await expect(typedFor(page, 1)).toHaveValue(TYPED);
    });

    test('is kept when another tab corrects the other line', async ({ page }) => {
      const corrected = 'Call us if you have a high fever.';
      await rewordTheSecond(page, async (otherTab) => {
        await sheetLines(otherTab).first().getByRole('button', { name: 'Edit line 1' }).click();
        await typedFor(otherTab, 1).fill(corrected);
        await otherTab.getByRole('button', { name: 'Save', exact: true }).click();
        await expect(sheetLines(otherTab).first()).toContainText(corrected);
      });
      await expect(typedFor(page, 2)).toHaveValue(TYPED);
      await expect(typedFor(page, 1)).toHaveCount(0);
      await expect(sheetLines(page).first()).toContainText(corrected);
    });

    test('is kept when the other line is corrected in the sheet', async ({ page }) => {
      await openPasted(page, `${FEVER}\n${BABYS_FEVER}`);
      await openProblemAbout(page, UNCLEAR_FEVER);
      await openProblem(page).getByLabel('Temperature').fill('101');
      await openProblem(page).getByRole('button', { name: 'Change the wording' }).click();
      await openProblem(page).getByLabel('Patients will read').last().fill(TYPED);
      await sheetLines(page).first().getByRole('button', { name: 'Edit line 1' }).click();
      await typedFor(page, 1).fill('Call us if you have a high fever.');
      await page.getByRole('button', { name: 'Save', exact: true }).click();
      await expect(typedFor(page, 2)).toHaveValue(TYPED);
      await expect(typedFor(page, 1)).toHaveCount(0);
    });

    test('is kept when another tab adds a third line', async ({ page }) => {
      await rewordTheSecond(page, async (otherTab) => {
        await writeLine(otherTab, 'Call us if your child has a fever.');
        await otherTab.getByRole('button', { name: 'Save', exact: true }).click();
        await expect(sheetLines(otherTab)).toHaveCount(3);
      });
      await expect(typedFor(page, 2)).toHaveValue(TYPED);
    });
  });

  test('stays open when another tab brings up a riskier problem', async ({ page }) => {
    await openSample(page);
    await openProblem(page).getByRole('button', { name: 'Add this line' }).click();
    await openProblem(page).getByRole('radio', { name: 'Another amount' }).check();
    await giveTime(page, '3', 'days');
    const otherTab = await page.context().newPage();
    await otherTab.goto(page.url());
    await changes(otherTab).getByRole('button', { name: /^Undo/ }).click();
    await expect(problemsLeft(otherTab)).toContainText('4 problems left');

    await openProblem(page).getByRole('button', { name: 'Save 2 lines' }).click();
    await expect(alert(page, 'This guide has changed since you opened this page.')).toBeFocused();
    await page.getByRole('button', { name: 'Go to what you typed' }).click();
    await expect(openProblem(page).getByLabel('Number', { exact: true })).toHaveValue('3');
    await openProblem(page).getByRole('button', { name: 'Save 2 lines' }).click();
    await expect(problemsLeft(page)).toHaveText('3 problems left');
  });

  test('doesn’t come back in the boxes once it is saved and undone', async ({ page }) => {
    await openVagueLimit(page);
    await setLiftingLimit(page);
    await changes(page).getByRole('button', { name: /^Undo/ }).click();
    await expect(openProblem(page)).toContainText('No heavy lifting.');
    await expect(openProblem(page).getByLabel('The most they may lift')).toHaveValue('');
  });

  test('is kept while another problem is open', async ({ page }) => {
    await openSample(page);
    await openProblem(page).getByRole('button', { name: 'Write your own line' }).click();
    await openProblem(page).getByLabel(LINE_TEXT).fill('Call us if your cuts bleed.');
    await openProblemAbout(page, /No heavy lifting/);
    await openProblemAbout(page, /bleeding/);
    await expect(openProblem(page).getByLabel(LINE_TEXT)).toHaveValue('Call us if your cuts bleed.');
  });
});

test.describe('A save that is still running', () => {
  const CORRECTED = 'Eat small meals for 2 days.';
  const typedFor = (page: Page, number: number) =>
    page.getByRole('form', { name: `Edit line ${number}` }).getByLabel(LINE_TEXT);

  async function saveLine6(page: Page) {
    await openSample(page);
    await editLine(page, 6, CORRECTED);
    const request = holdRequest(page, '**/lines');
    await page.getByRole('button', { name: 'Save', exact: true }).click();
    return request;
  }

  async function finish(page: Page, request: Route) {
    await request.continue();
    await expect(changes(page)).toContainText(CORRECTED);
  }

  test('moves the focus to its line once it is done', async ({ page }) => {
    await finish(page, await saveLine6(page));
    await expect(sheetLines(page).nth(5)).toBeFocused();
  });

  test('leaves the focus in another line that someone went on to', async ({ page }) => {
    const request = await saveLine6(page);
    await editLine(page, 5, 'Walk a little');
    await finish(page, request);
    await page.keyboard.type(' every day.');
    await expect(typedFor(page, 5)).toHaveValue('Walk a little every day.');
  });

  test('leaves the focus on a problem that someone opened', async ({ page }) => {
    const request = await saveLine6(page);
    await openProblemAbout(page, /No heavy lifting/);
    await finish(page, request);
    await expect(openProblem(page)).toBeFocused();
  });

  test('moves the focus if what someone went on to is gone', async ({ page }) => {
    await openSample(page);
    const request = holdRequest(page, '**/lines/*');
    await page.getByRole('button', { name: 'Delete line 6' }).click();
    await page.getByRole('button', { name: 'Edit line 6' }).click();
    await expect(typedFor(page, 6)).toBeFocused();
    await (await request).continue();
    await expect(typedFor(page, 6)).toHaveCount(0);
    await expect(page.getByRole('heading', { name: 'Your sheet, line by line' })).toBeFocused();
  });
});

test.describe('Your changes', () => {
  test('keep the old wording, survive a reload and can be undone', async ({ page }) => {
    await openVagueLimit(page);
    await setLiftingLimit(page);
    await expect(sheetLines(page).nth(1)).toContainText(NEW_LIMIT);
    await page.reload();
    await expect(changes(page)).toContainText(NEW_LIMIT);
    await expect(changes(page)).toContainText('It said: No heavy lifting.');
    await changes(page).getByRole('button', { name: 'Undo' }).click();
    await expect(sheetLines(page).nth(1)).toContainText('No heavy lifting.');
    await expect(changes(page)).toContainText('You haven’t changed anything.');
    await expect(problemsLeft(page)).toContainText('4 problems left');
  });

  test('don’t call a problem new when an answer to it is undone', async ({ page }) => {
    await openProblemAboutStairs(page);
    await openProblem(page).getByRole('button', { name: 'Keep as our own rule' }).click();
    await changes(page).getByRole('button', { name: 'Undo' }).click();
    await expect(problemsLeft(page)).toContainText('Undone. To settle: No source we loaded');
    await expect(problemsLeft(page)).not.toContainText('New problem');
  });

  test('bring back a deleted line', async ({ page }) => {
    await openSample(page);
    await page.getByRole('button', { name: 'Delete line 6' }).click();
    await expect(changes(page)).toContainText('Deleted');
    await changes(page).getByRole('button', { name: 'Undo' }).click();
    await expect(sheetLines(page).nth(5)).toContainText('Eat small meals at first.');
  });

  test('list what was kept and skipped', async ({ page }) => {
    await openSample(page);
    await openProblem(page).getByRole('button', { name: 'Not needed' }).click();
    await suggestion(page, WALKING_LINE).getByRole('button', { name: 'Skip' }).click();
    await expect(changes(page).getByRole('listitem')).toHaveCount(2);
    await changes(page).getByRole('button', { name: 'Undo' }).last().click();
    await expect(suggestion(page, WALKING_LINE)).not.toContainText('Skipped');
  });
});

test.describe('Suggested lines', () => {
  test('show the line, its source and whom it is for', async ({ page }) => {
    await openSample(page);
    const stitches = suggestion(page, 'Your stitches need to come out at a follow-up visit.');
    await expect(stitches).toContainText('Only patients with stitches to take out');
    await expect(stitches).toContainText('be told if you need a follow-up appointment to have your stitches removed');
    await expect(stitches).toContainText('Information from the NHS website');
    await expect(stitches).toContainText('Reviewed July 3, 2025.');
  });

  test('give only the month of a source that has no day', async ({ page }) => {
    await openSample(page);
    await expect(suggestion(page, WALKING_LINE)).toContainText('Reviewed November 2023.');
  });

  test('can’t be added all at once', async ({ page }) => {
    await openSample(page);
    await expect(page.getByRole('button', { name: /all/i })).toHaveCount(0);
  });

  test('can be taken out again', async ({ page }) => {
    await openSample(page);
    await suggestion(page, WALKING_LINE).getByRole('button', { name: 'Add' }).click();
    await expect(sheetLines(page).last()).toContainText(WALKING_LINE);
    await suggestion(page, WALKING_LINE).getByRole('button', { name: 'Take it out' }).click();
    await expect(sheetLines(page)).toHaveCount(10);
    await expect(suggestion(page, WALKING_LINE)).not.toContainText('Added');
  });

  test('are absent for a surgery without published sources', async ({ page }) => {
    await openPasted(page, 'Drink plenty of water.');
    await expect(suggestions(page)).toHaveCount(0);
  });
});

test.describe('Approval', () => {
  test('is locked, with the number of problems in view, until all are settled', async ({
    page,
  }) => {
    await openSample(page);
    await expect(approveButton(page)).toBeDisabled();
    await expect(approveButton(page)).toBeInViewport();
    await expect(problemsLeft(page)).toBeInViewport();
    await settleSample(page);
    await expect(approveButton(page)).toBeEnabled();
  });

  test('says before the click that no clinician reviewed the guide', async ({ page }) => {
    await openSample(page);
    await settleSample(page);
    await expect(page.getByRole('region', { name: 'Approve' })).toContainText(
      'signed “Demo reviewer” and will say that no clinician reviewed it'
    );
  });

  test('locks the version, and lists who signed it and what changed', async ({ page }) => {
    await approveSample(page);
    await expect(page.getByRole('heading', { level: 1 })).toBeFocused();
    await expect(page.getByText('Signed by Demo reviewer on')).toBeVisible();
    await expect(changes(page)).toContainText('It said: No heavy lifting.');
    await expect(changes(page).getByRole('button')).toHaveCount(0);
    await expect(page.getByRole('button', { name: /edit|delete/i })).toHaveCount(0);
  });

  // At any hour, at least one of them has another date than UTC.
  for (const timezoneId of ['Pacific/Pago_Pago', 'Pacific/Kiritimati']) {
    test.describe(`In ${timezoneId}`, () => {
      test.use({ timezoneId });

      test('is signed with the date there, on every page and on paper', MAY_FREEZE, async ({ page }) => {
        const today = new Date().toLocaleDateString('en-US', {
          dateStyle: 'long',
          timeZone: timezoneId,
        });
        await approveSample(page);
        await expect(page.getByText(`Signed by Demo reviewer on ${today}`)).toBeVisible();
        await page.getByRole('link', { name: 'Open the patient page' }).click();
        await expect(page.getByRole('heading', { name: 'After your surgery' })).toBeVisible();
        expect(joined(await printedPages(page))).toContain(withoutSpaces(today));
        await page.goto(`${new URL(page.url()).pathname}#guide`);
        await expect(page.getByRole('main')).toContainText(today);
      });
    });
  }

  test('stays in view, unless the window is too low for it', async ({ page }) => {
    await openSample(page);
    await settleSample(page);
    await page.setViewportSize({ width: 390, height: 664 });
    await page.evaluate(() => window.scrollTo(0, 0));
    await expect(approveButton(page)).toBeInViewport();
    await page.setViewportSize({ width: 640, height: 400 }); // 1280 by 800 at 200% zoom
    await page.evaluate(() => window.scrollTo(0, 0));
    await expect(approveButton(page)).not.toBeInViewport();
    await approveButton(page).scrollIntoViewIfNeeded();
    await expect(approveButton(page)).toBeInViewport();
  });

  test('is refused if the guide changed in another tab', async ({ page, context }) => {
    await openSample(page);
    await settleSample(page);
    const otherTab = await context.newPage();
    await otherTab.goto(page.url());
    await otherTab.getByRole('button', { name: 'Delete line 6' }).click();
    await expect(sheetLines(otherTab)).toHaveCount(10);

    await approveButton(page).click();
    await expect(alert(page, 'This guide has changed since you opened this page.')).toBeFocused();
    await expect(sheetLines(page)).toHaveCount(10);
    await expect(problemsLeft(page)).toContainText('No line is about what to eat.');
    await expect(approveButton(page)).toBeDisabled();
  });

  /** The API only gets to `answer` the first click once the second one is made. */
  async function deleteLineAndApprove(page: Page, answer: (route: Route) => Promise<void>) {
    let approveIsClicked = () => {};
    const click = new Promise<void>((resolve) => (approveIsClicked = resolve));
    await page.route('**/lines/*', async (route) => {
      await click;
      await answer(route);
    });
    await page.getByRole('button', { name: 'Delete line 7' }).click();
    await approveButton(page).click();
    approveIsClicked();
  }

  test('is refused if a change before it was, for the guide changed in another tab', async ({
    page,
  }) => {
    await openSample(page);
    await settleSample(page);
    await rewordInAnotherTab(page, 6, 'Eat small meals for 2 days.');
    await deleteLineAndApprove(page, (route) => route.continue());
    await expect(alert(page, 'This guide has changed since you opened this page.')).toBeFocused();
    await expect(sheetLines(page).nth(5)).toContainText('Eat small meals for 2 days.');
    await expect(approveButton(page)).toBeEnabled();
  });

  for (const [failure, answer] of [
    ['had a server error', (route: Route) => route.fulfill({ status: 500 })],
    ['got no answer', (route: Route) => route.abort()],
  ] as const) {
    test(`is refused if a change before it ${failure}`, async ({ page }) => {
      await openSample(page);
      await settleSample(page);
      await deleteLineAndApprove(page, answer);
      const notice = page.getByRole('region', { name: 'Approve' }).getByRole('alert');
      await expect(notice).toContainText('The change before this one wasn’t saved.');
      await expect(sheetLines(page).getByRole('alert')).toContainText('We couldn’t save this');
      await page.reload();
      await expect(approveButton(page)).toBeEnabled();
    });
  }

  test('works for a pasted sheet without published sources', MAY_FREEZE, async ({ page }) => {
    await openPasted(page, 'Drink plenty of water.');
    await openProblemAbout(page, /phone number/);
    await openProblem(page).getByLabel('Daytime phone').fill('402-555-0136');
    await openProblem(page).getByLabel('After-hours phone').fill('402-555-0137');
    await openProblem(page).getByRole('button', { name: 'Save the numbers' }).click();
    await expect(problems(page).filter({ hasText: 'phone number' })).toHaveCount(0);
    for (let left = await problems(page).count(); left > 0; left--) {
      await openProblem(page).getByRole('button', { name: 'Not needed' }).click();
      await expect(problems(page)).toHaveCount(left - 1);
    }
    await approveButton(page).click();
    await page.getByRole('link', { name: 'Open the patient page' }).click();
    await expect(page.getByText('Drink plenty of water.').first()).toBeVisible();
  });
});

test.describe('A new version', () => {
  async function startSecondVersion(page: Page) {
    await approveSample(page);
    const firstLink = page.getByRole('link', { name: 'Open the patient page' });
    const path = (await firstLink.getAttribute('href'))!;
    await page.getByRole('button', { name: 'Change this guide' }).click();
    return path;
  }

  async function approveSecondVersion(page: Page, { closeOlder }: { closeOlder: boolean }) {
    const path = await startSecondVersion(page);
    await expect(page.getByText('Patients see version 1 until you approve this one.')).toBeVisible();
    await expect(problemsLeft(page)).toHaveText('No problems left');
    const choice = page.getByRole('checkbox', { name: /close the links to older versions/ });
    await expect(choice).not.toBeChecked();
    await choice.setChecked(closeOlder);
    await approveButton(page).click();
    await expect(page.getByText('Version 2 is approved and locked')).toBeVisible();
    return path;
  }

  test('leaves the older link open by default', async ({ page }) => {
    await page.goto(await approveSecondVersion(page, { closeOlder: false }));
    await expect(page.getByText(NEW_LIMIT).first()).toBeVisible();
  });

  test('closes the older link when asked', async ({ page }) => {
    await page.goto(await approveSecondVersion(page, { closeOlder: true }));
    await expect(page.getByText(NEW_LIMIT)).toHaveCount(0);
    await expect(page.getByText('Your clinic has changed this guide. Call 555-0100.')).toBeVisible();
  });

  test('gives its new phone numbers on a closed link', async ({ page }) => {
    const path = await startSecondVersion(page);
    const bar = page.getByRole('region', { name: 'Approve' });
    await expect(bar).not.toContainText('phone numbers');
    await page.getByRole('button', { name: 'Change the numbers' }).click();
    await page.getByLabel('Daytime phone').fill('402-555-0136');
    await page.getByLabel('After-hours phone').fill('402-555-0137');
    await page.getByRole('button', { name: 'Save the numbers' }).click();
    await expect(bar).toContainText('You changed the phone numbers. Older links that stay open');

    await page.getByRole('checkbox', { name: /close the links to older versions/ }).check();
    await approveButton(page).click();
    await expect(page.getByText('Version 2 is approved and locked')).toBeVisible();
    await page.goto(path);
    await expect(page.getByText('Call 402-555-0136.')).toBeVisible();
    await expect(page.getByRole('main')).not.toContainText('555-0100');
  });
});

test.describe('A draft', () => {
  test('offers no way to give it to a patient', async ({ page }) => {
    await openSample(page);
    await expect(page.getByText('This is a draft. No patient can open it.')).toBeVisible();
    await expect(page.getByRole('button', { name: /share|copy|print/i })).toHaveCount(0);
    await expect(page.locator('main a[href*="/h/"], main img')).toHaveCount(0);
  });

  test('is “Approved” in the list on the start page once it is', async ({ page }) => {
    await approveSample(page);
    await page.goto('/');
    const madeHere = page.getByRole('region', { name: 'Guides made on this computer' });
    await expect(madeHere).toContainText('Approved');
  });

  test('is still there after the Back button', MAY_FREEZE, async ({ page }) => {
    await approveSample(page);
    await page.getByRole('link', { name: 'Open the patient page' }).click();
    await expect(page.getByRole('heading', { name: 'After your surgery' })).toBeVisible();
    await page.goBack();
    await expect(page.getByText('Version 1 is approved and locked')).toBeVisible();
  });

  test('explains an address that has no guide', async ({ page }) => {
    await page.goto('/guides/no-such-guide/review');
    await expect(page.getByRole('heading', { name: 'We can’t find this guide' })).toBeVisible();
  });
});

test('the sample can be settled and approved with the keyboard alone', async ({ page }) => {
  const press = async (name: string | RegExp) => {
    await page.getByRole('button', { name }).first().focus();
    await page.keyboard.press('Enter');
  };
  await openSample(page);
  await press('Add this line');
  await expect(openProblem(page)).toContainText('2 lines give different times');
  await openProblem(page).getByRole('radio').first().focus();
  await page.keyboard.press('Space');
  await page.keyboard.press('ArrowRight');
  await expect(openProblem(page).getByRole('radio', { name: '2 days' })).toBeChecked();
  await page.keyboard.press('Enter');
  await expect(openProblem(page)).toContainText('No heavy lifting.');
  await openProblem(page).getByLabel('The most they may lift').focus();
  await page.keyboard.type('10');
  await page.keyboard.press('Tab');
  await page.keyboard.type('2');
  await page.keyboard.press('Tab');
  await page.keyboard.type('weeks');
  await press('Save this line');
  await expect(openProblem(page)).toContainText('Avoid stairs');
  await press('Keep as our own rule');
  await expect(page.getByRole('region', { name: 'Approve' })).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(approveButton(page)).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.getByText('Version 1 is approved and locked')).toBeVisible();
});

for (const [device, viewport] of Object.entries(DEVICES)) {
  test.describe(`On a ${device}`, () => {
    test.use({ viewport });

    test('a draft is accessible, with everything open', async ({ page }) => {
      await openVagueLimit(page);
      await page.getByText('more passage').first().click();
      await suggestion(page, WALKING_LINE).getByRole('button', { name: 'Skip' }).click();
      await expect(suggestion(page, WALKING_LINE)).toContainText('Skipped');
      await page.getByRole('button', { name: 'Change the numbers' }).click();
      await page.getByRole('button', { name: 'Edit line 6' }).click();
      await page.getByRole('button', { name: 'Add a line' }).click();
      await expectGoodPage(page);
    });

    test('a missing line and a contradiction are accessible', async ({ page }) => {
      await openSample(page);
      await openProblem(page).getByRole('button', { name: 'Write your own line' }).click();
      await expectGoodPage(page);
      await openProblemAbout(page, /2 lines give different times/);
      await openProblem(page).getByRole('radio', { name: 'Another amount' }).check();
      await expectGoodPage(page);
    });

    test('a phone number to settle is accessible', async ({ page }) => {
      await openOtherNumber(page);
      await expectGoodPage(page);
      await openProblem(page).getByRole('button', { name: 'Change the numbers' }).click();
      await expectGoodPage(page);
    });

    test('a settled draft is accessible', async ({ page }) => {
      await openSample(page);
      await settleSample(page);
      await expectGoodPage(page);
    });

    test('a form that stops approval shows why', async ({ page }) => {
      await openSample(page);
      await settleSample(page);
      await editLine(page, 6, 'Eat small meals for 2 days.');
      await approveButton(page).click();
      const form = page.getByRole('form', { name: 'Edit line 6' });
      await expect(form.getByLabel(LINE_TEXT)).toBeFocused();
      await expect(form.getByRole('alert')).toBeInViewport({ ratio: 1 });
      await expect(form.getByLabel(LINE_TEXT)).toBeInViewport({ ratio: 1 });
    });

    test('a form that stops approval is accessible', async ({ page }) => {
      await openSample(page);
      await settleSample(page);
      await writeLine(page, PASS_OUT_LINE);
      await expect(page.getByRole('radio', { name: 'Plain advice' })).toBeDisabled();
      await approveButton(page).click();
      await expect(alert(page, 'Save or cancel the new line first')).toBeVisible();
      await expectGoodPage(page);
    });

    test('an approved guide is accessible', async ({ page }) => {
      await approveSample(page);
      await expectGoodPage(page);
    });
  });
}
