import { expect, test } from '@playwright/test';

import {
  account,
  expectTaskInSection,
  expectTaskNotInSection,
  resetSeedDatabase,
  scenario,
  signInWithPreview,
  taskItem,
} from '../../support/helpers';

test('Invited user cancels and confirms deletion with saved results after refresh', { tag: ['@FEAT-001', '@FAC-005'] }, async ({ page }) => {
  const data = scenario('FAC-005');
  const owner = account(data.accounts[0]);

  await test.step('Given an invited delivery owner is signed in', async () => {
    resetSeedDatabase();
    await signInWithPreview(page, owner.email);
  });

  await test.step('And My to-do list includes "Send vendor checklist" as an Open task', async () => {
    await expectTaskInSection(page, 'Open tasks', 'Send vendor checklist', 'Open');
  });

  await test.step('When the owner starts deleting "Send vendor checklist"', async () => {
    await taskItem(page, 'Open tasks', 'Send vendor checklist').getByRole('button', { name: 'Delete' }).click();
    await expect(page.getByRole('dialog', { name: 'Delete "Send vendor checklist"?' })).toBeVisible();
  });

  await test.step('And the owner cancels deletion', async () => {
    await page.getByRole('dialog').getByRole('button', { name: 'Cancel' }).click();
  });

  await test.step('Then Open tasks still includes "Send vendor checklist"', async () => {
    await expectTaskInSection(page, 'Open tasks', 'Send vendor checklist', 'Open');
  });

  await test.step('And Open tasks shows 1 task', async () => {
    await expect(page.getByRole('heading', { name: 'Open tasks (1)' })).toBeVisible();
  });

  await test.step('When the owner deletes "Send vendor checklist" and confirms', async () => {
    await taskItem(page, 'Open tasks', 'Send vendor checklist').getByRole('button', { name: 'Delete' }).click();
    await page.getByRole('dialog').getByRole('button', { name: 'Delete task' }).click();
  });

  await test.step('Then Open tasks shows 0 tasks', async () => {
    await expect(page.getByRole('heading', { name: 'Open tasks (0)' })).toBeVisible();
  });

  await test.step('And Open tasks no longer includes "Send vendor checklist"', async () => {
    await expectTaskNotInSection(page, 'Open tasks', 'Send vendor checklist');
  });

  await test.step('When the owner refreshes the browser', async () => {
    await page.reload();
  });

  await test.step('Then Open tasks still shows 0 tasks', async () => {
    await expect(page.getByRole('heading', { name: 'Open tasks (0)' })).toBeVisible();
  });

  await test.step('And "Send vendor checklist" is absent from My to-do list', async () => {
    await expect(page.getByText('Send vendor checklist')).toHaveCount(0);
  });
});
