import { expect, Page, test } from '@playwright/test';
import { DEVICES } from './accessibility';
import {
  alert,
  check,
  expectGoodPage,
  fillIn,
  openSample,
  REVIEW_PAGE,
  sheetLines,
  turnPastingOff,
} from './clinic';
import { DEMO_BANNER, joined, printedPages, withoutSpaces } from './printout';

const BLEEDING_LINE = 'Call us right away if there is bleeding around your cuts.';
const COMPANY_LINE = 'Have someone stay with you for the first 24 hours after surgery.';
const WALKING_LINE = 'Get exercise a few times a day. Walking is good.';
const NEW_LIMIT = 'Don’t lift more than 10 lb for 2 weeks.';
const OTHER_NUMBER_LINE = 'Call our office at 555-0142.';
const OTHER_NUMBER =
  '“Call our office at 555-0142.” gives 555-0142, which isn’t the daytime or the after-hours number.';
const DATED_LINE = 'Come back on March 3, 2027.';

/** The problem that is open. */
const openProblem = (page: Page) => page.getByRole('article');
const problems = (page: Page) =>
  page.getByRole('region', { name: /to settle$/ }).getByRole('heading', { level: 3 });
const problemsLeft = (page: Page) => page.getByRole('status');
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
async function openPasted(page: Page, text: string) {
  await fillIn(page, { otherSurgery: 'Tonsil removal', text });
  await check(page);
  await expect(page).toHaveURL(REVIEW_PAGE);
}

async function openOtherNumber(page: Page) {
  await fillIn(page, { otherSurgery: 'Tonsil removal', text: OTHER_NUMBER_LINE });
  await page.getByLabel('Daytime phone').fill('402-555-0136');
  await page.getByLabel('After-hours phone').fill('402-555-0137');
  await check(page);
  await expect(page).toHaveURL(REVIEW_PAGE);
  await openProblemAbout(page, OTHER_NUMBER);
}

test.describe('From the home page to the patient, without a key', () => {
  test('every answer reaches the screens it belongs on, and no other line does', async ({
    page,
  }) => {
    await turnPastingOff(page);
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
    await expect(card.getByText('Out of date')).toBeVisible();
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
    await expect(openProblem(page).getByLabel('Daytime phone')).toHaveValue('402-555-0136');
    await openProblem(page).getByLabel('Daytime phone').fill('402-555-0142');
    await openProblem(page).getByRole('button', { name: 'Save the numbers' }).click();
    await expect(problems(page).filter({ hasText: '555-0142' })).toHaveCount(0);
    await expect(openProblem(page)).toBeFocused();
  });

  test('can be kept, up to the patient page', async ({ page }) => {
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
    await expect(stitches).toContainText('Stitches to remove');
    await expect(stitches).toContainText('be told if you need a follow-up appointment to have your stitches removed');
    await expect(stitches).toContainText('Information from the NHS website');
    await expect(stitches).toContainText('Reviewed July 3, 2025.');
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

  test('works for a pasted sheet without published sources', async ({ page }) => {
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
  async function approveSecondVersion(page: Page, { closeOlder }: { closeOlder: boolean }) {
    await approveSample(page);
    const firstLink = await page.getByRole('link', { name: 'Open the patient page' });
    const path = (await firstLink.getAttribute('href'))!;
    await page.getByRole('button', { name: 'Change this guide' }).click();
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
});

test.describe('A draft', () => {
  test('offers no way to give it to a patient', async ({ page }) => {
    await openSample(page);
    await expect(page.getByText('This is a draft. No patient can open it.')).toBeVisible();
    await expect(page.getByRole('button', { name: /share|copy|print/i })).toHaveCount(0);
    await expect(page.locator('main a[href*="/h/"], main img')).toHaveCount(0);
  });

  test('is still there after the Back button', async ({ page }) => {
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
      await openProblem(page).getByRole('button', { name: 'Edit line 1' }).click();
      await expectGoodPage(page);
    });

    test('a settled draft is accessible', async ({ page }) => {
      await openSample(page);
      await settleSample(page);
      await expectGoodPage(page);
    });

    test('an approved guide is accessible', async ({ page }) => {
      await approveSample(page);
      await expectGoodPage(page);
    });
  });
}
