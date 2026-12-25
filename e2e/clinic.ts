import { expect, Page } from '@playwright/test';
import { expectNoViolations } from './accessibility';

export const GUIDES_API = '**/api/guides';
export const REVIEW_PAGE = /\/guides\/\w{12}\/review$/;
export const SHORT_SHEET = 'Do not:\n• lift more than 10 lb\n• drive for 2 weeks';
const OPTIONS_API = '**/api/guides/options';
const BANNER = 'Demo clinic. Not for real patients.';

interface Sheet {
  surgery?: string;
  otherSurgery?: string;
  text?: string;
}

export async function fillIn(
  page: Page,
  { surgery, otherSurgery, text = SHORT_SHEET }: Sheet = {}
) {
  await page.goto('/');
  if (otherSurgery) {
    await page.getByRole('radio', { name: 'Another surgery' }).check();
    await page.getByLabel('Name of the surgery').fill(otherSurgery);
  } else {
    await page.getByRole('radio', { name: surgery ?? 'Knee replacement' }).check();
  }
  await sheetField(page).fill(text);
}

export async function check(page: Page) {
  await page.getByRole('button', { name: 'Check this sheet' }).click();
}

export async function openSample(page: Page) {
  await page.goto('/');
  await page.getByRole('button', { name: 'Try the sample sheet' }).click();
  await expect(page).toHaveURL(REVIEW_PAGE);
}

/** As if the app had no OpenAI key. */
export async function turnPastingOff(page: Page) {
  await page.route(OPTIONS_API, (route) =>
    route.fulfill({ json: { canPaste: false, surgeries: [], maxSheetLength: 12_000 } })
  );
}

export function sheetField(page: Page) {
  return page.getByLabel('Recovery sheet');
}

export function alert(page: Page, title: string) {
  return page.getByRole('alert').filter({ hasText: title });
}

export function sheetLines(page: Page) {
  return page.getByRole('region', { name: 'Your sheet, line by line' }).getByRole('listitem');
}

export async function expectGoodPage(page: Page) {
  await expect(page.getByText(BANNER)).toBeVisible();
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth
  );
  expect(overflow).toBe(0);
  await expectNoViolations(page);
}
