import { ChildProcess, spawn } from 'node:child_process';
import { once } from 'node:events';
import { AddressInfo, createServer } from 'node:net';
import { networkInterfaces } from 'node:os';
import { devices, expect, Page, test } from '@playwright/test';
import { howToOpen } from '../src/lib/howToOpen';
import { group, pickSurgeryDate, publish, TODAY } from './patient';
import { joined, printedPages, withoutSpaces } from './printout';

const API_URL = 'http://127.0.0.1:8000';
const networkAddress = Object.values(networkInterfaces())
  .flat()
  .find((address) => address?.family === 'IPv4' && !address.internal)?.address;

const { viewport, userAgent, isMobile, hasTouch } = devices['Pixel 7'];
test.use({ viewport, userAgent, isMobile, hasTouch });

/** Picks a date, then opens Get help without a network. */
async function expectWorkingPage(page: Page, address: string) {
  await page.clock.setFixedTime(TODAY);
  await page.goto(address);
  // In development, the page can be there before its scripts are.
  await expect(async () => {
    await pickSurgeryDate(page, '2026-03-08');
    await expect(page.getByRole('heading', { name: '2 days after surgery' })).toBeVisible({
      timeout: 500,
    });
  }).toPass();
  await page.context().setOffline(true);
  await page.getByRole('link', { name: 'Get help' }).click();
  await expect(group(page, 'Call 911')).toBeVisible();
}

async function freePort() {
  const listener = createServer().listen(0);
  await once(listener, 'listening');
  const { port } = listener.address() as AddressInfo;
  listener.close();
  await once(listener, 'close');
  return port;
}

test.describe('Through the network address', () => {
  test.skip(!networkAddress, 'This computer is on no network');

  test('the patient page works', async ({ page, request }) => {
    await expectWorkingPage(page, `http://${networkAddress}:3000${await publish(request)}`);
  });

  test.describe('in development', () => {
    let server: ChildProcess;
    let port: number;

    test.beforeAll(async () => {
      port = await freePort();
      server = spawn('node_modules/.bin/next', ['dev', '--port', String(port)], {
        env: { ...process.env, NEXT_PUBLIC_API_URL: API_URL },
        detached: true, // so that afterAll can stop the processes it starts too
        stdio: 'ignore',
      });
      await expect(async () => {
        expect((await fetch(`http://localhost:${port}`)).ok).toBe(true);
      }).toPass();
    });

    test.afterAll(() => {
      if (server.pid) process.kill(-server.pid);
    });

    test('the patient page works', async ({ page, request }) => {
      await expectWorkingPage(page, `http://${networkAddress}:${port}${await publish(request)}`);
    });
  });
});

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
