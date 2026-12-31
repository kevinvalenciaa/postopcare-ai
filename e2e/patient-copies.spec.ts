import { randomUUID } from 'node:crypto';
import { APIRequestContext, expect, Locator, Page, test } from '@playwright/test';
import { DEVICES } from './accessibility';
import { expectGoodPage } from './clinic';
import { gallbladderGuide, group, guideWith, Line, publishGuide } from './patient';
import { joined, printedPages, timesIn, withoutSpaces } from './printout';
import { readQrCode } from './qrCode';

const API_URL = 'http://127.0.0.1:8000';
const APP_URL = 'http://localhost:3000';

const STITCHES_LINE = 'Your stitches need to come out at a follow-up visit.';
const ACETAMINOPHEN_LINE = 'do not take more than 6 caplets in 24 hours';
const THINNER_LINE = 'Take your blood thinner at the same time each day.';
const IF_STITCHES = 'If you have stitches to remove:';
/** More than either screen has places to stop at. */
const MOST_TABS = 40;
const HELPER_TITLE = 'Caring for someone after Gallbladder removal (laparoscopic)';

/** With a line for one more choice, which its sources don't have. */
const GUIDE_TO_FIT = {
  ...gallbladderGuide,
  lines: [
    ...gallbladderGuide.lines,
    { topic: 'medicines', text: THINNER_LINE, option: 'blood_thinner', source: 'sheet' },
  ],
};

const fitPath = (id: string, code = '') => `/guides/${id}/fit${code && `?c=${code}`}`;
const handOverPath = (id: string, code = '') => `/guides/${id}/hand-over${code && `?c=${code}`}`;

const question = (page: Page, name: string) => page.getByRole('group', { name });
const tap = (page: Page, name: string) => page.getByRole('checkbox', { name, exact: true });
const changes = (page: Page) => page.getByRole('region', { name: 'What changes in this copy' });
const patientLink = (page: Page) => page.getByRole('link', { name: 'Open the patient page' });
const qrCode = (page: Page) => page.getByAltText('QR code for this copy');
/** The lines below one of the headings in "What changes in this copy". */
const change = (page: Page, title: string | RegExp) =>
  changes(page).getByRole('heading', { name: title }).locator('..');

async function openFit(
  page: Page,
  request: APIRequestContext,
  content: object = GUIDE_TO_FIT
) {
  const published = await publishGuide(request, content);
  await page.goto(fitPath(published.guideId));
  return published;
}

async function handOver(page: Page) {
  await page.getByRole('button', { name: 'Hand over this copy' }).click();
  await expect(page.getByRole('heading', { name: 'Hand over', level: 1 })).toBeVisible();
}

/** Fits a copy with two choices, hands it over and returns the patient's path. */
async function handOverWithTwoChoices(page: Page, request: APIRequestContext) {
  const published = await openFit(page, request);
  await tap(page, 'Stitches to take out').check();
  await tap(page, 'A blood thinner').check();
  await handOver(page);
  return { ...published, path: (await patientLink(page).getAttribute('href'))! };
}

/** Approves another version of a guide, as someone else could while a page is open. */
async function approveNextVersion(request: APIRequestContext, guideId: string) {
  const guide = `${API_URL}/api/guides/${guideId}`;
  const draft = await (await request.post(`${guide}/draft`)).json();
  const headers = { 'If-Match': draft.revision };
  const approval = await request.post(`${guide}/approval`, { headers, data: {} });
  expect(approval.ok(), await approval.text()).toBe(true);
}

async function pressTabTo(page: Page, target: Locator) {
  const isFocused = () => target.evaluate((element) => element === document.activeElement);
  for (let presses = 0; presses < MOST_TABS; presses++) {
    await page.keyboard.press('Tab');
    if (await isFocused()) return;
  }
  throw new Error(`${MOST_TABS} presses of Tab don’t reach ${target}`);
}

async function expectFittedPage(page: Page) {
  const guide = page.locator('#guide');
  await expect(guide).toContainText(STITCHES_LINE);
  await expect(guide).not.toContainText(IF_STITCHES);
  await expect(guide).toContainText(THINNER_LINE);
  await expect(guide).not.toContainText(ACETAMINOPHEN_LINE);
}

test.describe('Every combination of choices', () => {
  const OPTIONS = {
    drain: { label: 'A drain', condition: 'If you have a drain:' },
    stitches: { label: 'Stitches to take out', condition: IF_STITCHES },
    blood_thinner: { label: 'A blood thinner', condition: 'If you take a blood thinner:' },
    opioid: { label: 'An opioid', condition: 'If you take opioid pain medicine:' },
    acetaminophen: { label: 'Acetaminophen', condition: 'If you take acetaminophen:' },
  };
  type Option = keyof typeof OPTIONS;
  type Answer = Option[] | null;

  const GOING_HOME_WITH: Option[] = ['drain', 'stitches'];
  const MEDICINES: Option[] = ['blood_thinner', 'opioid', 'acetaminophen'];
  const READERS = { 'The patient': 'After your surgery', 'Someone who helps them': 'Caring for' };

  /** The screens that each line belongs on, beside the full guide and the paper. */
  const LINES: { line: Line; option?: Option; saysWhom?: boolean; screens: string[] }[] = [
    { line: { topic: 'food', text: 'Eat small meals.' }, screens: ['#today'] },
    {
      line: { topic: 'infection', text: 'Fever.', action_level: 'call_clinic' },
      screens: ['#help'],
    },
    {
      line: { topic: 'wound_care', text: 'Empty it daily.' },
      option: 'drain',
      screens: ['#today'],
    },
    {
      line: { topic: 'wound_care', text: 'If you have a drain, pin it up.' },
      option: 'drain',
      saysWhom: true,
      screens: ['#today'],
    },
    {
      line: { topic: 'food', text: 'No wine while you take opioids.' },
      option: 'opioid',
      saysWhom: true,
      screens: ['#today'],
    },
    {
      line: { topic: 'wound_care', text: 'They come out.' },
      option: 'stitches',
      screens: ['#today'],
    },
    {
      line: { topic: 'bleeding', text: 'A nosebleed.', action_level: 'call_clinic' },
      option: 'blood_thinner',
      screens: ['#help'],
    },
    {
      line: { topic: 'other', text: 'You can’t be woken up.', action_level: 'call_911' },
      option: 'opioid',
      screens: ['#help'],
    },
    {
      line: { topic: 'driving', text: 'Don’t drive on it.' },
      option: 'opioid',
      screens: ['#today'],
    },
    {
      line: { topic: 'nausea', text: 'An upset stomach.', action_level: 'normal' },
      option: 'opioid',
      screens: ['#today', '#help'],
    },
    {
      line: { topic: 'medicines', text: 'Six a day.' },
      option: 'acetaminophen',
      screens: ['#today'],
    },
  ];
  const GUIDE = guideWith(...LINES.map(({ line, option }) => ({ ...line, option: option ?? null })));

  /** Nobody answered, "none", and every choice of one or more. */
  function answersTo(options: Option[]): Answer[] {
    const subsets = options.reduce<Option[][]>(
      (found, option) => [...found, ...found.map((subset) => [...subset, option])],
      [[]]
    );
    return [null, ...subsets];
  }

  async function give(page: Page, answer: Answer, none: string) {
    if (answer?.length === 0) await tap(page, none).check();
    for (const option of answer ?? []) await tap(page, OPTIONS[option].label).check();
  }

  /** How often a line is in each place it belongs in, and how often with "If you ..." in front. */
  function expected(option: Option | undefined, goingHomeWith: Answer, medicines: Answer) {
    if (option === undefined) return { times: 1, timesWithCondition: 0 };
    const answer = GOING_HOME_WITH.includes(option) ? goingHomeWith : medicines;
    if (answer === null) return { times: 1, timesWithCondition: 1 };
    return { times: answer.includes(option) ? 1 : 0, timesWithCondition: 0 };
  }

  const textOf = async (place: Locator) => withoutSpaces((await place.textContent()) ?? '');

  for (const medicines of answersTo(MEDICINES)) {
    test(`with ${medicines === null ? 'no answer' : medicines.join(' and ') || 'none'} on medicines`, async ({
      page,
      request,
    }) => {
      test.slow();
      const { guideId } = await publishGuide(request, GUIDE);

      for (const goingHomeWith of answersTo(GOING_HOME_WITH)) {
        for (const [reader, title] of Object.entries(READERS)) {
          await page.goto(fitPath(guideId));
          await give(page, goingHomeWith, 'Nothing special');
          await give(page, medicines, 'None of these');
          await page.getByRole('radio', { name: reader }).check();
          await handOver(page);
          await page.goto((await patientLink(page).getAttribute('href'))!);

          await expect(page.getByRole('heading', { level: 1 })).toContainText(title);
          const texts: Record<string, string> = { paper: joined(await printedPages(page)) };
          for (const screen of ['#today', '#help', '#guide']) {
            texts[screen] = await textOf(page.locator(screen));
          }
          for (const { line, option, saysWhom, screens } of LINES) {
            const { times, timesWithCondition } = expected(option, goingHomeWith, medicines);
            for (const place of [...screens, '#guide', 'paper']) {
              const about = `${line.text} in ${place}, ${goingHomeWith}, ${medicines}`;
              expect(timesIn(texts[place], line.text), about).toBe(times);
              if (!option) continue;
              const withCondition = `${OPTIONS[option].condition} ${line.text}`;
              expect(timesIn(texts[place], withCondition), about).toBe(
                saysWhom ? 0 : timesWithCondition
              );
            }
          }
        }
      }
    });
  }
});

test.describe('Fit to the patient', () => {
  test('follows the approval', async ({ page, request }) => {
    const { guideId } = await publishGuide(request);
    await page.goto(`/guides/${guideId}/review`);
    await page.getByRole('link', { name: 'Fit to a patient' }).click();

    await expect(page.getByRole('heading', { name: 'Fit to the patient' })).toBeVisible();
    await expect(page.getByRole('main')).toContainText('Version 1, signed by Demo reviewer');
  });

  test('has nothing to type in', async ({ page, request }) => {
    await openFit(page, request);

    await expect(tap(page, 'Stitches to take out')).toBeVisible();
    const canBeTypedIn =
      'input:not([type=checkbox]):not([type=radio]), textarea, select, [contenteditable]';
    await expect(page.locator(canBeTypedIn)).toHaveCount(0);
  });

  test('shows the exact line that a choice adds', async ({ page, request }) => {
    await openFit(page, request);
    await tap(page, 'Stitches to take out').check();

    const added = change(page, /^Stitches to take out/);
    await expect(added).toContainText('Added');
    await expect(added.getByRole('listitem')).toHaveText(STITCHES_LINE);
  });

  test('shows what an answer leaves out', async ({ page, request }) => {
    await openFit(page, request);
    await tap(page, 'A blood thinner').check();

    const leftOut = change(page, /^You said these don’t apply/);
    await expect(leftOut.getByRole('listitem')).toHaveCount(1);
    await expect(leftOut).toContainText(ACETAMINOPHEN_LINE);
  });

  test('keeps the lines of a question that nobody answered', async ({ page, request }) => {
    await openFit(page, request);
    await tap(page, 'None of these').check();

    const kept = change(page, /^Nobody answered/);
    await expect(kept.getByRole('listitem')).toHaveText(`${IF_STITCHES} ${STITCHES_LINE}`);
  });

  test('takes “none” back when something applies', async ({ page, request }) => {
    await openFit(page, request);
    await tap(page, 'None of these').check();
    await tap(page, 'Acetaminophen').check();

    await expect(tap(page, 'None of these')).not.toBeChecked();
    await expect(change(page, /^Acetaminophen/)).toContainText(ACETAMINOPHEN_LINE);
  });

  test('never takes an empty question for “none”', async ({ page, request }) => {
    await openFit(page, request);
    await tap(page, 'Stitches to take out').check();
    await tap(page, 'Stitches to take out').uncheck();

    await expect(tap(page, 'Nothing special')).not.toBeChecked();
    await expect(question(page, 'Going home with')).toContainText('Not answered');
    await expect(changes(page)).toContainText('Nothing yet.');
  });

  test('says why a choice is off', async ({ page, request }) => {
    await openFit(page, request);

    for (const [label, reason] of [
      ['A drain', 'No approved line is only for patients with a drain.'],
      ['An opioid', 'No approved line is only for patients who take an opioid.'],
    ]) {
      const choice = page.getByRole('checkbox', { name: `${label} ${reason}` });
      await expect(choice).toBeDisabled();
    }
  });

  test('has nothing to choose for a guide with the same lines for everyone', async ({
    page,
    request,
  }) => {
    await openFit(page, request, guideWith({ topic: 'food', text: 'Eat small meals.' }));

    for (const name of ['Going home with', 'Medicines']) {
      await expect(question(page, name)).toContainText('There is nothing to choose');
      for (const choice of await question(page, name).getByRole('checkbox').all()) {
        await expect(choice).toBeDisabled();
      }
    }
  });

  test('changes only the title for someone who helps', async ({ page, request }) => {
    await openFit(page, request);
    await page.getByRole('radio', { name: 'Someone who helps them' }).check();
    await expect(change(page, 'New title')).toContainText(HELPER_TITLE);
    await handOver(page);
    await patientLink(page).click();

    await expect(page.getByRole('heading', { level: 1, name: HELPER_TITLE })).toBeVisible();
    await expect(page).toHaveTitle(HELPER_TITLE);
    await expect(group(page, 'Do')).toContainText(`${IF_STITCHES} ${STITCHES_LINE}`);
    expect(joined(await printedPages(page))).toContain(withoutSpaces(HELPER_TITLE));
  });

  test('takes the follow-up visit from the guide', async ({ page, request }) => {
    await openFit(page, request);

    await expect(group(page, 'Follow-up visit')).toContainText('See us 2 weeks after surgery.');
  });

  test('can be skipped, which changes nothing', async ({ page, request }) => {
    const { patientPath } = await openFit(page, request);
    await handOver(page);

    await expect(page.getByRole('region', { name: 'This copy' })).toContainText('isn’t fitted');
    await expect(patientLink(page)).toHaveAttribute('href', patientPath);
  });

  test('has the choices again after the Back button', async ({ page, request }) => {
    await handOverWithTwoChoices(page, request);
    await page.goBack();

    await expect(tap(page, 'Stitches to take out')).toBeChecked();
    await expect(tap(page, 'A blood thinner')).toBeChecked();
    await expect(tap(page, 'Acetaminophen')).not.toBeChecked();
  });

  test('takes no other choice while the copy opens', async ({ page, request }) => {
    let answer = () => {};
    const isAnswered = new Promise<void>((resolve) => (answer = resolve));
    await page.route('**/copy/code', async (route) => {
      await isAnswered;
      await route.continue();
    });
    await openFit(page, request);
    await tap(page, 'Stitches to take out').check();
    await page.getByRole('button', { name: 'Hand over this copy' }).click();

    const bloodThinner = page.getByLabel('A blood thinner');
    await bloodThinner.click({ force: true });
    await expect(bloodThinner).not.toBeChecked();
    answer();
    await expect(page.getByRole('heading', { name: 'Hand over', level: 1 })).toBeVisible();
  });

  test('hands nothing over if another version was approved', async ({ page, request }) => {
    const { guideId } = await openFit(page, request);
    await approveNextVersion(request, guideId);
    await tap(page, 'Stitches to take out').check();
    await page.getByRole('button', { name: 'Hand over this copy' }).click();

    await expect(page.getByRole('alert').filter({ hasText: 'guide has changed' })).toBeFocused();
    await page.getByRole('button', { name: 'Open the current version' }).click();
    await expect(page.getByText('Version 2, signed by')).toBeVisible();
    await expect(tap(page, 'Stitches to take out')).not.toBeChecked();
  });

  test('keeps the choices if the server fails', async ({ page, request }) => {
    await page.route('**/copy/code', (route) => route.fulfill({ status: 500 }), { times: 1 });
    await openFit(page, request);
    await tap(page, 'Stitches to take out').check();
    await page.getByRole('button', { name: 'Hand over this copy' }).click();

    await expect(page.getByRole('alert').filter({ hasText: 'can’t make this copy' })).toBeFocused();
    await expect(tap(page, 'Stitches to take out')).toBeChecked();
    await page.getByRole('button', { name: 'Try again' }).click();
    await expect(page.getByRole('heading', { name: 'Hand over', level: 1 })).toBeVisible();
  });
});

test.describe('Hand over', () => {
  for (const [device, viewport] of Object.entries(DEVICES)) {
    test(`has a QR code that opens the copy, on a ${device}`, async ({ page, request }) => {
      await page.setViewportSize(viewport);
      const { path } = await handOverWithTwoChoices(page, request);
      const address = await readQrCode(qrCode(page));

      expect(address).toBe(APP_URL + path);
      await page.goto(address!);
      await expectFittedPage(page);
    });
  }

  test.describe('On paper', () => {
    // The code is an inch wide. Drawn with 104 pixels, the test can't read one in a few hundred.
    test.use({ deviceScaleFactor: 2 });

    test('has the same QR code and lines', async ({ page, request }) => {
      const { path } = await handOverWithTwoChoices(page, request);
      await page.goto(path);

      const paper = joined(await printedPages(page));
      expect(timesIn(paper, STITCHES_LINE)).toBe(1);
      expect(timesIn(paper, IF_STITCHES)).toBe(0);
      expect(timesIn(paper, ACETAMINOPHEN_LINE)).toBe(0);
      expect(paper).toContain(withoutSpaces(path));
      await page.emulateMedia({ media: 'print' });
      expect(await readQrCode(page.getByAltText('QR code for this guide'))).toBe(APP_URL + path);
    });
  });

  test('prints the patient page of the copy', async ({ page, request }) => {
    const printed: string[] = [];
    await page.exposeFunction('notePrinted', (address: string) => printed.push(address));
    await page.addInitScript(() => {
      window.print = () => {
        (window as unknown as { notePrinted: (address: string) => void }).notePrinted(
          window.location.href
        );
        window.dispatchEvent(new Event('afterprint'));
      };
    });
    const { path } = await handOverWithTwoChoices(page, request);
    await page.getByRole('button', { name: 'Print' }).click();

    await expect.poll(() => printed).toEqual([APP_URL + path]);
    await expect(page.locator('iframe')).toHaveCount(0);
  });

  test('copies the link of the copy', async ({ page, context, request }) => {
    await context.grantPermissions(['clipboard-read', 'clipboard-write']);
    const { path } = await handOverWithTwoChoices(page, request);
    await page.getByRole('button', { name: 'Copy the link' }).click();

    await expect(page.getByText('Copied.')).toBeVisible();
    expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(APP_URL + path);
  });

  test('says nothing about the patient in any address', async ({ page, request }) => {
    const { path, patientPath } = await handOverWithTwoChoices(page, request);

    expect(path.replace(patientPath, '')).toMatch(/^\?c=[a-z2-7]{8}$/);
    expect(new URL(page.url()).search).toBe(path.replace(patientPath, ''));
  });

  test('opens what the guide says under each question', async ({ page, request }) => {
    await handOverWithTwoChoices(page, request);
    for (const [name, line] of [
      ['What would make you call us?', 'Call us for a fever over 101°F'],
      ['What would make you call 911?', 'Call 911 for chest pain or trouble breathing.'],
      ['What can’t you do this week?', 'Don’t lift more than 10 lb for 2 weeks.'],
    ]) {
      const asked = page.getByRole('listitem').filter({ hasText: name });
      await expect(asked.getByText(line)).toBeHidden();
      await asked.getByText('What this guide says').click();
      await expect(asked.getByText(line)).toBeVisible();
    }
  });

  test('says that it sends nothing to a patient', async ({ page, request }) => {
    const { guideId } = await publishGuide(request);
    await page.goto(handOverPath(guideId));

    await expect(page.getByText('The app never sends anything to a patient')).toBeVisible();
  });

  test('lists the choices, to change them or to start again', async ({ page, request }) => {
    await handOverWithTwoChoices(page, request);
    const thisCopy = page.getByRole('region', { name: 'This copy' });
    await expect(thisCopy).toContainText('Stitches to take out, A blood thinner');
    await thisCopy.getByRole('link', { name: 'Change the choices' }).click();
    await expect(tap(page, 'A blood thinner')).toBeChecked();

    await handOver(page);
    await page.getByRole('link', { name: 'Start again for another patient' }).click();
    await expect(tap(page, 'A blood thinner')).not.toBeChecked();
  });
});

test.describe('An address without a known code', () => {
  test('shows staff that the choices are gone', async ({ page, request }) => {
    const { guideId, patientPath } = await publishGuide(request);
    for (const path of [fitPath, handOverPath]) {
      await page.goto(path(guideId, 'oldcode2'));
      await expect(
        page.getByRole('alert').filter({ hasText: 'This address has no choices for version 1' })
      ).toBeVisible();
    }
    await expect(patientLink(page)).toHaveAttribute('href', patientPath);
  });

  test('shows patients every line', async ({ page, request }) => {
    const { path, patientPath } = await handOverWithTwoChoices(page, request);
    const other = await publishGuide(request);
    const code = path.split('?c=')[1];
    await page.goto(patientPath);
    const everyLine = await page.locator('#guide').innerText();
    const everyLineOnPaper = joined(await printedPages(page));
    expect(everyLine).toContain(ACETAMINOPHEN_LINE);

    for (const damaged of [
      `${patientPath}?c=`,
      `${patientPath}?c=${code.slice(1)}`,
      `${patientPath}?c=${code}.`,
      `${patientPath}?c=${code.toUpperCase()}`,
      `${patientPath}?c=${code}&c=${code}`,
      `${patientPath}?c=%F0%9F%98%80`,
    ]) {
      await page.goto(damaged);
      expect(await page.locator('#guide').innerText(), damaged).toBe(everyLine);
      expect(joined(await printedPages(page)), damaged).toBe(everyLineOnPaper);
    }
    await page.goto(`${other.patientPath}?c=${code}`);
    await expect(page.locator('#guide')).toContainText(ACETAMINOPHEN_LINE);
  });

  test('offers staff the review page if no version is approved', async ({ page }) => {
    for (const path of [fitPath, handOverPath]) {
      await page.goto(path('no-such-guide'));
      await expect(
        page.getByRole('heading', { name: 'There is no approved guide here' })
      ).toBeVisible();
    }
  });
});

test('no AI model is asked on either screen, and nothing leaves the app', async ({
  page,
  request,
}) => {
  const ownLine = `Rest on the couch ${randomUUID()}.`;
  const content = { ...gallbladderGuide };
  content.lines = [...content.lines, { topic: 'other', text: ownLine, source: 'sheet' }];
  const timesAsked = async () =>
    (
      await request.get(`${API_URL}/test/model-requests`, { params: { about: ownLine } })
    ).json() as Promise<number>;
  const hosts = new Set<string>();
  page.on('request', (sent) => {
    if (sent.url().startsWith('http')) hosts.add(new URL(sent.url()).host);
  });

  const { guideId } = await openFit(page, request, content);
  await tap(page, 'Stitches to take out').check();
  await tap(page, 'None of these').check();
  await page.getByRole('radio', { name: 'Someone who helps them' }).check();
  await handOver(page);
  for (const opener of await page.getByText('What this guide says').all()) await opener.click();
  await page.getByRole('button', { name: 'Print' }).click();
  await page.getByRole('button', { name: 'Copy the link' }).click();
  await patientLink(page).click();
  await expect(page.getByRole('heading', { level: 1, name: HELPER_TITLE })).toBeVisible();

  expect(await timesAsked()).toBe(0);
  expect([...hosts].sort()).toEqual(['127.0.0.1:8000', 'localhost:3000']);

  // The count works: the AI check of the same guide does ask.
  const guideUrl = `${API_URL}/api/guides/${guideId}`;
  const { revision } = await (await request.post(`${guideUrl}/draft`)).json();
  await request.post(`${guideUrl}/ai-check`, { headers: { 'If-Match': revision } });
  expect(await timesAsked()).toBeGreaterThan(0);
});

for (const [device, viewport] of Object.entries(DEVICES)) {
  test.describe(`On a ${device}`, () => {
    test.use({ viewport });

    test('both screens are accessible, with everything open', async ({ page, request }) => {
      await openFit(page, request);
      await expectGoodPage(page);
      await tap(page, 'Stitches to take out').check();
      await tap(page, 'Acetaminophen').check();
      await page.getByRole('radio', { name: 'Someone who helps them' }).check();
      await expectGoodPage(page);

      await handOver(page);
      for (const opener of await page.getByText('What this guide says').all()) {
        await opener.click();
      }
      await expectGoodPage(page);
    });

    test('a page without a known code or guide is accessible', async ({ page, request }) => {
      const { guideId } = await publishGuide(request);
      for (const path of [
        fitPath(guideId, 'old'),
        handOverPath(guideId, 'old'),
        handOverPath('no-such-guide'),
      ]) {
        await page.goto(path);
        await expectGoodPage(page);
      }
    });

    test('a copy can be made and handed over with the keyboard alone', async ({
      page,
      request,
    }) => {
      await openFit(page, request);
      await pressTabTo(page, tap(page, 'Stitches to take out'));
      await page.keyboard.press('Space');
      await pressTabTo(page, tap(page, 'None of these'));
      await page.keyboard.press('Space');
      await pressTabTo(page, page.getByRole('radio', { name: 'The patient' }));
      await page.keyboard.press('ArrowDown');
      await expect(page.getByRole('radio', { name: 'Someone who helps them' })).toBeChecked();
      await pressTabTo(page, page.getByRole('button', { name: 'Hand over this copy' }));
      await page.keyboard.press('Enter');
      await expect(page.getByRole('heading', { name: 'Hand over', level: 1 })).toBeVisible();

      await pressTabTo(page, page.getByRole('button', { name: 'Print' }));
      await page.keyboard.press('Enter');
      await expect(page.getByRole('button', { name: 'Print' })).toBeFocused();
      await pressTabTo(page, page.getByText('What this guide says about “What would make you call 911?”'));
      await page.keyboard.press('Enter');
      await expect(page.getByText('Call 911 for chest pain or trouble breathing.')).toBeVisible();
    });
  });
}
