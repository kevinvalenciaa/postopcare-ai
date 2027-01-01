import { defineConfig } from '@playwright/test';
import { MAY_FREEZE } from './e2e/tags';

// The API accepts browser calls from port 3000 only.
const APP_URL = 'http://localhost:3000';
const API_URL = 'http://127.0.0.1:8000';

const mayFreeze = new RegExp(MAY_FREEZE.tag);

export default defineConfig({
  testDir: 'e2e',
  outputDir: 'e2e/results',
  use: { baseURL: APP_URL, trace: 'retain-on-failure' },
  projects: [
    { name: 'chromium', grepInvert: mayFreeze },
    {
      // Right after the click on “Open the patient page”, Chromium itself sometimes hangs for good.
      // Neither a plain link nor turning off the trace prevents it. So these tests get one more try
      // in CI. The others don't: a second try would hide real faults.
      name: 'may freeze',
      grep: mayFreeze,
      retries: process.env.CI ? 1 : 0,
    },
  ],
  webServer: [
    {
      command: 'python -m tests.offline_app',
      cwd: 'src/backend',
      url: `${API_URL}/api/health`,
    },
    {
      command: 'npm run build && npm run start',
      env: { NEXT_PUBLIC_API_URL: API_URL },
      url: APP_URL,
      timeout: 180_000,
    },
  ],
});
