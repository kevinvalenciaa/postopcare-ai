import { expect, Locator, Page, test } from '@playwright/test';
import { DEVICES, expectNoViolations } from './accessibility';
import { group, guideWith, lineWith, publish } from './patient';
import { joined, printedPages, timesIn, withoutSpaces } from './printout';

const CALL_US = 'CALL OUR OFFICE AT 555-0142 IF YOU HAVE:';
const SIGNS = [
  'Fever over 101°F',
  'Chills',
  'Yellow skin or eyes',
  'Pus from a cut',
  'Pain that gets worse',
  'Vomiting that won’t stop',
  'No bowel movement for 3 days',
];
const DO_NOT = 'Do not:';
const BANS = ['drive', 'swim', 'lift more than 10 lb'];

const itemsOf = (introduction: string, items: string[], fields: object) =>
  items.map((item) => ({ topic: 'activity', text: `${introduction} ${item}`, ...fields }));
const GUIDE = guideWith(
  ...itemsOf(CALL_US, SIGNS, { action_level: 'call_clinic' }),
  ...itemsOf(DO_NOT, BANS, {})
);

/** What is drawn, without the words that only a screen reader gets. */
const shownText = (list: Locator) =>
  list.evaluate((element) => {
    const copy = element.cloneNode(true) as Element;
    copy.querySelectorAll('.sr-only').forEach((unseen) => unseen.remove());
    return copy.textContent ?? '';
  });

/** The outer list below a heading. */
const listBelow = (page: Page, title: string) => group(page, title).getByRole('list').first();

for (const [place, hash, title, introduction, items] of [
  ['Get help', '#help', 'Call us today', CALL_US, SIGNS],
  ['Today', '', 'Avoid', DO_NOT, BANS],
  ['the full guide', '#guide', 'Activity', DO_NOT, BANS],
] as const) {
  test(`shows an introduction once on ${place}, above its items`, async ({ page, request }) => {
    await page.goto((await publish(request, GUIDE)) + hash);

    const shown = withoutSpaces(await shownText(listBelow(page, title)));
    expect(shown).toBe(withoutSpaces([introduction, ...items].join('')));
  });
}

test('reads every item out with its introduction', async ({ page, request }) => {
  await page.goto(await publish(request, GUIDE));

  await expect(listBelow(page, 'Avoid')).toMatchAriaSnapshot(`
    - list:
      - listitem:
        - text: "Do not:"
        - list:
          - listitem: "Do not: drive"
          - listitem: "Do not: swim"
          - listitem: "Do not: lift more than 10 lb"
  `);
});

test('keeps the days of each item', async ({ page, request }) => {
  const content = guideWith(
    { topic: 'driving', text: 'Do not: drive for 1 week', first_day: 0, last_day: 6 },
    { topic: 'activity', text: 'Do not: swim for 2 weeks', first_day: 0, last_day: 13 }
  );
  await page.goto(await publish(request, content));

  await expect(lineWith(page, 'drive').last()).toHaveText(
    'Do not: drive for 1 week Day of surgery to 6 days after surgery'
  );
});

test('puts a condition in front of an introduction', async ({ page, request }) => {
  const content = guideWith(...itemsOf(DO_NOT, BANS, { option: 'opioid' }));
  await page.goto(await publish(request, content));

  const shown = withoutSpaces(await shownText(listBelow(page, 'Avoid')));
  expect(shown).toBe(
    withoutSpaces(`If you take opioid pain medicine: ${DO_NOT} ${BANS.join('')}`)
  );
});

for (const [reason, ...contents] of [
  ['different introductions', { text: 'Do not: drive' }, { text: 'Do not take: aspirin' }],
  ['a line in between', { text: 'Do not: drive' }, { text: 'No baths.' }, { text: 'Do not: swim' }],
  [
    'different conditions',
    { text: 'Do not: drive' },
    { text: 'Do not: swim', option: 'drain' },
  ],
  [
    'a colon that may not open a list',
    { text: 'Avoid ibuprofen: it can cause bleeding' },
    { text: 'Avoid ibuprofen: no Advil' },
  ],
] as [string, ...{ text: string }[]][]) {
  test(`keeps lines whole with ${reason}`, async ({ page, request }) => {
    const lines = contents.map((line) => ({ topic: 'activity', ...line }));
    await page.goto(`${await publish(request, guideWith(...lines))}#guide`);

    const guide = page.locator('#guide');
    for (const { text } of lines) await expect(guide.getByText(text, { exact: true })).toBeVisible();
    await expect(guide.getByRole('listitem').getByRole('list')).toHaveCount(0);
  });
}

test('keeps lines of two groups apart', async ({ page, request }) => {
  const content = guideWith(
    { topic: 'activity', text: 'For 2 weeks: Do not drive' },
    { topic: 'activity', text: 'For 2 weeks: Walk every day' }
  );
  await page.goto(`${await publish(request, content)}#guide`);

  const items = group(page, 'Activity').getByRole('listitem');
  await expect(items).toHaveText(['For 2 weeks: Do not drive', 'For 2 weeks: Walk every day']);
});

test.describe('Print', () => {
  test('has an introduction once, above its items', async ({ page, request }) => {
    await page.goto(await publish(request, GUIDE));

    const printout = joined(await printedPages(page));

    expect(timesIn(printout, CALL_US)).toBe(1);
    expect(timesIn(printout, DO_NOT)).toBe(1);
    const inOrder = [CALL_US, ...SIGNS, DO_NOT, ...BANS].map(withoutSpaces);
    const positions = inOrder.map((text) => printout.indexOf(text));
    expect(positions).not.toContain(-1);
    expect(positions).toEqual([...positions].sort((a, b) => a - b));
  });

  test('starts a list on the page that still has room for it', async ({ page, request }) => {
    const fill = Array.from({ length: 20 }, (_, i) => ({ topic: 'food', text: `Meal tip ${i}.` }));
    const bans = Array.from({ length: 20 }, (_, i) => `ban number ${i}.`);
    await page.goto(await publish(request, guideWith(...fill, ...itemsOf(DO_NOT, bans, {}))));

    const [first, second] = await printedPages(page);

    for (const text of [first, second]) {
      expect(text).toContain('bannumber');
      expect(timesIn(text, DO_NOT)).toBe(1);
    }
  });

  test('repeats an introduction on every page of a longer list', async ({ page, request }) => {
    const bans = Array.from({ length: 80 }, (_, i) => `ban number ${i}.`);
    await page.goto(await publish(request, guideWith(...itemsOf(DO_NOT, bans, {}))));

    const withBans = (await printedPages(page)).filter((text) => text.includes('bannumber'));

    expect(withBans.length).toBeGreaterThan(1);
    for (const text of withBans) expect(timesIn(text, DO_NOT)).toBe(1);
  });
});

for (const [device, viewport] of Object.entries(DEVICES)) {
  for (const screen of ['', '#help', '#guide']) {
    test(`lists on ${screen || '#today'} meet WCAG 2.1 AA on a ${device}`, async ({
      page,
      request,
    }) => {
      await page.setViewportSize(viewport);
      await page.goto((await publish(request, GUIDE)) + screen);
      await expectNoViolations(page);
    });
  }
}
