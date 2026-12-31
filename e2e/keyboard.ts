import { Locator, Page } from '@playwright/test';

/** More than any screen that a test goes through has places to stop at. */
const MOST_TABS = 120;

export async function pressTabTo(page: Page, target: Locator) {
  const isFocused = () => target.evaluate((element) => element === document.activeElement);
  for (let presses = 0; presses < MOST_TABS; presses++) {
    await page.keyboard.press('Tab');
    if (await isFocused()) return;
  }
  throw new Error(`${MOST_TABS} presses of Tab don’t reach ${target}`);
}
