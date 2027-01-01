import { expect, Locator, Page, test } from '@playwright/test';
import { DEVICES } from './accessibility';
import { alert, check, expectGoodPage, fillIn, REVIEW_PAGE, sheetLines } from './clinic';
import { group, guideWith, publish } from './patient';
import { joined, printedPages, timesIn } from './printout';

const LIST = 'At home:\nDriving\nSwimming';
const OK_LIST = 'At home: These are OK:\nDriving\nSwimming';
const DONT_LIST = 'At home: Avoid these:\nDriving\nSwimming';
const UNCLEAR = /whether “At home” says what to do/;

const TABLE = 'Activity\tYes\tNo\nWalking\t✓\t\nStairs\t✓\t\nDriving\t\t✓\nSwimming\t\t✓';
const UNREADABLE = /Patients can’t read this table as it is/;
const LINES = ['You may walk and use stairs.', 'Do not drive.', 'Do not swim.'];
const QUESTION = 'We found no line about this';

const THINGS_TABLE = 'Item\tYes\tNo\nChew gum\t\t✓\nFish oil\t\t✓\nMop floors\t\t✓';
const ONLY_THINGS = 'Chew gum, fish oil, mop floors';
const ONLY_NAMES = /names things without saying whether they are OK/;

const openProblem = (page: Page) => page.getByRole('article');
const button = (page: Page, name: string) => openProblem(page).getByRole('button', { name });
const changes = (page: Page) => page.getByRole('region', { name: 'Your changes' });
const messages = (page: Page, message: RegExp) =>
  page.getByRole('region', { name: /to settle$/ }).getByRole('heading', { name: message });

async function openPasted(page: Page, text: string, message: RegExp) {
  await fillIn(page, { surgery: 'tonsil-removal', text });
  await check(page);
  await expect(page).toHaveURL(REVIEW_PAGE);
  await openProblemAbout(page, message);
}

async function openProblemAbout(page: Page, message: RegExp) {
  if (!(await openProblem(page).getByRole('heading', { name: message }).isVisible())) {
    await page.getByRole('button', { name: message }).click();
  }
  await expect(openProblem(page)).toBeFocused();
}

async function writeOut(page: Page, text: string) {
  await button(page, 'Write out line 1').click();
  await openProblem(page).getByLabel('What patients will read').fill(text);
  await button(page, 'Save lines').click();
}

/** Drags the mouse from the first cell of a row to the last cell of another, and copies that. */
async function copyRows(page: Page, first: number, last: number) {
  const rows = openProblem(page).getByRole('region', { name: 'What it says now' }).getByRole('row');
  const start = await boxOf(rows.nth(first).getByRole('cell').first());
  const end = await boxOf(rows.nth(last).getByRole('cell').last());
  await page.mouse.move(start.x + 1, start.y + start.height / 2);
  await page.mouse.down();
  await page.mouse.move(end.x + end.width - 1, end.y + end.height / 2, { steps: 5 });
  await page.mouse.up();
  await page.keyboard.press('ControlOrMeta+C');
}

async function boxOf(cell: Locator) {
  const box = await cell.boundingBox();
  if (!box) throw new Error('The cell isn’t on the screen');
  return box;
}

test.describe('A list with an unclear heading', () => {
  test.beforeEach(async ({ page }) => {
    await openPasted(page, LIST, UNCLEAR);
  });

  for (const [name, text] of [
    ['These are OK', OK_LIST],
    ['These are don’ts', DONT_LIST],
  ] as const) {
    test(`is settled with “${name}”`, async ({ page }) => {
      await button(page, name).click();
      await expect(sheetLines(page).first()).toContainText(text);
      await expect(messages(page, UNCLEAR)).toHaveCount(0);
      await expect(openProblem(page)).toBeFocused();
    });
  }

  test('says beside each button what patients will read', async ({ page }) => {
    await expect(button(page, 'These are OK')).toHaveAccessibleDescription(
      'Patients read “At home: These are OK:” above the list, under “Do”.'
    );
    await expect(button(page, 'These are don’ts')).toHaveAccessibleDescription(
      'Patients read “At home: Avoid these:” above the list, under “Avoid”.'
    );
  });

  test('stands under “Medicines” if that is its topic, whichever button is used', async ({
    page,
  }) => {
    await button(page, 'Edit line 1').click();
    await openProblem(page).getByLabel('Topic').selectOption('Medicines');
    await button(page, 'Save').click();
    await expect(changes(page)).toBeVisible();
    await openProblemAbout(page, UNCLEAR);
    await expect(button(page, 'These are OK')).toHaveAccessibleDescription(
      'Patients read “At home: These are OK:” above the list, under “Medicines”.'
    );
    await expect(button(page, 'These are don’ts')).toHaveAccessibleDescription(
      'Patients read “At home: Avoid these:” above the list, under “Medicines”.'
    );
  });

  test('is settled with the keyboard', async ({ page }) => {
    await page.keyboard.press('Tab');
    await expect(button(page, 'These are OK')).toBeFocused();
    await page.keyboard.press('Tab');
    await expect(button(page, 'These are don’ts')).toBeFocused();
    await page.keyboard.press('Enter');
    await expect(sheetLines(page).first()).toContainText(DONT_LIST);
  });

  test('is unclear again after an undo', async ({ page }) => {
    await button(page, 'These are don’ts').click();
    await changes(page).getByRole('button', { name: /^Undo/ }).click();
    await expect(messages(page, UNCLEAR)).toHaveCount(1);
  });

  test('can still be edited by hand', async ({ page }) => {
    await button(page, 'Edit line 1').click();
    await expect(openProblem(page).getByLabel('What patients will read')).toHaveValue(LIST);
  });
});

test('A list about mistakes can only be what not to do', async ({ page }) => {
  await openPasted(page, 'Common mistakes:\nDriving\nSwimming', /“Common mistakes” says/);
  await expect(button(page, 'These are don’ts')).toBeVisible();
  await expect(button(page, 'These are OK')).toHaveCount(0);
});

test('A list with a limit in it has to be written out', async ({ page }) => {
  await openPasted(page, 'At home:\nDriving\nStairs with help', UNCLEAR);
  await expect(openProblem(page).getByRole('button')).toHaveText(['Edit', 'Delete']);
});

for (const [text, title, otherTitle] of [
  [OK_LIST, 'Do', 'Avoid'],
  [DONT_LIST, 'Avoid', 'Do'],
] as const) {
  test(`Patients read the list under “${title}”, on paper too`, async ({ page, request }) => {
    const rest = [
      { topic: 'activity', text: 'Rest often.' },
      { topic: 'activity', text: 'Do not smoke.' },
    ];
    await page.goto(await publish(request, guideWith({ topic: 'activity', text }, ...rest)));
    await expect(group(page, title)).toContainText(text);
    await expect(group(page, otherTitle)).not.toContainText('Driving');
    expect(timesIn(joined(await printedPages(page)), text)).toBe(1);
  });
}

test.describe('A table that patients can’t read', () => {
  test.beforeEach(async ({ page }) => {
    await openPasted(page, TABLE, UNREADABLE);
  });

  test('stays in view while it is written out', async ({ page }) => {
    await button(page, 'Write out line 1').click();
    const text = openProblem(page).getByLabel('What patients will read');
    await expect(text).toBeFocused();
    await expect(text).toHaveValue('');
    const table = openProblem(page).getByRole('region', { name: 'What it says now' });
    await expect(table.getByRole('cell', { name: 'Swimming' })).toBeInViewport();
  });

  test('becomes several lines in one save', async ({ page }) => {
    await writeOut(page, LINES.join('\n'));
    for (const [index, line] of LINES.entries()) {
      await expect(sheetLines(page).nth(index)).toContainText(line);
    }
    await expect(messages(page, UNREADABLE)).toHaveCount(0);
    await expect(openProblem(page)).toBeFocused();
  });

  test('stays until someone answers for the items in no line', async ({ page }) => {
    await writeOut(page, 'You may walk.');
    const question = alert(page, QUESTION);
    await expect(question).toBeFocused();
    await expect(question.getByRole('listitem')).toHaveText(['Stairs', 'Driving', 'Swimming']);
    await expect(messages(page, UNREADABLE)).toHaveCount(1);
  });

  test('is settled once its other items are written, too', async ({ page }) => {
    await writeOut(page, 'You may walk.');
    await expect(alert(page, QUESTION)).toBeVisible();
    await openProblem(page).getByLabel('What patients will read').fill(LINES.join('\n'));
    await button(page, 'Save lines').click();
    await expect(sheetLines(page)).toHaveCount(LINES.length);
  });

  test('is settled without the items that are left out', async ({ page }) => {
    await writeOut(page, 'You may walk.');
    await button(page, 'Leave them out').click();
    await expect(sheetLines(page)).toHaveCount(1);
    await expect(sheetLines(page).first()).toContainText('You may walk.');
  });

  test('is deleted only after the same question', async ({ page }) => {
    await button(page, 'Delete line 1').click();
    await expect(alert(page, QUESTION)).toBeFocused();
    await button(page, 'Leave them out').click();
    await expect(sheetLines(page)).toHaveCount(0);
  });

  test('is written out from the sheet, too', async ({ page }) => {
    await sheetLines(page).getByRole('button', { name: 'Edit line 1' }).click();
    const form = page.getByRole('form', { name: 'Write out line 1' });
    await form.getByLabel('What patients will read').fill(LINES.join('\n'));
    await form.getByRole('button', { name: 'Save lines' }).click();
    await expect(sheetLines(page)).toHaveCount(LINES.length);
  });

  test('keeps what was typed when another problem is opened', async ({ page }) => {
    await button(page, 'Write out line 1').click();
    await openProblem(page).getByLabel('What patients will read').fill('You may walk.');
    await messages(page, /./).getByRole('button').first().click();
    const form = page.getByRole('form', { name: 'Write out line 1' });
    await expect(form.getByLabel('What patients will read')).toHaveValue('You may walk.');
  });
});

test.describe('Rows copied from a table that patients can’t read', () => {
  for (const [name, table, copied] of [
    ['with a ✓ under “No”', TABLE, TABLE],
    ['with an empty cell', 'Now\tLater\nWalk\tDrive\n\tSwim', 'Now\tLater\nWalk\tDrive\nSwim'],
  ]) {
    test(`are asked about again, ${name}`, async ({ page }) => {
      await openPasted(page, table, UNREADABLE);
      await button(page, 'Write out line 1').click();
      await copyRows(page, 0, table.split('\n').length - 1);
      const text = openProblem(page).getByLabel('What patients will read');
      await text.press('ControlOrMeta+V');
      await expect(text).toHaveValue(copied);
      await button(page, 'Save lines').click();
      await expect(text).toHaveCount(0);
      await expect(messages(page, UNREADABLE)).toHaveCount(1);
      await expect(sheetLines(page)).toHaveCount(1);
    });
  }
});

test.describe('A line that only names items of a table', () => {
  test.beforeEach(async ({ page }) => {
    await openPasted(page, THINGS_TABLE, UNREADABLE);
    await writeOut(page, ONLY_THINGS);
    await openProblemAbout(page, ONLY_NAMES);
  });

  for (const [name, opening] of [
    ['These are OK', 'These are OK:'],
    ['These are don’ts', 'Avoid these:'],
  ]) {
    test(`is settled with “${name}”`, async ({ page }) => {
      await button(page, name).click();
      await expect(sheetLines(page).first()).toContainText(`${opening}\n${ONLY_THINGS}`);
      await expect(messages(page, ONLY_NAMES)).toHaveCount(0);
    });
  }

  test('is settled with the keyboard', async ({ page }) => {
    await page.keyboard.press('Tab');
    await expect(button(page, 'These are OK')).toBeFocused();
    await page.keyboard.press('Tab');
    await page.keyboard.press('Enter');
    await expect(sheetLines(page).first()).toContainText('Avoid these:');
  });

  test('can become a line for each item', async ({ page }) => {
    await writeOut(page, 'You may take fish oil.\nDo not chew gum or mop floors.');
    await expect(sheetLines(page)).toHaveCount(2);
    await expect(messages(page, ONLY_NAMES)).toHaveCount(0);
  });
});

test('A single item of a table is asked about, too', async ({ page }) => {
  await openPasted(page, THINGS_TABLE, UNREADABLE);
  await writeOut(page, 'Do not mop floors or take fish oil.\n\nChew gum');
  await openProblemAbout(page, ONLY_NAMES);
  await button(page, 'These are don’ts').click();
  await expect(sheetLines(page).nth(1)).toContainText('Avoid these:\nChew gum');
});

for (const [device, viewport] of Object.entries(DEVICES)) {
  test.describe(`On a ${device}`, () => {
    test.use({ viewport });

    test('the buttons for an unclear list are accessible', async ({ page }) => {
      await openPasted(page, LIST, UNCLEAR);
      await expectGoodPage(page);
    });

    test('the buttons for the items of a table are accessible', async ({ page }) => {
      await openPasted(page, THINGS_TABLE, UNREADABLE);
      await writeOut(page, ONLY_THINGS);
      await openProblemAbout(page, ONLY_NAMES);
      await expectGoodPage(page);
    });

    test('a table and the question about its items are accessible', async ({ page }) => {
      await openPasted(page, TABLE, UNREADABLE);
      await writeOut(page, 'You may walk.');
      await expect(alert(page, QUESTION)).toBeVisible();
      await expectGoodPage(page);
    });
  });
}
