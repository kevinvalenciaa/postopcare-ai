import { defineConfig } from '@playwright/test';

// The API accepts browser calls from port 3000 only.
const APP_URL = 'http://localhost:3000';
const API_URL = 'http://127.0.0.1:8000';

export default defineConfig({
  testDir: 'e2e',
  outputDir: 'e2e/results',
  use: { baseURL: APP_URL, trace: 'retain-on-failure' },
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
    {
      command: 'npm run dev -- --port 3100',
      env: { NEXT_PUBLIC_API_URL: API_URL },
      url: 'http://localhost:3100',
    },
  ],
});
