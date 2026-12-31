/**
 * Whether the browser prints a table's header again on every page. Safari doesn't
 * (https://bugs.webkit.org/show_bug.cgi?id=17205), so only browsers that were checked count. All
 * browsers built on Chromium name it in their "Sec-CH-UA" header, over https and on localhost.
 * Chrome on an iPhone is built on Safari's engine and sends none.
 */
export function repeatsPrintedHeadings(browserBrands: string | null): boolean {
  return browserBrands !== null && browserBrands.includes('"Chromium"');
}
