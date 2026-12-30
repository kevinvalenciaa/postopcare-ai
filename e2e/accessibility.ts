import AxeBuilder from '@axe-core/playwright';
import { expect, Page } from '@playwright/test';

export const DEVICES = {
  phone: { width: 390, height: 844 },
  desktop: { width: 1280, height: 900 },
};

/** The automated part of WCAG 2.1 AA. */
export async function expectNoViolations(page: Page) {
  await finishTransitions(page);
  const { violations } = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
    .analyze();
  expect(violations).toEqual([]);
}

/** The colour of a button that is still fading in would count as too pale. */
async function finishTransitions(page: Page) {
  await page.evaluate(() => {
    const transitions = document.getAnimations().filter((each) => each instanceof CSSTransition);
    return Promise.allSettled(transitions.map((transition) => transition.finished)).then(() => {});
  });
}
