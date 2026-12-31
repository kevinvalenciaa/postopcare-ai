import { expect, Page, test } from '@playwright/test';
import { GROUPS } from '../src/components/patient/groups';
import { startsInFirstWeek, whenLabel } from '../src/lib/guideDays';
import { repeatsPrintedHeadings } from '../src/lib/repeatedHeadings';
import type { GuideLine } from '../src/types/patientGuide';
import { guideWith, Line, openGuide, publish } from './patient';
import { PaperSize, PrintedRow, printedRows, timesIn, withoutSpaces } from './printout';

const PAPER_SIZES: PaperSize[] = ['Letter', 'A4'];
const EXAMPLES = ['gallbladder-demo', 'hernia-demo', 'knee-demo'];
const LARGEST_GAP = 126; // points, or 1.75 inches, with the margin of the page

const TITLES = Object.values(GROUPS).map(({ title }) => withoutSpaces(title));
const PERIODS = ['First week', 'After the first week'].map(withoutSpaces);

/** Words that have to stay together on paper, and what has to stand above them on that page. */
interface Fragment {
  text: string;
  title: string;
  /** Null in "Get help", which is for any time. */
  period: string | null;
  /** With whom it is for and its days, if it says so. */
  opening: string | null;
}

function fragmentsOf(line: GuideLine): Fragment[] {
  const isAdvice = ['do', 'avoid', 'medicines'].includes(line.group);
  const condition = line.condition ?? '';
  const opening = line.opening ?? line.introduction;
  const days = line.opening && whenLabel(line);
  const below = opening === null ? condition + line.text : line.text.slice(opening.length);
  const parts = line.opening === null ? [below] : below.trim().split('\n');
  return parts.map((part) => ({
    text: withoutSpaces(part),
    title: withoutSpaces(GROUPS[line.group].title),
    period: isAdvice ? PERIODS[startsInFirstWeek(line) ? 0 : 1] : null,
    opening: opening && withoutSpaces(condition + opening + (days ? `(${days})` : '')),
  }));
}

const textOf = (rows: PrintedRow[]) => rows.map(({ text }) => text).join('');

/** The last of these headings above a place on the page. */
function nearestAbove(rows: PrintedRow[], position: number, headings: string[]) {
  let start = 0;
  let nearest: string | null = null;
  for (const { text } of rows) {
    if (start >= position) break;
    if (headings.includes(text)) nearest = text;
    start += text.length;
  }
  return nearest;
}

/**
 * The last of these openings above a place on the page. They can take up several rows, and one can
 * end like another: "If you have stitches to remove: Do not:" is not just "Do not:".
 */
function openingAbove(rows: PrintedRow[], position: number, openings: string[]) {
  const above = textOf(rows).slice(0, position);
  const endOf = (text: string) => above.lastIndexOf(text) + text.length;
  const printed = openings.filter((text) => above.includes(text));
  const [last] = printed.sort(
    (one, other) => endOf(other) - endOf(one) || other.length - one.length
  );
  return last ?? null;
}

function expectWholeBelowItsHeadings(pages: PrintedRow[][], lines: GuideLine[]) {
  const fragments = lines.flatMap(fragmentsOf);
  const openings = fragments.flatMap(({ opening }) => opening ?? []);
  for (const { text, title, period, opening } of fragments) {
    const rows = pages.find((each) => textOf(each).includes(text));
    expect(rows, `“${text}” is whole on a page`).toBeDefined();
    const position = textOf(rows!).indexOf(text);
    expect(nearestAbove(rows!, position, TITLES), `the group above “${text}”`).toBe(title);
    if (period) {
      expect(nearestAbove(rows!, position, PERIODS), `the time above “${text}”`).toBe(period);
    }
    if (opening) {
      expect(openingAbove(rows!, position, openings), `the opening above “${text}”`).toBe(opening);
    }
  }
}

function expectOnce(pages: PrintedRow[][], lines: GuideLine[]) {
  const printout = pages.map(textOf).join('\n');
  for (const { text } of lines.flatMap(fragmentsOf)) {
    expect(timesIn(printout, text), `how often “${text}” is printed`).toBe(1);
  }
}

function expectNoHeadingAtTheBottom(pages: PrintedRow[][], lines: GuideLine[]) {
  const openings = lines.flatMap(fragmentsOf).flatMap(({ opening }) => opening ?? []);
  for (const rows of pages) {
    expect([...TITLES, ...PERIODS, 'Gethelp']).not.toContain(rows.at(-1)!.text);
    const endsWithOpening = openings.some((opening) => textOf(rows).endsWith(opening));
    expect(endsWithOpening, `“${rows.at(-1)!.text}” at the bottom`).toBe(false);
  }
}

async function expectGoodPages(page: Page, lines: GuideLine[], format: PaperSize) {
  const pages = await printedRows(page, format);
  expectOnce(pages, lines);
  expectWholeBelowItsHeadings(pages, lines);
  expectNoHeadingAtTheBottom(pages, lines);
  return pages;
}

const numbered = (count: number, text: (number: number) => string, fields: object): Line[] =>
  Array.from({ length: count }, (_, index) => ({
    topic: 'activity',
    text: text(index + 1),
    ...fields,
  }));

const rowsOf = (count: number, row: (number: number) => string) =>
  Array.from({ length: count }, (_, index) => row(index + 1)).join('\n');

/** A guide with every kind of list, which starts lower on the page with each line in front. */
function longGuide(linesInFront: number) {
  const signs = rowsOf(14, (number) => `- If you have sign ${number}s`);
  const activities = rowsOf(14, (number) => `Activity ${number}s`);
  const laterActivities = rowsOf(14, (number) => `Later activity ${number}s`);
  const steps = rowsOf(14, (number) => `- Do step ${number}s`);
  const longLine = 'Words that go on. '.repeat(18);
  return guideWith(
    ...numbered(linesInFront, (n) => `Call 911 for reason ${n}.`, { action_level: 'call_911' }),
    { topic: 'other', text: `Call us RIGHT AWAY:\n${signs}`, action_level: 'call_clinic' },
    ...numbered(6, (n) => `Tip ${n}. ${longLine}`, {}),
    ...numbered(14, (n) => `Do not: try thing ${n}.`, {}),
    ...numbered(14, (n) => `Do not: touch place ${n}.`, { option: 'stitches' }),
    {
      topic: 'wound_care',
      text: `Every day:\n${steps}`,
      option: 'stitches',
      first_day: 2,
      last_day: 9,
    },
    { topic: 'activity', text: `At home: Avoid these:\n${activities}` },
    ...numbered(6, (n) => `Pill advice ${n}. ${longLine}`, { topic: 'medicines' }),
    { topic: 'activity', text: `You may:\n${laterActivities}`, first_day: 42 },
    ...numbered(8, (n) => `Later tip ${n}. ${longLine}`, { first_day: 14 })
  );
}

for (const format of PAPER_SIZES) {
  test.describe(`Printed on ${format}`, () => {
    for (const example of EXAMPLES) {
      test(`${example} has every line below its headings, and a full first page`, async ({
        page,
        request,
      }) => {
        const path = `/h/${example}`;
        await page.goto(path);

        const [first] = await expectGoodPages(page, (await openGuide(request, path)).lines, format);

        expect(first.at(-1)!.height).toBeLessThan(LARGEST_GAP);
      });
    }

    test('a long guide has every line below its headings, wherever a page ends', async ({
      page,
      request,
    }) => {
      for (let linesInFront = 1; linesInFront <= 16; linesInFront++) {
        const path = await publish(request, longGuide(linesInFront));
        await page.goto(path);
        await expectGoodPages(page, (await openGuide(request, path)).lines, format);
      }
    });
  });
}

/** Safari sends no names of browsers. Nor does Chrome over http, unless it is on localhost. */
async function openWithoutNames(page: Page, path: string) {
  await page.route(`**${path}`, async (route) => {
    const headers = await route.request().allHeaders();
    delete headers['sec-ch-ua'];
    await route.fulfill({ response: await route.fetch({ headers }) });
  });
  await page.goto(path);
}

function expectListsOnOnePage(pages: PrintedRow[][], lines: GuideLine[]) {
  const fragments = lines.flatMap(fragmentsOf);
  for (const list of new Set(fragments.flatMap(({ opening }) => opening ?? []))) {
    const items = fragments.filter(({ opening }) => opening === list);
    const withItems = pages
      .map(textOf)
      .filter((text) => items.some((item) => text.includes(item.text)));
    expect(withItems, `the pages with “${list}”`).toHaveLength(1);
    expect(withItems[0]).toContain(list);
  }
}

function expectOpeningOnEachPage(pages: PrintedRow[][], opening: string, item: string) {
  const texts = pages.map(textOf).filter((text) => text.includes(item));
  expect(texts.length, `the pages with “${item}”`).toBeGreaterThan(1);
  for (const text of texts) {
    expect(text.slice(0, text.indexOf(item)), `what is above “${item}”`).toContain(opening);
  }
}

test.describe('In a browser that may not print a heading again', () => {
  test('a list stays on one page with its heading, wherever a page ends', async ({
    page,
    request,
  }) => {
    for (let linesInFront = 1; linesInFront <= 16; linesInFront++) {
      const path = await publish(request, longGuide(linesInFront));
      await openWithoutNames(page, path);
      const pages = await printedRows(page, 'Letter');
      const { lines } = await openGuide(request, path);
      expectOnce(pages, lines);
      expectListsOnOnePage(pages, lines);
    }
  });

  const LONG_LIST = `Do not:\n${rowsOf(80, (number) => `- Try thing ${number}s`)}`;
  for (const [kind, lines] of [
    ['one line', [{ topic: 'activity', text: LONG_LIST }]],
    ['neighboring lines', numbered(80, (number) => `Do not: Try thing ${number}s.`, {})],
  ] as const) {
    test(`a list in ${kind} that is longer than a page has its heading on each, if it can`, async ({
      page,
      request,
    }) => {
      await openWithoutNames(page, await publish(request, guideWith(...lines)));
      expectOpeningOnEachPage(await printedRows(page, 'Letter'), 'Donot:', 'Trything');
    });
  }

  for (const [browser, brands] of [
    ['one that sends no names, such as Safari or Firefox', null],
    ['one with a name of its own', '"Another Browser";v="1", "Not;A=Brand";v="24"'],
  ] as const) {
    test(`is ${browser}`, () => expect(repeatsPrintedHeadings(brands)).toBe(false));
  }
});
