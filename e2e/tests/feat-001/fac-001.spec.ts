import { expect, test } from '@playwright/test';

import {
  account,
  expectTaskInSection,
  openInvitation,
  resetSeedDatabase,
  scenario,
  taskSection,
} from '../../support/helpers';

test('Invited user opens an unused invitation and lands on their saved list', { tag: ['@FEAT-001', '@FAC-001'] }, async ({ page }) => {
  const data = scenario('FAC-001');
  const projectLead = account(data.accounts[0]);
  const invitation = data.links[0];

  await test.step('Given an invited project lead has a valid unused invitation', async () => {
    resetSeedDatabase();
    expect(projectLead.email).toBe('project.lead@example.test');
    expect(invitation).toBe('link-project-lead-valid-unused');
  });

  await test.step('And the project lead already saved "Prepare board update" as an Open task', async () => {
    await openInvitation(page, invitation);
  });

  await test.step('When the project lead opens the invitation in a browser', async () => {
    await expect(page).toHaveURL('http://127.0.0.1:5173/');
  });

  await test.step('Then the project lead is signed in', async () => {
    await expect(page.getByRole('button', { name: 'Refresh' })).toBeVisible();
    await expect(page.getByRole('heading', { name: 'One place for your work' })).toHaveCount(0);
  });

  await test.step('And My to-do list opens', async () => {
    await expect(page.getByRole('heading', { name: 'My to-do list' })).toBeVisible();
  });

  await test.step('And Open tasks shows "Prepare board update"', async () => {
    await expectTaskInSection(page, 'Open tasks', 'Prepare board update', 'Open');
  });

  await test.step("And Completed tasks is available for the project lead's finished work", async () => {
    await expect(taskSection(page, 'Completed tasks')).toBeVisible();
    await expect(page.getByRole('heading', { name: /^Completed tasks \(/ })).toBeVisible();
  });
});
