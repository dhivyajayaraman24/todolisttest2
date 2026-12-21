import { expect, test } from '@playwright/test';

import {
  account,
  addTask,
  expectTaskInSection,
  expectTaskNotInSection,
  resetSeedDatabase,
  scenario,
  signInWithPreview,
  taskItem,
  taskSection,
  viewportSize,
} from '../../support/helpers';

for (const viewport of scenario('FAC-004').viewports as Array<'desktop' | 'mobile'>) {
  test.describe(viewport, () => {
    test('Invited user corrects invalid titles and keeps status changes after refresh', { tag: ['@FEAT-001', '@FAC-004'] }, async ({ page }) => {
      const data = scenario('FAC-004');
      const manager = account(data.accounts[0]);

    await test.step(`Given an invited product manager is signed in on a ${viewport} viewport`, async () => {
      resetSeedDatabase();
      await page.setViewportSize(viewportSize(viewport));
      await signInWithPreview(page, manager.email);
    });

    await test.step('And My to-do list includes "Draft planning notes" as an Open task', async () => {
      await expectTaskInSection(page, 'Open tasks', 'Draft planning notes', 'Open');
    });

    await test.step('When the manager tries to add a task with only blank space', async () => {
      await addTask(page, '   ');
    });

    await test.step('Then a task title field error appears', async () => {
      await expect(page.getByRole('alert').filter({ hasText: 'Enter a task title.' })).toBeVisible();
    });

    await test.step('And no new task is saved', async () => {
      await expect(taskSection(page, 'Open tasks').getByRole('listitem')).toHaveCount(1);
    });

    await test.step('When the manager tries to rename "Draft planning notes" to only blank space', async () => {
      await taskItem(page, 'Open tasks', 'Draft planning notes').getByRole('button', { name: 'Rename' }).click();
      await page.getByRole('dialog').getByLabel('Task title').fill('   ');
      await page.getByRole('dialog').getByRole('button', { name: 'Save changes' }).click();
    });

    await test.step('Then a task title field error appears', async () => {
      await expect(page.getByRole('dialog').getByRole('alert')).toHaveText('Enter a task title.');
    });

    await test.step('And the task remains named "Draft planning notes"', async () => {
      await expectTaskInSection(page, 'Open tasks', 'Draft planning notes', 'Open');
    });

    await test.step('When the manager renames the task to "Draft planning notes for Friday"', async () => {
      await page.getByRole('dialog').getByLabel('Task title').fill('Draft planning notes for Friday');
      await page.getByRole('dialog').getByRole('button', { name: 'Save changes' }).click();
    });

    await test.step('Then Open tasks includes "Draft planning notes for Friday" with an Open badge', async () => {
      await expectTaskInSection(page, 'Open tasks', 'Draft planning notes for Friday', 'Open');
    });

    await test.step('When the manager completes "Draft planning notes for Friday"', async () => {
      await taskItem(page, 'Open tasks', 'Draft planning notes for Friday').getByRole('button', { name: 'Complete task' }).click();
    });

    await test.step('Then Completed tasks includes "Draft planning notes for Friday" with a Completed badge', async () => {
      await expectTaskInSection(page, 'Completed tasks', 'Draft planning notes for Friday', 'Completed');
    });

    await test.step('And Open tasks no longer includes "Draft planning notes for Friday"', async () => {
      await expectTaskNotInSection(page, 'Open tasks', 'Draft planning notes for Friday');
    });

    await test.step('When the manager reopens "Draft planning notes for Friday"', async () => {
      await taskItem(page, 'Completed tasks', 'Draft planning notes for Friday').getByRole('button', { name: 'Reopen task' }).click();
    });

    await test.step('Then Open tasks includes "Draft planning notes for Friday" with an Open badge', async () => {
      await expectTaskInSection(page, 'Open tasks', 'Draft planning notes for Friday', 'Open');
    });

    await test.step('And Completed tasks no longer includes "Draft planning notes for Friday"', async () => {
      await expectTaskNotInSection(page, 'Completed tasks', 'Draft planning notes for Friday');
    });

    await test.step('When the manager refreshes the browser', async () => {
      await page.reload();
    });

    await test.step('Then Open tasks still includes "Draft planning notes for Friday" with an Open badge', async () => {
      await expectTaskInSection(page, 'Open tasks', 'Draft planning notes for Friday', 'Open');
    });
    });
  });
}
