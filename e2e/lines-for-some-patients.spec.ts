import { readFileSync } from 'node:fs';
import { APIRequestContext, expect, Page, test } from '@playwright/test';
import { DEVICES } from './accessibility';
import { check, expectGoodPage, fillIn, REVIEW_PAGE, sheetLines } from './clinic';
import { joined, printedPages, timesIn } from './printout';
import { MAY_FREEZE } from './tags';

const SHEET = readFileSync('src/backend/tests/fixtures/sheet_for_some_patients.txt', 'utf8');
const DRAIN_LINES = [
  'If you have a drain: Empty it twice a day',
  'If you have a drain: Write down how much comes out',
  'If you have a drain: Call us if the fluid smells bad',
];
const OTHER_LINES = [
  'Eat small meals.',
  'If you take a blood thinner, ask us when to start it again.',
  'If you take opioids, do not drive.',
  'If you take acetaminophen, do not take more than 3,000 mg in 24 hours.',
  'If you have a drain or a catheter, keep it dry.',
  'If your drain was removed, cover the spot for 2 days.',
  'You may shower 2 days after surgery.',
  'If you have stitches, keep them dry for 2 days.',
  'If you take a blood thinner or aspirin, call us before you take ibuprofen.',
];
const STITCHES_LINE = 'If you have stitches to take out, see us 10 days after surgery.';
const MEALS = 'Eat small meals.';
const FOR_DRAINS = 'Only patients with a drain';

const lineOf = (page: Page, text: string) => sheetLines(page).filter({ hasText: text });
const changes = (page: Page) => page.getByRole('region', { name: 'Your changes' });
const tap = (page: Page, name: string) => page.getByRole('checkbox', { name, exact: true });

async function openPasted(page: Page, text = SHEET) {
  await fillIn(page, { surgery: 'tonsil-removal', text });
  await page.getByLabel('Daytime phone').fill('402-555-0136');
  await page.getByLabel('After-hours phone').fill('402-555-0137');
  await check(page);
  await expect(page).toHaveURL(REVIEW_PAGE);
}

/** Opens the form of a line and chooses whom it is for, without saving. */
async function choose(page: Page, text: string, audience: string) {
  await lineOf(page, text).getByRole('button', { name: /^Edit line/ }).click();
  await page.getByLabel('Who it is for').selectOption(audience);
}

/** The open form has the same words as the saved line, so this waits until it is closed. */
async function save(page: Page) {
  await page.getByRole('button', { name: 'Save', exact: true }).click();
  await expect(page.getByLabel('Who it is for')).toHaveCount(0);
}

/** Keeps every open problem as it is, so that the guide can be approved. */
async function settleEverything(page: Page, request: APIRequestContext) {
  const guide = `http://127.0.0.1:8000/api/guides/${page.url().split('/').at(-2)}`;
  let review = await (await request.get(`${guide}/review`)).json();
  while (review.problems.length > 0) {
    const kept = await request.post(`${guide}/problems/keep`, {
      headers: { 'If-Match': review.revision },
      data: { key: review.problems[0].key },
    });
    expect(kept.ok(), await kept.text()).toBe(true);
    review = await kept.json();
  }
  await page.reload();
}

async function approve(page: Page) {
  await page.getByRole('button', { name: 'Approve', exact: true }).click();
  await expect(page.getByText('Version 1 is approved and locked')).toBeVisible();
}

test('a pasted sheet with drain lines becomes a copy for a patient without a drain', MAY_FREEZE, async ({
  page,
  request,
}) => {
  await openPasted(page);
  for (const line of DRAIN_LINES) await expect(lineOf(page, line)).toContainText(FOR_DRAINS);
  await settleEverything(page, request);
  await approve(page);

  await page.getByRole('link', { name: 'Fit to a patient' }).click();
  await tap(page, 'Stitches to take out').check();
  const leftOut = page.getByRole('heading', { name: /^You said these don’t apply/ }).locator('..');
  for (const line of DRAIN_LINES) await expect(leftOut).toContainText(line.split(': ')[1]);
  await expect(leftOut.locator('li:not(:has(li))')).toHaveCount(DRAIN_LINES.length);

  await page.getByRole('button', { name: 'Hand over this copy' }).click();
  await page.getByRole('link', { name: 'Open the patient page' }).click();
  await expect(page.locator('#guide')).toContainText(MEALS);
  const paper = joined(await printedPages(page));
  for (const line of DRAIN_LINES) expect(timesIn(paper, line.split(': ')[1]), line).toBe(0);
  for (const line of [...OTHER_LINES, STITCHES_LINE]) expect(timesIn(paper, line), line).toBe(1);
});

test.describe('Whom a line is for', () => {
  test('is shown on the lines whose words are clear, and on no other', async ({ page }) => {
    await openPasted(page);

    await expect(sheetLines(page).filter({ hasText: 'Only patients' })).toHaveCount(7);
    for (const line of [MEALS, 'a drain or a catheter', 'drain was removed', 'or aspirin']) {
      await expect(lineOf(page, line)).not.toContainText('Only patients');
    }
    await expect(page.getByText('7 lines are for some patients only.')).toBeVisible();
  });

  test('can be chosen, is listed as a change and can be undone', async ({ page }) => {
    await openPasted(page);
    await choose(page, MEALS, FOR_DRAINS);
    await save(page);
    await expect(lineOf(page, MEALS)).toContainText(FOR_DRAINS);
    await expect(changes(page).getByRole('listitem')).toContainText([
      'Now only for patients with a drain. It was for everyone.',
    ]);

    await changes(page).getByRole('button', { name: 'Undo' }).click();
    await expect(lineOf(page, MEALS)).not.toContainText(FOR_DRAINS);
    await expect(changes(page)).toContainText('You haven’t changed anything.');
  });

  test('can be set back to everyone', async ({ page }) => {
    await openPasted(page);
    await choose(page, DRAIN_LINES[0], 'Everyone');
    await save(page);

    await expect(lineOf(page, DRAIN_LINES[0])).not.toContainText('Only patients');
    await expect(changes(page)).toContainText('Now for everyone.');
  });

  test('follows the words of a new line until someone chooses', async ({ page }) => {
    await openPasted(page);
    await page.getByRole('button', { name: 'Add a line' }).click();
    const form = page.getByRole('form', { name: 'Add a line' });
    const audience = form.getByLabel('Who it is for');
    await expect(audience).toHaveValue('everyone');
    await form.getByLabel('What patients will read').fill('If you have a drain, pin it up.');
    await expect(audience).toHaveValue('drain');

    await audience.selectOption('Everyone');
    await form.getByLabel('What patients will read').fill('If you have a drain, pin it to you.');
    await form.getByRole('button', { name: 'Save' }).click();
    await expect(lineOf(page, 'pin it to you')).not.toContainText('Only patients');
  });

  test('is locked with the approved version', async ({ page, request }) => {
    await openPasted(page);
    await choose(page, MEALS, FOR_DRAINS);
    await save(page);
    await expect(lineOf(page, MEALS)).toContainText(FOR_DRAINS);
    await settleEverything(page, request);
    await approve(page);

    await expect(changes(page)).toContainText('Now only for patients with a drain.');
    await expect(changes(page).getByRole('button', { name: 'Undo' })).toHaveCount(0);
  });
});

test('a line that a clinician marked gets its condition in front', MAY_FREEZE, async ({
  page,
  request,
}) => {
  await openPasted(page);
  await choose(page, MEALS, FOR_DRAINS);
  await save(page);
  await expect(lineOf(page, MEALS)).toContainText(FOR_DRAINS);
  await settleEverything(page, request);
  await approve(page);
  await page.getByRole('link', { name: 'Open the patient page' }).click();

  await expect(page.locator('#guide')).toContainText(`If you have a drain: ${MEALS}`);
});

for (const [device, viewport] of Object.entries(DEVICES)) {
  test.describe(`On a ${device}`, () => {
    test.use({ viewport });

    test('a sheet with marked lines and an open form is accessible', async ({ page }) => {
      await openPasted(page);
      await choose(page, MEALS, FOR_DRAINS);
      await expectGoodPage(page);
    });

    test('a line can be marked with the keyboard alone', async ({ page }) => {
      await openPasted(page);
      await lineOf(page, MEALS).getByRole('button', { name: /^Edit line/ }).focus();
      await page.keyboard.press('Enter');
      const audience = page.getByLabel('Who it is for');
      await expect(audience).toBeVisible();
      while (!(await audience.evaluate((field) => field === document.activeElement))) {
        await page.keyboard.press('Tab');
      }
      await page.keyboard.type('Only patients with a d');
      await expect(audience).toHaveValue('drain');
      await page.keyboard.press('Tab');
      await page.keyboard.press('Enter');
      await expect(audience).toHaveCount(0);
      await expect(lineOf(page, MEALS)).toContainText(FOR_DRAINS);
    });
  });
}
