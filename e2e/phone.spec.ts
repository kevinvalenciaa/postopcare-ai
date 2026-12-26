import { networkInterfaces } from 'node:os';
import { devices, expect, test } from '@playwright/test';
import { howToOpen } from '../src/lib/howToOpen';
import { group, pickSurgeryDate, publish, TODAY } from './patient';
import { joined, printedPages, withoutSpaces } from './printout';

// Both are started by playwright.config.ts.
const PORTS = { production: 3000, development: 3100 };
const networkAddress = Object.values(networkInterfaces())
  .flat()
  .find((address) => address?.family === 'IPv4' && !address.internal)?.address;

const { viewport, userAgent, isMobile, hasTouch } = devices['Pixel 7'];
test.use({ viewport, userAgent, isMobile, hasTouch });

for (const [mode, port] of Object.entries(PORTS)) {
  test(`the patient page works through the network address in ${mode} mode`, async ({
    page,
    context,
    request,
  }) => {
    test.skip(!networkAddress, 'This computer is on no network');
    await page.clock.setFixedTime(TODAY);
    await page.goto(`http://${networkAddress}:${port}${await publish(request)}`);

    // In development mode the page can be there before its scripts are.
    await expect(async () => {
      await pickSurgeryDate(page, '2026-03-08');
      await expect(page.getByRole('heading', { name: '2 days after surgery' })).toBeVisible({
        timeout: 500,
      });
    }).toPass();
    await context.setOffline(true);
    await page.getByRole('link', { name: 'Get help' }).click();
    await expect(group(page, 'Call 911')).toBeVisible();
  });
}

test('the printout says that a code with a localhost address won’t open on a phone', async ({
  page,
  request,
}) => {
  await page.goto(await publish(request));

  expect(joined(await printedPages(page))).toContain(
    withoutSpaces('This code only works once phones can reach this app.')
  );
});

for (const [address, isForPhones] of [
  ['http://localhost:3000/h/abc', false],
  ['http://127.0.0.1:3000/h/abc', false],
  ['http://192.168.1.20:3000/h/abc', true],
  ['https://localhost.example.com/h/abc', true],
] as const) {
  test(`${isForPhones ? 'invites' : 'does not invite'} to scan ${address}`, () => {
    expect(howToOpen(address).startsWith('Scan the code')).toBe(isForPhones);
    expect(howToOpen(address)).toContain(address);
  });
}
