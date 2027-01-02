import { APIRequestContext, expect, Locator, Page, test } from '@playwright/test';
import type { DraftReview } from '../src/types/clinicGuide';
import { DEVICES } from './accessibility';
import { expectGoodPage, holdRequest, openSample } from './clinic';
import { group, openGuide } from './patient';
import { joined, printedPages, withoutSpaces } from './printout';
import { MAY_FREEZE } from './tags';

const GUIDES_URL = 'http://127.0.0.1:8000/api/guides';
const GALLBLADDER = 'keyhole-gallbladder-removal';
const KNEE = 'knee-replacement';
const HERNIA = 'inguinal-hernia-repair';
/** How many published pages each surgery's draft stands on. */
const SURGERIES = { [GALLBLADDER]: 6, [KNEE]: 5, [HERNIA]: 3 };

const REWORDED_LINE =
  'Eat a normal, healthy diet. You may find it easier to eat small meals for the first few days.';
const ITS_PASSAGE =
  '“eat a normal, healthy diet – you may find it easier to eat small meals for the first few days”';
const OPEN_GOVERNMENT_LICENCE =
  'Contains public sector information licensed under the Open Government Licence v3.0.';
const AI_HELPED = 'AI helped to write this guide from the sources listed below.';

const openProblem = (page: Page) => page.getByRole('article');
const leaveOutButtons = (page: Page) =>
  openProblem(page).getByRole('button', { name: 'Leave it out' });
const whatIsLeft = (page: Page) => page.getByRole('status');
const approveButton = (page: Page) => page.getByRole('button', { name: 'Approve', exact: true });
const topic = (page: Page, name: string) =>
  page.getByRole('region', { name: new RegExp(`^${name}( Done)?$`) });
const lineIn = (section: Locator, text: string) =>
  section.getByRole('listitem').filter({ hasText: text });
const confirmButton = (section: Locator) => section.getByRole('button', { name: 'Confirm' });

/** Drafts a guide from the answer that a real model once gave, and opens it. */
async function openDraft(page: Page, request: APIRequestContext, surgeryId = GALLBLADDER) {
  const created = await request.post(`${GUIDES_URL}/drafts`, { data: { surgeryId } });
  expect(created.status()).toBe(201);
  const { id } = await created.json();
  await page.goto(`/guides/${id}/review`);
  return (await (await request.get(`${GUIDES_URL}/${id}/review`)).json()) as DraftReview;
}

/** Settles the open problem in the first way that it offers. */
async function settle(page: Page) {
  const problem = openProblem(page);
  const numbers = problem.getByRole('form', { name: 'Fill in the numbers' });
  if (await problem.getByLabel('Daytime phone').isVisible()) {
    await problem.getByLabel('Daytime phone').fill('402-555-0136');
    await problem.getByLabel('After-hours phone').fill('402-555-0137');
    await problem.getByRole('button', { name: 'Save the numbers' }).click();
  } else if (await numbers.isVisible()) {
    const amounts = { 'The most they may lift': '10', Temperature: '101', Number: '2' };
    for (const [label, amount] of Object.entries(amounts)) {
      const box = numbers.getByLabel(label);
      if (await box.isVisible()) await box.fill(amount);
    }
    const unit = numbers.getByLabel('Unit');
    if (await unit.isVisible()) await unit.selectOption('weeks');
    await numbers.getByRole('button', { name: 'Save this line' }).click();
  } else if (await leaveOutButtons(page).first().isVisible()) {
    await leaveOutEach(page);
  } else {
    await problem.getByRole('button', { name: /^(Not needed|Keep as it is)$/ }).click();
  }
}

async function leaveOutEach(page: Page) {
  const buttons = leaveOutButtons(page);
  for (let left = await buttons.count(); left > 1; left--) {
    await buttons.first().click();
    await expect(buttons).toHaveCount(left - 1);
  }
  await buttons.click();
}

/** Does one thing, and waits until the page has moved the focus to the next one. */
async function finish(page: Page, act: () => Promise<void>) {
  const before = await whatIsLeft(page).innerText();
  await act();
  await expect(whatIsLeft(page)).not.toHaveText(before);
  await expect(page.locator(':focus')).toHaveAttribute('id', /^(problem-|topic-|approve$)/);
}

/** A draft takes up to 40 clicks, and the server checks the whole guide again after each. */
const TIME_TO_FINISH = 90_000;
/** The knee's takes the most clicks and the longest checks: over 90 seconds on a slow day in CI. */
const TIME_TO_FINISH_THE_KNEE = 150_000;

/** Settles and confirms what the focus moves to, until nothing is left. Returns its topics. */
async function finishDraft(page: Page, timeLimit = TIME_TO_FINISH): Promise<string[]> {
  test.setTimeout(timeLimit);
  const topics: string[] = [];
  await finish(page, () => settle(page)); // the phone numbers, which are in no topic
  while (await approveButton(page).isDisabled()) {
    const next = page.locator(':focus');
    topics.push(await next.evaluate((element) => element.closest('[id^="topic-"]')!.id));
    const isProblem = (await next.getAttribute('id'))!.startsWith('problem-');
    await finish(page, () => (isProblem ? settle(page) : confirmButton(next).click()));
  }
  return topics;
}

/** Returns the path of the patient page. */
async function approve(page: Page): Promise<string> {
  await approveButton(page).click();
  await page.getByRole('link', { name: 'Open the patient page' }).click();
  await expect(page.getByRole('heading', { name: 'After your surgery' })).toBeVisible();
  return new URL(page.url()).pathname;
}

for (const [surgeryId, pageCount] of Object.entries(SURGERIES)) {
  test(`a draft for ${surgeryId} can be settled, confirmed, approved and printed`, MAY_FREEZE, async ({
    page,
    request,
  }) => {
    await openDraft(page, request, surgeryId);
    await expect(
      page.getByText(
        `Drafted by AI from ${pageCount} published pages. Nobody has checked it yet.`
      )
    ).toBeVisible();

    await finishDraft(page, surgeryId === KNEE ? TIME_TO_FINISH_THE_KNEE : TIME_TO_FINISH);
    const path = await approve(page);

    const { credits } = await openGuide(request, path);
    expect(credits.length).toBeGreaterThan(1);
    const printout = joined(await printedPages(page));
    await page.goto(`${path}#guide`);
    for (const text of [AI_HELPED, ...credits]) {
      await expect(group(page, 'Who made this')).toContainText(text);
      expect(printout).toContain(withoutSpaces(text));
    }
  });
}

test.describe('A drafted line', () => {
  test('shows its passage right below it, without a click', async ({ page, request }) => {
    const { lines } = await openDraft(page, request);
    const sourced = lines.filter(({ passage }) => passage);
    expect(sourced.length).toBeGreaterThan(15);

    for (const { id, passage } of sourced) {
      const line = page.locator(`#line-${id}`);
      for (const part of passage!.excerpt) {
        await expect(line.getByText(`“${part}”`, { exact: true }).first()).toBeVisible();
      }
      await expect(line).toContainText(passage!.credit);
    }
  });

  test('never names the NHS for new words, but does for the passage', async ({ page, request }) => {
    await openDraft(page, request);

    const line = lineIn(topic(page, 'Food and drink'), REWORDED_LINE);

    await expect(line.getByText(ITS_PASSAGE)).toBeVisible();
    await expect(line).toContainText('Information from the NHS website');
    const credit = line.getByText('Patients see this credit:');
    await expect(credit).toContainText(OPEN_GOVERNMENT_LICENCE);
    await expect(credit).not.toContainText('NHS');
  });

  test('says so when it comes from the app and has no source', async ({ page, request }) => {
    await openDraft(page, request);

    await expect(lineIn(topic(page, 'Medicines'), 'Follow the medicine list')).toContainText(
      'From the app’s own list. It has no source.'
    );
  });

  test('keeps its passage in view while it is edited', async ({ page, request }) => {
    await openDraft(page, request);
    const food = topic(page, 'Food and drink');

    await lineIn(food, REWORDED_LINE).getByRole('button', { name: /^Edit line/ }).click();

    const form = food.getByRole('form', { name: /^Edit line/ });
    await expect(form.getByLabel('What patients will read')).toHaveValue(REWORDED_LINE);
    await expect(food.getByText(ITS_PASSAGE)).toBeVisible();
  });
});

test.describe('A topic', () => {
  test('is finished in one go, from the first to the last', async ({ page, request }) => {
    const { steps } = await openDraft(page, request);

    const visited = await finishDraft(page);

    const inOneGo = visited.filter((each, index) => each !== visited[index - 1]);
    expect(inOneGo).toEqual(steps.map((step) => `topic-${step.topic}`));
  });

  test('leaves open what someone went on to while it was being confirmed', async ({
    page,
    request,
  }) => {
    await openDraft(page, request);
    const confirmation = holdRequest(page, '**/topics/confirm');
    await confirmButton(topic(page, 'Medicines')).click();
    const lifting = topic(page, 'Lifting');
    await lifting.getByRole('button', { name: 'Problem: Blank' }).click();
    await (await confirmation).continue();
    await expect(topic(page, 'Medicines')).toContainText('Confirmed');
    await expect(lifting.getByRole('article')).toBeFocused();
  });

  test('can only be confirmed once nothing on it is open', async ({ page, request }) => {
    await openDraft(page, request, HERNIA);
    const activity = topic(page, 'Activity');
    await expect(activity).toContainText('This line says what its source says.');
    await expect(confirmButton(activity)).toBeHidden();

    await activity.getByRole('button', { name: 'Problem: Blank' }).click();
    await finish(page, () => settle(page));
    await expect(confirmButton(activity)).toBeHidden();
    await finish(page, () => settle(page)); // what the draft leaves out about activity

    await expect(activity).toBeFocused();
    await expect(confirmButton(activity)).toBeEnabled();
  });

  test('can be confirmed, and the confirmation undone', async ({ page, request }) => {
    await openDraft(page, request);
    const medicines = topic(page, 'Medicines');

    await confirmButton(medicines).click();
    await expect(medicines.getByText('Confirmed')).toBeVisible();
    await expect(page.getByText('1 of 10 topics are confirmed.')).toBeVisible();

    await medicines.getByRole('button', { name: 'Undo' }).click();
    await expect(confirmButton(medicines)).toBeVisible();
    await expect(page.getByText('Nobody has checked it yet.')).toBeVisible();
  });

  test('left unconfirmed keeps the guide from being approved', async ({ page, request }) => {
    await openDraft(page, request);
    await finishDraft(page);

    await topic(page, 'Bleeding').getByRole('button', { name: 'Undo' }).click();

    await expect(whatIsLeft(page)).toHaveText('No problems left, 1 topic to confirm');
    await expect(approveButton(page)).toBeDisabled();
  });

  test('shows below a limit what the sources say, and fills in no number', async ({
    page,
    request,
  }) => {
    await openDraft(page, request);

    await topic(page, 'Follow-up').getByRole('button', { name: 'Problem: Blank' }).click();

    await expect(openProblem(page).getByLabel('Number', { exact: true })).toHaveValue('');
    await expect(openProblem(page)).toContainText('Published sources disagree on this');
    await expect(openProblem(page)).toContainText('in 1 to 2 weeks');
    await expect(openProblem(page)).toContainText('in about 1 month');
  });
});

test.describe('What is not in the draft', () => {
  test('is counted when a check dropped it, with the reason', async ({ page, request }) => {
    await openDraft(page, request);

    const notice = page.getByRole('region', { name: 'About this draft' });

    await expect(notice).toContainText('1 line was dropped before you saw it');
    await expect(notice).toContainText('a change in how soon to get help (1)');
  });

  test('is listed by page when no line uses it, closed at first', async ({ page, request }) => {
    await openDraft(page, request);
    const unused = page.getByRole('region', { name: 'Not used in the draft' });
    const piece = unused.getByText('do not fly for 48 hours after having a laparoscopy');
    await expect(piece).toBeHidden();

    await unused.getByText(/^Laparoscopy \(keyhole surgery\) \(\d+\)$/).click();

    await expect(piece).toBeVisible();
  });

  test('is a problem when it names a warning sign, until a line has it', async ({
    page,
    request,
  }) => {
    await openDraft(page, request, KNEE);
    const bleeding = topic(page, 'Bleeding');
    const leftOut = /^2 warning signs from .* are in no line: “something like a nosebleed/;
    await bleeding.getByRole('button', { name: leftOut }).click();
    await expect(openProblem(page)).toContainText('- Call if a bruise keeps getting bigger.');

    await openProblem(page).getByRole('button', { name: 'Write a line' }).click();
    const form = openProblem(page).getByRole('form', { name: 'Write a line' });
    await form
      .getByLabel('What patients will read')
      .fill('Call us if a cut or nosebleed doesn’t stop bleeding, or if a bruise gets bigger.');
    await form.getByRole('button', { name: 'Save' }).click();

    await expect(bleeding.getByText('Warning sign left out')).toBeHidden();
    await expect(confirmButton(bleeding)).toBeVisible();
  });
});

test.describe('A “do not” or a time that no line has', () => {
  const ABOUT_FOOD = 'Should the guide say this about food and drink too?';
  const NO_ALCOHOL = 'Do not drink alcohol for 48 hours.';
  const NO_SODA = 'Avoid soda and fizzy drinks.';

  const passage = (page: Page, text: string) =>
    openProblem(page).getByRole('listitem').filter({ hasText: text });

  async function openQuestion(page: Page, request: APIRequestContext) {
    await openDraft(page, request);
    await page.getByRole('button', { name: ABOUT_FOOD }).click();
    await expect(openProblem(page)).toBeFocused();
  }

  test('is one question for each topic, with every passage and its source', async ({
    page,
    request,
  }) => {
    await openQuestion(page, request);
    await expect(leaveOutButtons(page)).toHaveCount(3);
    await expect(passage(page, NO_ALCOHOL)).toContainText('Information from the NHS website');
    await expect(passage(page, NO_SODA)).toContainText('Recovering After Emergency');
  });

  test('becomes a line with one click, and the next passage follows', async ({ page, request }) => {
    await openQuestion(page, request);

    await passage(page, NO_ALCOHOL).getByRole('button', { name: 'Add this line' }).click();

    await expect(leaveOutButtons(page)).toHaveCount(2);
    await expect(openProblem(page)).toBeFocused();
    await expect(openProblem(page)).toContainText(ABOUT_FOOD);
    await expect(lineIn(topic(page, 'Food and drink'), NO_ALCOHOL).last()).toBeVisible();
  });

  test('can be left out, and the answer undone', async ({ page, request }) => {
    await openQuestion(page, request);

    await passage(page, NO_SODA).getByRole('button', { name: 'Leave it out' }).click();
    await expect(leaveOutButtons(page)).toHaveCount(2);

    const answers = page.getByRole('region', { name: 'Your changes' });
    const answer = answers.getByRole('listitem').filter({ hasText: 'Left out' });
    await expect(answer).toContainText(NO_SODA);
    await answer.getByRole('button', { name: 'Undo' }).click();
    await expect(answer).toBeHidden();
    await expect(leaveOutButtons(page)).toHaveCount(3);
  });
});

test('a guide from the clinic’s own sheet doesn’t say that AI helped', async ({ page }) => {
  await openSample(page);

  await expect(page.getByText('Drafted by AI')).toBeHidden();
  await expect(page.getByRole('region', { name: 'Your sheet, line by line' })).toBeVisible();
});

for (const [device, viewport] of Object.entries(DEVICES)) {
  test(`a draft is accessible on a ${device}`, async ({ page, request }) => {
    await page.setViewportSize(viewport);
    await openDraft(page, request);
    await expectGoodPage(page);
    await page.getByText(/^Treatment for Gallstones \(\d+\)$/).click();
    await confirmButton(topic(page, 'Medicines')).click();
    await topic(page, 'Lifting').getByRole('button', { name: 'Problem: Blank' }).click();
    await expectGoodPage(page);
    await page.getByRole('button', { name: /^Should the guide say this about activity/ }).click();
    await expectGoodPage(page);
  });
}
