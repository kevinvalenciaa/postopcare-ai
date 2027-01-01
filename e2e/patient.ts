import { APIRequestContext, expect, Page } from '@playwright/test';
import gallbladderSheet from '../src/backend/tests/fixtures/gallbladder_sheet.json';
import type { OpenGuide } from '../src/types/patientGuide';

// Added by src/backend/tests/offline_app.py.
const PUBLISH_URL = 'http://127.0.0.1:8000/test/patient-links';
const API_URL = 'http://127.0.0.1:8000/api/patient-guides';

/** The clinic's lines, then every line its source packet suggests. */
export const gallbladderGuide = { ...gallbladderSheet, packet: 'keyhole_gallbladder_removal' };

export const TODAY = new Date('2026-03-10T09:00:00');

export interface Line {
  topic: string;
  text: string;
  [field: string]: unknown;
}

type State = { approved?: boolean; withdrawn?: boolean };

/** Publishes a guide and returns the path of its patient page. */
export async function publish(
  request: APIRequestContext,
  content?: object,
  state?: State
): Promise<string> {
  return (await publishGuide(request, content, state)).patientPath;
}

/** Publishes a guide and returns the id that staff open it with, too. */
export async function publishGuide(
  request: APIRequestContext,
  content: object = gallbladderGuide,
  state: State = {}
) {
  const response = await request.post(PUBLISH_URL, { data: content, params: { ...state } });
  expect(response.ok()).toBe(true);
  return (await response.json()) as { guideId: string; patientPath: string };
}

/** What the API says a published page has to show. */
export async function openGuide(request: APIRequestContext, path: string) {
  const response = await request.get(path.replace('/h', API_URL));
  expect(response.ok()).toBe(true);
  return (await response.json()) as OpenGuide;
}

export const NHS_PAGE = 'https://www.nhs.uk/tests-and-treatments/having-surgery/recovery/';

/** A line in the words of the NHS, unless it gets a text of its own. */
export function quoteOfTheNhs(quote: string, fields: Partial<Line> = {}): Line {
  return { topic: 'activity', text: quote, quote, origin: 'source', source: 'nhs', ...fields };
}

export function guideQuotingTheNhs(...lines: Line[]) {
  const nhs = {
    publisher: 'NHS website',
    title: 'Recovery',
    url: NHS_PAGE,
    licence: 'Open Government Licence v3.0, NHS website terms',
    credit: 'Stored credit',
    text: lines.map(({ quote }) => quote).join('\n'),
  };
  return { ...gallbladderSheet, sources: { nhs }, lines };
}

export function guideWith(...lines: Line[]) {
  return { ...gallbladderSheet, lines };
}

export function group(page: Page, title: string) {
  return page.getByRole('heading', { name: title, exact: true }).locator('..');
}

export function lineWith(page: Page, text: string | RegExp) {
  return page.getByRole('listitem').filter({ hasText: text });
}

export async function pickSurgeryDate(page: Page, date: string) {
  await page.getByLabel('When was the surgery?').fill(date);
}
