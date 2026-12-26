import { APIRequestContext, expect, Page, test } from '@playwright/test';
import { extractText, getDocumentProxy } from 'unpdf';
import gallbladderSheet from '../src/backend/tests/fixtures/gallbladder_sheet.json';
import type { OpenGuide } from '../src/types/patientGuide';
import { DEVICES, expectNoViolations } from './accessibility';

// Both are added by src/backend/tests/offline_app.py.
const PUBLISH_URL = 'http://127.0.0.1:8000/test/patient-links';
const LINK_THAT_FAILS = '/h/api-failure';

const API_URL = 'http://127.0.0.1:8000/api/patient-guides';
/** The clinic's lines, then every line its source packet suggests. */
const gallbladderGuide = { ...gallbladderSheet, packet: 'keyhole_gallbladder_removal' };

const DEMO_BANNER = 'Demo. Not reviewed by a clinician. Not medical advice.';
const NOT_LOADED =
  'We can’t load your guide. Call the number on your printed copy. In an emergency, call 911.';
const TODAY = new Date('2026-03-10T09:00:00');
const TWO_DAYS_AGO = '2026-03-08';
const THREE_DAYS_AGO = '2026-03-07';
const ONE_WEEK_AGO = '2026-03-03';
const SCREENS = ['', '#help', '#guide'];
const TOPICS = [
  'pain',
  'medicines',
  'nausea',
  'bleeding',
  'infection',
  'clot_signs',
  'food',
  'activity',
  'lifting',
  'showering',
  'wound_care',
  'driving',
  'work',
  'follow_up',
  'other',
];
const ACTION_LEVELS = ['call_911', 'call_clinic', 'normal', 'none'];

interface Line {
  topic: string;
  text: string;
  [field: string]: unknown;
}

type State = { approved?: boolean; withdrawn?: boolean };

/** Publishes a guide and returns the path of its patient page. */
async function publish(request: APIRequestContext, content: object = gallbladderGuide, state: State = {}) {
  const response = await request.post(PUBLISH_URL, { data: content, params: { ...state } });
  expect(response.ok()).toBe(true);
  return (await response.json()) as string;
}

/** What the API says a published page has to show. */
async function openGuide(request: APIRequestContext, path: string) {
  const response = await request.get(path.replace('/h', API_URL));
  expect(response.ok()).toBe(true);
  return (await response.json()) as OpenGuide;
}

function guideWith(...lines: Line[]) {
  return { ...gallbladderSheet, lines };
}

/** A line for every topic at every action level: far more than two pages. */
function longGuide() {
  return guideWith(
    ...TOPICS.flatMap((topic) =>
      ACTION_LEVELS.map((action_level) => ({
        topic,
        action_level,
        text: `Line about ${topic} with level ${action_level}. ${'More words. '.repeat(20)}End of ${topic} ${action_level}.`,
      }))
    )
  );
}

function group(page: Page, title: string) {
  return page.getByRole('heading', { name: title, exact: true }).locator('..');
}

function lineWith(page: Page, text: string | RegExp) {
  return page.getByRole('listitem').filter({ hasText: text });
}

async function pickSurgeryDate(page: Page, date: string) {
  await page.getByLabel('When was your surgery?').fill(date);
}

/** The text of each printed page, without spaces, so line breaks on paper don't matter. */
async function printedPages(page: Page) {
  const pdf = await getDocumentProxy(new Uint8Array(await page.pdf()));
  const { text } = await extractText(pdf);
  // Inter draws both apostrophes with one glyph, so the PDF returns the other character.
  return text.map((pageText) => withoutSpaces(pageText.replaceAll('ʼ', '’')));
}

function withoutSpaces(text: string) {
  return text.replace(/\s/g, '');
}

/** The printout as one text, since a guide can continue on the next page. */
function joined(pages: string[]) {
  const banner = withoutSpaces(DEMO_BANNER);
  return pages.map((text) => text.replace(banner, '').replace(/Page\d+of\d+/, '')).join('');
}

function timesIn(printout: string, text: string) {
  return printout.split(withoutSpaces(text)).length - 1;
}

/** The type size of a text on paper, in points. */
async function printedPoints(page: Page, text: string) {
  const printed = page.getByText(text, { exact: true }).locator('visible=true');
  const pixels = await printed.evaluate((element) => parseFloat(getComputedStyle(element).fontSize));
  return (pixels * 72) / 96;
}

test.describe('Today', () => {
  test.beforeEach(({ page }) => page.clock.setFixedTime(TODAY));

  test('opens first, with the first 24 hours until a date is picked', async ({ page, request }) => {
    await page.goto(await publish(request));

    await expect(page.getByRole('heading', { name: 'First 24 hours' })).toBeVisible();
    await expect(group(page, 'Do')).toContainText('Have someone stay with you');
    await expect(group(page, 'Do')).not.toContainText('You may shower after 48 hours.');
  });

  test('sorts the lines of the current day', async ({ page, request }) => {
    await page.goto(await publish(request));
    await pickSurgeryDate(page, TWO_DAYS_AGO);

    await expect(page.getByRole('heading', { name: '2 days after surgery' })).toBeVisible();
    await expect(group(page, 'Do')).toContainText('Eat small meals at first.');
    await expect(group(page, 'Do')).not.toContainText('Have someone stay with you');
    await expect(group(page, 'Avoid')).toContainText('Don’t lift more than 10 lb for 2 weeks.');
    await expect(group(page, 'Medicines')).toContainText('may cause severe stomach bleeding');
    await expect(group(page, 'Usually normal')).toContainText('more tired than normal');
  });

  test('puts Medicines after Avoid', async ({ page, request }) => {
    await page.goto(await publish(request));

    await expect(page.locator('#today').getByRole('heading', { level: 3 })).toHaveText([
      'Do',
      'Avoid',
      'Medicines',
      'Usually normal',
    ]);
  });

  test('has every line that is not a warning', async ({ page, request }) => {
    const content = longGuide();
    const advice = content.lines.filter((line) => !/call_/.test(String(line.action_level)));
    await page.goto(await publish(request, content));

    await expect(page.locator('#today').getByRole('listitem')).toHaveCount(advice.length);
  });

  test('says on what date a line ends', async ({ page, request }) => {
    await page.clock.setFixedTime(new Date('2026-01-02T09:00:00'));
    await page.goto(await publish(request));
    await pickSurgeryDate(page, '2025-12-23');

    await expect(lineWith(page, 'Don’t lift')).toHaveText(
      'Don’t lift more than 10 lb for 2 weeks. Until January 5'
    );
  });

  test('says how many days a line lasts until a date is picked', async ({ page, request }) => {
    await page.goto(await publish(request));

    await expect(lineWith(page, 'Don’t lift')).toHaveText(
      'Don’t lift more than 10 lb for 2 weeks. Day of surgery to 13 days after surgery'
    );
  });

  test('adds no days to a line without an end', async ({ page, request }) => {
    await page.goto(await publish(request));
    await pickSurgeryDate(page, ONE_WEEK_AGO);

    await expect(lineWith(page, 'Desk work')).toHaveText(
      'Desk work is usually fine after 1 to 2 weeks.'
    );
  });

  test('adds no days to a line that gives its time in hours', async ({ page, request }) => {
    const text = 'Have someone stay with you for the first 24 hours after surgery.';
    await page.goto(await publish(request));

    await expect(lineWith(page, 'Have someone stay')).toHaveText(text);
    await pickSurgeryDate(page, '2026-03-09');
    await expect(lineWith(page, 'Have someone stay')).toHaveText(text);
  });

  test('never says to keep the cuts dry and to shower on one day', async ({ page, request }) => {
    const content = guideWith(
      { topic: 'showering', text: 'Keep the cuts dry for 48 hours.', first_day: 0, last_day: 2 },
      { topic: 'showering', text: 'You may shower after 48 hours.', first_day: 3 }
    );
    await page.goto(await publish(request, content));

    for (const [surgeryDate, line] of [
      ['2026-03-10', 'Keep the cuts dry'],
      ['2026-03-09', 'Keep the cuts dry'],
      [TWO_DAYS_AGO, 'Keep the cuts dry'],
      [THREE_DAYS_AGO, 'You may shower'],
    ]) {
      await pickSurgeryDate(page, surgeryDate);
      await expect(lineWith(page, /Keep the cuts dry|You may shower/)).toHaveCount(1);
      await expect(lineWith(page, line)).toBeVisible();
    }
  });

  test('keeps the surgery date after a reload', async ({ page, request }) => {
    await page.goto(await publish(request));
    await pickSurgeryDate(page, TWO_DAYS_AGO);
    await page.reload();

    await expect(page.getByRole('heading', { name: '2 days after surgery' })).toBeVisible();
  });

  test('calls day 0 the day of surgery', async ({ page, request }) => {
    await page.goto(await publish(request));
    await pickSurgeryDate(page, '2026-03-10');

    await expect(page.getByRole('heading', { name: 'Day of surgery' })).toBeVisible();
  });

  test('shows the first 24 hours for a date after today', async ({ page, request }) => {
    await page.goto(await publish(request));
    await pickSurgeryDate(page, '2026-03-11');

    await expect(page.getByRole('heading', { name: 'First 24 hours' })).toBeVisible();
    await expect(page.getByText('This date is after today')).toBeVisible();
  });

  test('hides an empty group', async ({ page, request }) => {
    await page.goto(await publish(request, guideWith({ topic: 'food', text: 'Eat small meals.' })));

    await expect(group(page, 'Do')).toBeVisible();
    await expect(group(page, 'Avoid')).toBeHidden();
    await expect(group(page, 'Usually normal')).toBeHidden();
  });

  test('puts its condition in front of a line for some patients', async ({ page, request }) => {
    await page.goto(await publish(request));

    await expect(group(page, 'Do')).toContainText(
      'If you have stitches to remove: Your stitches need to come out at a follow-up visit.'
    );
  });
});

test('Today moves to the next day on a page left open overnight', async ({ page, request }) => {
  await page.clock.install({ time: new Date('2026-03-10T23:58:00') });
  await page.goto(await publish(request));
  await pickSurgeryDate(page, TWO_DAYS_AGO);
  await page.clock.runFor('05:00');

  await expect(page.getByRole('heading', { name: '3 days after surgery' })).toBeVisible();
});

test.describe('Get help', () => {
  test('shows whom to call for what, and that nobody is alerted', async ({ page, request }) => {
    await page.goto(await publish(request));
    await page.getByRole('link', { name: 'Get help' }).click();

    await expect(group(page, 'Call 911')).toContainText('chest pain or trouble breathing');
    await expect(group(page, 'Call us today')).toContainText('fever over 101°F');
    await expect(group(page, 'Call us today')).toContainText('555-0100');
    await expect(group(page, 'Call us today')).toContainText('555-0199');
    await expect(group(page, 'Usually normal')).toContainText('more tired than normal');
    await expect(page.getByText('This page doesn’t alert your clinic.')).toBeVisible();
  });

  test('is in view at the end of the full guide', async ({ page, request }) => {
    await page.goto(`${await publish(request, longGuide())}#guide-who`);

    await expect(page.getByRole('heading', { name: 'Who made this' })).toBeInViewport();
    await expect(page.getByRole('link', { name: 'Get help' })).toBeInViewport();
  });

  test('works with the network off after one load', async ({ page, context, request }) => {
    await page.goto(await publish(request));
    await context.setOffline(true);

    await page.getByRole('link', { name: 'Get help' }).click();
    await expect(group(page, 'Call 911')).toBeVisible();
    await page.goBack();
    await expect(page.getByRole('heading', { name: 'First 24 hours' })).toBeVisible();
    await page.getByRole('link', { name: 'Full guide' }).click();
    await page.getByRole('link', { name: 'Get help' }).click();
    await expect(group(page, 'Call us today')).toContainText('555-0100');
  });

  test('works without scripts', async ({ browser, request }) => {
    const context = await browser.newContext({ javaScriptEnabled: false });
    const page = await context.newPage();
    await page.goto(await publish(request));

    await page.getByRole('link', { name: 'Get help' }).click();

    await expect(group(page, 'Call 911')).toBeVisible();
    await expect(page.getByRole('heading', { name: 'First 24 hours' })).toBeHidden();
    await context.close();
  });

  test('does not dial in a demo', async ({ page, request }) => {
    await page.goto(`${await publish(request)}#help`);

    await expect(page.getByRole('button', { name: 'Call 911' })).toBeVisible();
    await expect(page.getByText('Call buttons don’t dial in this demo.')).toBeVisible();
    await expect(page.locator('a[href^="tel:"]')).toHaveCount(0);
  });

  test('dials from an approved guide', async ({ page, request }) => {
    const content = { ...gallbladderGuide, after_hours_phone: '(555) 555-0199 ext. 12' };
    await page.goto(`${await publish(request, content, { approved: true })}#help`);

    const linkTo = (name: string) => page.getByRole('link', { name });
    await expect(linkTo('Call 911')).toHaveAttribute('href', 'tel:911');
    await expect(linkTo('Daytime')).toHaveAttribute('href', 'tel:5550100');
    await expect(linkTo('After hours')).toHaveAttribute('href', 'tel:5555550199,12');
  });
});

test.describe('Full guide', () => {
  test('has every line open', async ({ page, request }) => {
    const content = longGuide();
    await page.goto(`${await publish(request, content)}#guide`);

    for (const { text } of content.lines) {
      await expect(page.locator('#guide').getByText(text)).toBeVisible();
    }
  });

  test('keeps every warning in one section', async ({ page, request }) => {
    const warnings = longGuide().lines.filter((line) => /call_/.test(String(line.action_level)));
    await page.goto(`${await publish(request, longGuide())}#guide`);

    await expect(group(page, 'Warning signs').getByRole('listitem')).toHaveCount(warnings.length);
  });

  test('adds no days to a line that gives its time in hours', async ({ page, request }) => {
    await page.goto(`${await publish(request)}#guide`);

    const shower = page.locator('#guide').getByRole('listitem').filter({ hasText: 'shower' });
    await expect(shower).toHaveText('You may shower after 48 hours.');
  });

  test('jumps to a section and stays on the full guide', async ({ page, request }) => {
    await page.goto(`${await publish(request)}#guide`);
    await page.getByRole('link', { name: 'Follow-up' }).click();

    await expect(page.getByRole('heading', { name: 'Follow-up' })).toBeInViewport();
    await expect(page.getByRole('heading', { name: 'Full guide' })).toBeVisible();
  });

  test('ends with who signed it, the version and the credits', async ({ page, request }) => {
    const path = await publish(request, gallbladderGuide, { approved: true });
    await page.goto(`${path}#guide`);

    const whoMadeThis = group(page, 'Who made this');
    await expect(whoMadeThis).toContainText('Approved by Dr. Ada Okafor (Surgeon) on');
    await expect(whoMadeThis).toContainText('Version 1.');
    for (const credit of (await openGuide(request, path)).credits) {
      await expect(whoMadeThis).toContainText(credit);
    }
  });
});

test.describe('Print', () => {
  for (const screen of SCREENS) {
    test(`has every line once when opened from ${screen || '#today'}`, async ({ page, request }) => {
      const path = await publish(request);
      await page.goto(path + screen);

      const printout = joined(await printedPages(page));

      for (const { text } of (await openGuide(request, path)).lines) {
        expect(timesIn(printout, text), text).toBe(1);
      }
    });
  }

  test('starts with the warning signs and whom to call', async ({ page, request }) => {
    await page.goto(await publish(request));

    const [first] = await printedPages(page);

    for (const text of [
      'Get help',
      'Call 911 for chest pain or trouble breathing.',
      'Call us for a fever over 101°F',
      'Daytime: 555-0100',
      'After hours: 555-0199',
    ]) {
      expect(first).toContain(withoutSpaces(text));
    }
  });

  test('ends with who signed it, the version, the credits and the link', async ({
    page,
    request,
  }) => {
    const path = await publish(request);
    await page.goto(path);

    const lastPage = (await printedPages(page)).at(-1);

    const { credits } = await openGuide(request, path);
    for (const text of ['Who made this', 'Version 1.', ...credits, path]) {
      expect(lastPage).toContain(withoutSpaces(text));
    }
  });

  test('says when a line applies', async ({ page, request }) => {
    await page.goto(await publish(request));

    expect(joined(await printedPages(page))).toContain(
      withoutSpaces('Keep the cuts dry for 2 days. (Day of surgery to 1 day after surgery)')
    );
  });

  test('adds no days to a line that gives its time in hours', async ({ page, request }) => {
    await page.goto(await publish(request));

    const printout = joined(await printedPages(page));

    expect(timesIn(printout, 'You may shower after 48 hours.')).toBe(1);
    expect(timesIn(printout, 'You may shower after 48 hours. (')).toBe(0);
  });

  test('puts lines that start later after the first week', async ({ page, request }) => {
    const content = guideWith(
      { topic: 'activity', text: 'You may run.', first_day: 8 },
      { topic: 'activity', text: 'You may walk.', first_day: 7 }
    );
    await page.goto(await publish(request, content));

    expect(joined(await printedPages(page))).toMatch(
      /Firstweek.*Youmaywalk\..*Afterthefirstweek.*Youmayrun\./
    );
  });

  test('has no heading for later lines when there are none', async ({ page, request }) => {
    await page.goto(await publish(request, guideWith({ topic: 'food', text: 'Eat small meals.' })));

    expect(joined(await printedPages(page))).not.toContain('Afterthefirstweek');
  });

  test('has large enough type to read on paper', async ({ page, request }) => {
    await page.goto(await publish(request));
    await page.emulateMedia({ media: 'print' });

    expect(await printedPoints(page, 'You may shower after 48 hours.')).toBeGreaterThanOrEqual(12);
    expect(
      await printedPoints(page, 'Day of surgery to 13 days after surgery')
    ).toBeGreaterThanOrEqual(12);
    expect(await printedPoints(page, 'Your clinic')).toBeGreaterThanOrEqual(9);
  });

  test('uses more pages rather than cut a long guide', async ({ page, request }) => {
    const content = longGuide();
    await page.goto(await publish(request, content));

    const pages = await printedPages(page);

    expect(pages.length).toBeGreaterThan(2);
    for (const { text } of content.lines) expect(timesIn(joined(pages), text), text).toBe(1);
  });

  test('has the demo banner on every page', async ({ page, request }) => {
    await page.goto(await publish(request, longGuide()));

    for (const printed of await printedPages(page)) {
      expect(printed).toContain(withoutSpaces(DEMO_BANNER));
    }
  });

  test('has no demo banner on an approved guide', async ({ page, request }) => {
    await page.goto(await publish(request, gallbladderGuide, { approved: true }));

    expect((await printedPages(page)).join('')).not.toContain('Demo.');
  });

  test('includes the QR code, already loaded before printing', async ({ page, request }) => {
    await page.goto(await publish(request));
    const qrCode = page.getByAltText('QR code for this guide');

    expect(await qrCode.evaluate((image: HTMLImageElement) => image.naturalWidth)).toBeGreaterThan(0);
    await page.emulateMedia({ media: 'print' });
    await expect(qrCode).toBeVisible();
  });
});

test.describe('Withdrawn guide', () => {
  test('says to call and shows none of its content', async ({ page, request }) => {
    await page.goto(await publish(request, gallbladderGuide, { withdrawn: true }));

    await expect(page.getByText('Your clinic has changed this guide. Call 555-0100.')).toBeVisible();
    const html = await page.content();
    for (const { text } of gallbladderSheet.lines) expect(html).not.toContain(text);
    expect(html).not.toContain(gallbladderGuide.operation_name);
  });

  test('keeps the demo banner on screen and paper, and does not dial', async ({
    page,
    request,
  }) => {
    await page.goto(await publish(request, gallbladderGuide, { withdrawn: true }));

    await expect(page.getByText(DEMO_BANNER)).toBeVisible();
    await expect(page.locator('a')).toHaveCount(0);
    const [printed] = await printedPages(page);
    expect(printed).toContain(withoutSpaces(DEMO_BANNER));
    expect(printed).toContain('555-0100');
  });

  test('dials if a clinician had approved it', async ({ page, request }) => {
    await page.goto(await publish(request, gallbladderGuide, { approved: true, withdrawn: true }));

    await expect(page.getByRole('link', { name: '555-0100' })).toHaveAttribute('href', 'tel:5550100');
    await expect(page.getByText(DEMO_BANNER)).toBeHidden();
  });
});

for (const [reason, path] of [
  ['an unknown link', '/h/no-such-link'],
  ['an API failure', LINK_THAT_FAILS],
]) {
  test(`${reason} shows whom to call and no way to the clinician tool`, async ({ page }) => {
    await page.goto(path);

    await expect(page.getByRole('heading')).toHaveText(NOT_LOADED);
    await expect(page.locator('a')).toHaveCount(0);
    expect(`${await page.title()} ${await page.innerText('body')}`).not.toMatch(/not found/i);
  });
}

test('text that contains a script shows as plain text', async ({ page, request }) => {
  const script = `<script>document.title = 'ran'</script><img src="x" onerror="document.title = 'ran'">`;
  const content = { ...guideWith({ topic: 'food', text: script }), operation_name: script };
  await page.goto(await publish(request, content));

  await expect(group(page, 'Do')).toContainText(script);
  await expect(page.getByRole('heading', { level: 1 })).toContainText(script);
  await expect(page.locator('img[src="x"]')).toHaveCount(0);
  await expect(page).not.toHaveTitle('ran');
});

for (const media of ['screen', 'print'] as const) {
  test(`a list inside a line keeps its line breaks and bullets on ${media}`, async ({
    page,
    request,
  }) => {
    const text = 'On stairs:\n- Have someone help you.\n- Go one step at a time.';
    await page.goto(await publish(request, guideWith({ topic: 'activity', text })));
    await page.emulateMedia({ media });

    expect(await lineWith(page, 'On stairs').first().innerText()).toBe(text);
  });
}

test('every screen works by keyboard', async ({ page, request }) => {
  await page.goto(await publish(request));

  await page.keyboard.press('Tab');
  await expect(page.getByRole('link', { name: 'Get help' })).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.locator('#help')).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(page.getByRole('link', { name: 'Back to today' })).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.locator('#today')).toBeFocused();
  await page.getByRole('link', { name: 'Full guide' }).focus();
  await page.keyboard.press('Enter');
  await expect(page.locator('#guide')).toBeFocused();
  await page.getByRole('link', { name: 'Wound care' }).focus();
  await page.keyboard.press('Enter');
  await expect(page.locator('#guide-wound')).toBeFocused();
});

test.describe('Accessibility', () => {
  for (const [device, viewport] of Object.entries(DEVICES)) {
    for (const screen of SCREENS) {
      test(`${screen || '#today'} meets WCAG 2.1 AA on a ${device}`, async ({ page, request }) => {
        await page.setViewportSize(viewport);
        await page.goto((await publish(request)) + screen);
        await expectNoViolations(page);
      });
    }

    test(`the pages without a guide meet WCAG 2.1 AA on a ${device}`, async ({ page, request }) => {
      await page.setViewportSize(viewport);
      await page.goto('/h/no-such-link');
      await expectNoViolations(page);
      await page.goto(
        await publish(request, gallbladderGuide, { approved: true, withdrawn: true })
      );
      await expectNoViolations(page);
    });
  }
});
