import { Page } from '@playwright/test';
import { extractText, getDocumentProxy } from 'unpdf';

export const DEMO_BANNER = 'Demo. Not reviewed by a clinician. Not medical advice.';

/** The text of each printed page, without spaces, so line breaks on paper don't matter. */
export async function printedPages(page: Page) {
  const pdf = await getDocumentProxy(new Uint8Array(await page.pdf()));
  const { text } = await extractText(pdf);
  // Inter draws both apostrophes with one glyph, so the PDF returns the other character.
  return text.map((pageText) => withoutSpaces(pageText.replaceAll('ʼ', '’')));
}

export function withoutSpaces(text: string) {
  return text.replace(/\s/g, '');
}

/** The printout as one text, since a guide can continue on the next page. */
export function joined(pages: string[]) {
  const banner = withoutSpaces(DEMO_BANNER);
  return pages.map((text) => text.replace(banner, '').replace(/Page\d+of\d+/, '')).join('');
}

export function timesIn(printout: string, text: string) {
  return printout.split(withoutSpaces(text)).length - 1;
}
