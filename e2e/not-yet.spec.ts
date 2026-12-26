import { expect, Page, test } from '@playwright/test';
import type { GuideLine } from '../src/types/patientGuide';
import {
  gallbladderGuide,
  group,
  guideWith,
  lineWith,
  openGuide,
  pickSurgeryDate,
  publish,
  TODAY,
} from './patient';

const LAST_DAY_CHECKED = 30;
const SHOWERING = { topic: 'showering', text: 'You may shower after 24 hours.', first_day: 2 };
const KEEP_DRY = {
  topic: 'wound_care',
  text: 'Keep the cuts dry for 24 hours.',
  first_day: 0,
  last_day: 1,
};
const BLOOD_THINNER = {
  topic: 'medicines',
  text: 'You may restart your blood thinner after 5 days.',
  first_day: 5,
};
const BANDAGE = {
  topic: 'wound_care',
  text: 'Change the bandage every day in the second week.',
  first_day: 7,
  last_day: 13,
};
const ITCHING = {
  topic: 'wound_care',
  text: 'Itching is normal after 1 week.',
  first_day: 7,
  action_level: 'normal',
};
const LATER_LINES = guideWith(KEEP_DRY, SHOWERING, BLOOD_THINNER, BANDAGE, ITCHING);

/** The surgery date that makes today a certain day after surgery. */
function surgeryDate(daysAgo: number) {
  const date = new Date(TODAY);
  date.setDate(date.getDate() - daysAgo);
  return date.toLocaleDateString('en-CA');
}

const openOnDay = async (page: Page, path: string, day: number) => {
  await page.goto(path);
  await pickSurgeryDate(page, surgeryDate(day));
};

const lineTexts = (page: Page, screen: string) => page.locator(`${screen} li`).allTextContents();

test.beforeEach(({ page }) => page.clock.setFixedTime(TODAY));

test('says from what date a line applies', async ({ page, request }) => {
  await openOnDay(page, await publish(request, LATER_LINES), 1);

  await expect(group(page, 'Not yet').getByRole('listitem')).toHaveText([
    SHOWERING.text,
    `${BLOOD_THINNER.text} From March 14`,
    `${BANDAGE.text} March 16 to March 22`,
  ]);
});

test('says from what day a line applies until a date is picked', async ({ page, request }) => {
  await page.goto(await publish(request, LATER_LINES));

  await expect(group(page, 'Not yet').getByRole('listitem')).toHaveText([
    SHOWERING.text,
    `${BLOOD_THINNER.text} From 5 days after surgery`,
    `${BANDAGE.text} 7 to 13 days after surgery`,
  ]);
});

test('moves a line to its own group on its first day', async ({ page, request }) => {
  const path = await publish(request, LATER_LINES);

  await openOnDay(page, path, 4);
  await expect(group(page, 'Not yet')).toContainText(BLOOD_THINNER.text);
  await expect(group(page, 'Medicines')).toBeHidden();

  await openOnDay(page, path, 5);
  await expect(group(page, 'Not yet')).not.toContainText(BLOOD_THINNER.text);
  await expect(group(page, 'Medicines').getByRole('listitem')).toHaveText([BLOOD_THINNER.text]);
});

test('says on day 1 to keep the cuts dry, and that showering has to wait', async ({
  page,
  request,
}) => {
  await openOnDay(page, await publish(request, LATER_LINES), 1);

  await expect(group(page, 'Do').getByRole('listitem')).toHaveText([KEEP_DRY.text]);
  await expect(group(page, 'Not yet')).toContainText(SHOWERING.text);
});

test('never has a line about what is usually normal', async ({ page, request }) => {
  await openOnDay(page, await publish(request, LATER_LINES), 1);

  await expect(lineWith(page, ITCHING.text)).toHaveCount(0);
  await page.getByRole('link', { name: 'Get help' }).click();
  await expect(group(page, 'Usually normal')).toContainText(ITCHING.text);
});

test('is gone once nothing has to wait', async ({ page, request }) => {
  await openOnDay(page, await publish(request, LATER_LINES), 7);

  await expect(group(page, 'Do')).toBeVisible();
  await expect(group(page, 'Not yet')).toBeHidden();
});

for (const [name, content] of [
  ['the gallbladder guide', gallbladderGuide],
  ['a guide with many later lines', LATER_LINES],
] as const) {
  test(`no line of ${name} is missing on any day without a reason`, async ({ page, request }) => {
    const path = await publish(request, content);
    const { lines } = await openGuide(request, path);
    await page.goto(path);
    const onGetHelp = await lineTexts(page, '#help');

    for (let day = 0; day <= LAST_DAY_CHECKED; day++) {
      await pickSurgeryDate(page, surgeryDate(day));
      const shown = [...onGetHelp, ...(await lineTexts(page, '#today'))];
      const hasEnded = ({ lastDay }: GuideLine) => lastDay !== null && lastDay < day;
      const missing = lines.filter(
        (line) => !hasEnded(line) && !shown.some((text) => text.includes(line.text))
      );
      expect(missing, `day ${day}`).toEqual([]);
    }
  });
}
