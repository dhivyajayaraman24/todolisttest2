import { expect, test } from '@playwright/test';

import {
  account,
  addTask,
  expectTaskInSection,
  resetSeedDatabase,
  scenario,
  signInWithPreviewRequest,
} from '../../support/helpers';

test('Recoverable service problems show retry and avoid false success', { tag: ['@FEAT-001', '@FAC-006'] }, async ({ page }) => {
  const data = scenario('FAC-006');
  const teamMember = account(data.accounts[0]);
  let failList = false;
  let failCreate = false;

  await page.route('**/api/tasks', async (route) => {
    const request = route.request();
    if (request.method() === 'GET' && failList) {
      await route.fulfill({
        status: 503,
        contentType: 'application/json',
        body: JSON.stringify({ detail: 'Task store is temporarily unavailable.' }),
      });
      return;
    }
    if (request.method() === 'POST' && failCreate) {
      await route.fulfill({
        status: 503,
        contentType: 'application/json',
        body: JSON.stringify({ detail: 'Task store is temporarily unavailable.' }),
      });
      return;
    }
    await route.fallback();
  });

  await test.step('Given an invited team member is signed in', async () => {
    resetSeedDatabase();
    await signInWithPreviewRequest(page, teamMember.email);
  });

  await test.step('And the task list service is temporarily unavailable', async () => {
    failList = true;
  });

  await test.step('When My to-do list tries to load', async () => {
    await page.goto('/');
  });

  await test.step('Then an error appears with a retry option', async () => {
    await expect(page.getByRole('alert')).toHaveText('The service is temporarily unavailable. Try again in a moment.');
    await expect(page.getByRole('button', { name: 'Retry' })).toBeVisible();
  });

  await test.step('And the empty-list guidance is not shown as the result', async () => {
    await expect(page.getByText('No open tasks yet.')).toBeHidden();
    await expect(page.getByText('Completed tasks will appear here.')).toBeHidden();
  });

  await test.step('When the service recovers', async () => {
    failList = false;
  });

  await test.step('And the team member retries loading the list', async () => {
    await page.getByRole('button', { name: 'Retry' }).click();
  });

  await test.step("Then My to-do list opens with the team member's saved tasks", async () => {
    await expect(page.getByRole('heading', { name: 'My to-do list' })).toBeVisible();
    await expectTaskInSection(page, 'Open tasks', 'Review partner briefing', 'Open');
    await expectTaskInSection(page, 'Completed tasks', 'Archive launch handoff', 'Completed');
  });

  await test.step('When the team member adds "Call venue about access badges"', async () => {
    failCreate = true;
    await addTask(page, 'Call venue about access badges');
  });

  await test.step('But the save is not confirmed by the service', async () => {
    await expect(page.getByRole('alert')).toHaveText('The service is temporarily unavailable. Try again in a moment.');
  });

  await test.step('Then the page does not claim the task was added', async () => {
    await expect(page.getByText('Added "Call venue about access badges".')).toHaveCount(0);
    await expect(page.getByText('Call venue about access badges')).toHaveCount(0);
  });

  await test.step('And the team member can refresh the list to reconcile the saved work', async () => {
    failCreate = false;
    await page.getByRole('button', { name: 'Refresh' }).click();
    await expectTaskInSection(page, 'Open tasks', 'Review partner briefing', 'Open');
    await expectTaskInSection(page, 'Completed tasks', 'Archive launch handoff', 'Completed');
    await expect(page.getByText('Call venue about access badges')).toHaveCount(0);
  });
});
