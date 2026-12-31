import { Page } from '@playwright/test';
import { extractText, getDocumentProxy } from 'unpdf';

export const DEMO_BANNER = 'Demo. Not reviewed by a clinician. Not medical advice.';

const PAGE_NUMBER = /^Page\d+of\d+$/;

export type PaperSize = 'Letter' | 'A4';

export interface PrintedRow {
  text: string;
  /** How far it is above the bottom edge of the paper, in points. */
  height: number;
}

/** The rows of each printed page from top to bottom, without spaces and page numbers. */
export async function printedRows(page: Page, format: PaperSize): Promise<PrintedRow[][]> {
  const pdf = await getDocumentProxy(new Uint8Array(await page.pdf({ format })));
  const pageNumbers = Array.from({ length: pdf.numPages }, (_, index) => index + 1);
  return Promise.all(
    pageNumbers.map(async (pageNumber) => {
      const { items } = await (await pdf.getPage(pageNumber)).getTextContent();
      const rows = new Map<number, string>();
      for (const item of items) {
        if (!('str' in item)) continue;
        const height = item.transform[5];
        rows.set(height, (rows.get(height) ?? '') + printedText(item.str));
      }
      return [...rows]
        .map(([height, text]) => ({ height, text }))
        .filter(({ text }) => text !== '' && !PAGE_NUMBER.test(text))
        .sort((above, below) => below.height - above.height);
    })
  );
}

/** The text of each printed page, without spaces, so line breaks on paper don't matter. */
export async function printedPages(page: Page) {
  const pdf = await getDocumentProxy(new Uint8Array(await page.pdf()));
  const { text } = await extractText(pdf);
  return text.map(printedText);
}

/** Inter draws both apostrophes with one glyph, so the PDF returns the other character. */
function printedText(text: string) {
  return withoutSpaces(text.replaceAll('ʼ', '’'));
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
