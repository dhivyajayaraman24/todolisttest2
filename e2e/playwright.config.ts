import { defineConfig, devices } from '@playwright/test';
import path from 'node:path';

const frontendUrl = 'http://127.0.0.1:5173';
const backendUrl = 'http://127.0.0.1:8000';
const providerUrl = 'http://127.0.0.1:8010';
const sqlitePath = path.resolve(__dirname, '.tmp', 'playwright.sqlite3');

export default defineConfig({
  testDir: './tests',
  workers: 1,
  fullyParallel: false,
  retries: 0,
  globalSetup: './support/global-setup.ts',
  use: {
    baseURL: frontendUrl,
    headless: true,
    trace: 'on',
    screenshot: 'on',
    video: 'on',
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],
  webServer: [
    {
      command: 'node support/mock-identity-provider.mjs',
      cwd: '.',
      url: `${providerUrl}/health`,
      reuseExistingServer: false,
      timeout: 180000,
    },
    {
      command:
        'python -c "import fastapi, uvicorn, pydantic_settings, httpx" || python -m pip install -r backend/requirements.txt; python -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8000',
      cwd: '..',
      url: `${backendUrl}/api/health`,
      reuseExistingServer: false,
      timeout: 180000,
      env: {
        ...process.env,
        APP_BASE_URL: frontendUrl,
        CALLBACK_URL: `${backendUrl}/api/auth/callback`,
        COOKIE_SECURE: 'false',
        DATABASE_URL: '',
        IDENTITY_PROVIDER_API_KEY: 'playwright-provider-key',
        IDENTITY_PROVIDER_URL: providerUrl,
        LOCAL_PREVIEW: 'true',
        PREVIEW_SQLITE_PATH: sqlitePath,
        SHOW_LOGIN_CREDENTIALS: 'true',
      },
    },
    {
      command: 'test -d node_modules || npm install; npm run dev -- --host 127.0.0.1 --port 5173',
      cwd: '../frontend',
      url: frontendUrl,
      reuseExistingServer: false,
      timeout: 180000,
    },
  ],
});
