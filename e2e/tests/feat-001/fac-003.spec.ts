import { expect, test } from '@playwright/test';

import {
  account,
  addTask,
  expectTaskInSection,
  resetSeedDatabase,
  scenario,
  signInWithPreview,
  taskSection,
  viewportSize,
} from '../../support/helpers';

for (const viewport of scenario('FAC-003').viewports as Array<'desktop' | 'mobile'>) {
  test.describe(viewport, () => {
    test('Invited user adds an open task and sees useful group counts on each viewport', { tag: ['@FEAT-001', '@FAC-003'] }, async ({ page }) => {
      const data = scenario('FAC-003');
      const coordinator = account(data.accounts[0]);

    await test.step(`Given an invited operations coordinator is signed in on a ${viewport} viewport`, async () => {
      resetSeedDatabase();
      await page.setViewportSize(viewportSize(viewport));
      await signInWithPreview(page, coordinator.email);
    });

    await test.step('And the coordinator has no saved tasks', async () => {
      await expect(page.getByRole('heading', { name: 'Open tasks (0)' })).toBeVisible();
      await expect(page.getByRole('heading', { name: 'Completed tasks (0)' })).toBeVisible();
    });

    await test.step('When My to-do list opens', async () => {
      await expect(page.getByRole('heading', { name: 'My to-do list' })).toBeVisible();
    });

    await test.step('Then Open tasks shows useful guidance instead of a blank space', async () => {
      await expect(taskSection(page, 'Open tasks').getByText('No open tasks yet.')).toBeVisible();
    });

    await test.step('And Completed tasks shows useful guidance instead of a blank space', async () => {
      await expect(taskSection(page, 'Completed tasks').getByText('Completed tasks will appear here.')).toBeVisible();
    });

    await test.step('When the coordinator adds "Confirm caterer arrival window"', async () => {
      await addTask(page, 'Confirm caterer arrival window');
    });

    await test.step('Then Open tasks shows 1 task', async () => {
      await expect(page.getByRole('heading', { name: 'Open tasks (1)' })).toBeVisible();
    });

    await test.step('And Open tasks includes "Confirm caterer arrival window" with an Open badge', async () => {
      await expectTaskInSection(page, 'Open tasks', 'Confirm caterer arrival window', 'Open');
    });

    await test.step('And Completed tasks shows 0 tasks', async () => {
      await expect(page.getByRole('heading', { name: 'Completed tasks (0)' })).toBeVisible();
    });
    });
  });
}
