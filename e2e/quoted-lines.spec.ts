import { expect, test } from '@playwright/test';
import { DEVICES, expectNoViolations } from './accessibility';
import { expectNoOverflow } from './clinic';
import {
  group,
  guideQuotingTheNhs,
  lineWith,
  NHS_PAGE,
  openGuide,
  publish,
  quoteOfTheNhs,
} from './patient';
import { joined, printedPages, withoutSpaces } from './printout';

const ADVICE = 'You should only do as much as you feel able to in the days after your operation.';
const WARNING = 'Contact your doctor if you have a high temperature.';
const NOTE = 'Information from the NHS website';
const HINT = '(a UK page)';
const FINGER = 40; // pixels

const quotingGuide = guideQuotingTheNhs(
  quoteOfTheNhs(ADVICE),
  quoteOfTheNhs(WARNING, { action_level: 'call_clinic' })
);

for (const [screen, quote] of [
  ['today', ADVICE],
  ['help', WARNING],
  ['guide', ADVICE],
]) {
  test(`#${screen} says below a quoted line whose words it is, with a link`, async ({
    page,
    request,
  }) => {
    await page.goto(`${await publish(request, quotingGuide)}#${screen}`);

    const note = lineWith(page, quote).locator('visible=true').getByRole('link', { name: NOTE });
    await expect(note).toHaveAttribute('href', NHS_PAGE);
  });
}

test('the note says beside its link that the page is from the UK', async ({ page, request }) => {
  await page.goto(`${await publish(request, quotingGuide)}#guide`);

  const line = lineWith(page, ADVICE).locator('visible=true');
  await expect(line).toContainText(`${NOTE} ${HINT}`);
  await expect(line.getByRole('link', { name: NOTE, exact: true })).toBeVisible();
});

test('a printed line says right below it whose words it is', async ({ page, request }) => {
  await page.goto(await publish(request, quotingGuide));

  expect(joined(await printedPages(page))).toContain(withoutSpaces(ADVICE + NOTE + HINT));
});

test('a reworded line does not name its source', async ({ page, request }) => {
  const reworded = quoteOfTheNhs(ADVICE, { text: 'Do only what you feel able to.' });
  await page.goto(await publish(request, guideQuotingTheNhs(reworded)));

  await expect(group(page, 'Do')).toContainText('Do only what you feel able to.');
  await expect(page.getByText(NOTE)).toHaveCount(0);
});

test('the link below a warning is a finger away from the phone buttons', async ({
  page,
  request,
}) => {
  await page.setViewportSize(DEVICES.phone);
  await page.goto(`${await publish(request, quotingGuide)}#help`);

  const callUs = group(page, 'Call us today');
  const note = (await callUs.getByRole('link', { name: NOTE }).boundingBox())!;
  const button = (await callUs.getByRole('button', { name: 'Daytime' }).boundingBox())!;
  expect(button.y - (note.y + note.height)).toBeGreaterThanOrEqual(FINGER);
});

test('Get help with a quoted warning meets WCAG 2.1 AA', async ({ page, request }) => {
  await page.goto(`${await publish(request, quotingGuide)}#help`);

  await expect(page.locator('#help').getByRole('link', { name: NOTE })).toBeVisible();
  await expectNoViolations(page);
});

test('each address in the credits of the full guide is a link', async ({ page, request }) => {
  const path = await publish(request);
  await page.goto(`${path}#guide`);

  const { credits } = await openGuide(request, path);
  const addresses = credits.flatMap((credit) => credit.match(/https:[^\s)]+/g) ?? []);
  expect(addresses.length).toBeGreaterThan(1);
  const links = group(page, 'Who made this').getByRole('link');
  await expect(links).toHaveText(addresses);
  for (const [index, address] of addresses.entries()) {
    await expect(links.nth(index)).toHaveAttribute('href', address);
  }
});

test.describe('A line from an article', () => {
  const ADDRESS_WITH_BRACKETS = 'https://doi.org/10.1000/knee(2020)';

  function guideQuotingAnArticle() {
    const { sources, ...guide } = guideQuotingTheNhs(quoteOfTheNhs(ADVICE));
    const article = {
      ...sources.nhs,
      publisher: 'Knee Journal',
      title: 'Recovery'.repeat(20),
      url: ADDRESS_WITH_BRACKETS,
      licence: 'CC BY 4.0',
    };
    return { ...guide, sources: { nhs: article } };
  }

  test('stays on a phone’s screen with a long title without spaces', async ({ page, request }) => {
    await page.setViewportSize(DEVICES.phone);
    await page.goto(`${await publish(request, guideQuotingAnArticle())}#guide`);

    await expect(page.getByRole('link', { name: /^From Knee Journal/ })).toBeVisible();
    await expectNoOverflow(page);
  });

  test('has the bracket at the end of its address in the credit', async ({ page, request }) => {
    await page.goto(`${await publish(request, guideQuotingAnArticle())}#guide`);

    const link = group(page, 'Who made this').getByRole('link', { name: 'https://doi.org/' });
    await expect(link).toHaveAttribute('href', ADDRESS_WITH_BRACKETS);
  });
});
