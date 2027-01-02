import AxeBuilder from '@axe-core/playwright';
import { expect, Page } from '@playwright/test';

export const DEVICES = {
  phone: { width: 390, height: 844 },
  desktop: { width: 1280, height: 900 },
};

const SECONDS_TO_SETTLE = 10;

/**
 * The automated part of WCAG 2.1 AA. A page that loads its data again has no <title> for a moment,
 * so it gets some seconds to settle. A real problem is still there after that.
 */
export async function expectNoViolations(page: Page) {
  await expect.poll(() => violationsOf(page), { timeout: SECONDS_TO_SETTLE * 1_000 }).toEqual([]);
}

async function violationsOf(page: Page) {
  await finishTransitions(page);
  const { violations } = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
    .analyze();
  return violations;
}

/** The colour of a button that is still fading in would count as too pale. */
async function finishTransitions(page: Page) {
  await page.evaluate(() => {
    const transitions = document.getAnimations().filter((each) => each instanceof CSSTransition);
    return Promise.allSettled(transitions.map((transition) => transition.finished)).then(() => {});
  });
}
