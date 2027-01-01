import { APIRequestContext, expect, Page, Route } from '@playwright/test';
import { expectNoViolations } from './accessibility';

export const GUIDES_API = '**/api/guides';
export const REVIEW_PAGE = /\/guides\/\w{12}\/review$/;
export const SHORT_SHEET = 'Do not:\n• lift more than 10 lb\n• drive for 2 weeks';
export const LINE_TEXT = 'What patients will read';
const OPTIONS_API = '**/api/guides/options';
const BANNER = 'Demo clinic. Not for real patients.';

interface Sheet {
  /** Its id on the list. */
  surgery?: string;
  text?: string;
}

/** Opens the source page for a surgery and fills in the clinic's own sheet. */
export async function fillIn(
  page: Page,
  { surgery = 'knee-replacement', text = SHORT_SHEET }: Sheet = {}
) {
  await page.goto(`/guides/new?surgery=${surgery}`);
  await sheetField(page).fill(text);
}

/** Keeps every open problem of a draft as it is, so that it can be approved. */
export async function keepEveryProblem(request: APIRequestContext, guideUrl: string) {
  let review = await (await request.get(`${guideUrl}/review`)).json();
  while (review.problems.length > 0) {
    const kept = await request.post(`${guideUrl}/problems/keep`, {
      headers: { 'If-Match': review.revision },
      data: { key: review.problems[0].key },
    });
    expect(kept.ok(), await kept.text()).toBe(true);
    review = await kept.json();
  }
  return review;
}

/** Types a name on the start page, or in the same box on the source page. */
export async function search(page: Page, name: string) {
  await searchBox(page).fill(name);
  await expect(answer(page)).toBeVisible();
}

export function searchBox(page: Page) {
  return page.getByRole('searchbox', { name: 'What surgery did the patient have?' });
}

export function answer(page: Page) {
  return page.getByRole('region', { name: 'Answer' });
}

export async function check(page: Page) {
  await page.getByRole('button', { name: 'Check this sheet' }).click();
}

/** The test then lets the request go on, or fail. */
export function holdRequest(page: Page, api: string) {
  return new Promise<Route>((resolve) => page.route(api, resolve, { times: 1 }));
}

export async function openSample(page: Page) {
  await page.goto('/');
  await page.getByRole('button', { name: 'Try the sample sheet' }).click();
  await expect(page).toHaveURL(REVIEW_PAGE);
}

/** As if the app had no OpenAI key. */
export async function turnModelOff(page: Page) {
  await page.route(OPTIONS_API, (route) =>
    route.fulfill({ json: { canAskModel: false, maxSheetLength: 12_000 } })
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

export async function editLine(page: Page, number: number, text: string) {
  await page.getByRole('button', { name: `Edit line ${number}` }).click();
  await page.getByRole('form', { name: `Edit line ${number}` }).getByLabel(LINE_TEXT).fill(text);
}

export async function writeLine(page: Page, text: string) {
  await page.getByRole('button', { name: 'Add a line' }).click();
  await page.getByRole('form', { name: 'Add a line' }).getByLabel(LINE_TEXT).fill(text);
}

/** Opens the same page again, and closes it once `act` is done. */
export async function inAnotherTab(page: Page, act: (otherTab: Page) => Promise<void>) {
  const otherTab = await page.context().newPage();
  await otherTab.goto(page.url());
  await act(otherTab);
  // A line's form holds the new words, too, so the line seems to have them before they are saved.
  await expect(otherTab.getByRole('button', { name: 'Save', exact: true })).toHaveCount(0);
  await otherTab.close();
}

/** What takes the place of a form once its line says something else. */
export function choiceAbout(page: Page, number: number) {
  return page.getByRole('region', { name: `Line ${number} isn’t what it was when you started` });
}

export async function expectGoodPage(page: Page) {
  await expect(page.getByText(BANNER)).toBeVisible();
  await expectNoOverflow(page);
  await expectNoViolations(page);
}

/** Nothing runs over the side of the screen. */
export async function expectNoOverflow(page: Page) {
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth
  );
  expect(overflow).toBe(0);
}
