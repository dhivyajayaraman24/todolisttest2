import { expect, test } from '@playwright/test';

import {
  account,
  openInvitation,
  requestFreshLink,
  resetSeedDatabase,
  scenario,
} from '../../support/helpers';

test('Invalid invitations return to Sign in while fresh requests stay private', { tag: ['@FEAT-001', '@FAC-002'] }, async ({ page }) => {
  const data = scenario('FAC-002');
  const analyst = account(data.accounts[0]);
  const visitor = account(data.accounts[1]);
  const [expiredInvitation, usedInvitation, replacementInvitation] = data.links;

  await test.step('Given an invited analyst has an expired invitation', async () => {
    resetSeedDatabase();
    expect(analyst.email).toBe('analyst@example.test');
    expect(expiredInvitation).toBe('link-analyst-expired');
  });

  await test.step('And the same analyst also has an invitation that was already used', async () => {
    expect(usedInvitation).toBe('link-analyst-used');
  });

  await test.step('When the analyst opens either invalid invitation', async () => {
    await openInvitation(page, expiredInvitation);
    await expect(page.getByRole('heading', { name: 'One place for your work' })).toBeVisible();
    await openInvitation(page, usedInvitation);
  });

  await test.step('Then Sign in opens without signing the analyst in', async () => {
    await expect(page.getByRole('heading', { name: 'One place for your work' })).toBeVisible();
    await expect(page.getByRole('heading', { name: 'My to-do list' })).toHaveCount(0);
  });

  await test.step('And the page asks the analyst to request a fresh link', async () => {
    await expect(page.getByText(/Request a fresh link to continue/)).toBeVisible();
    await expect(page.getByRole('button', { name: 'Request a fresh link' })).toBeVisible();
  });

  await test.step('When the analyst requests a fresh link', async () => {
    await requestFreshLink(page, analyst.email);
  });

  await test.step('Then the acknowledgement says that eligible addresses will receive a fresh sign-in link', async () => {
    await expect(page.getByText(/eligible.*fresh sign-in link/)).toBeVisible();
  });

  await test.step('When the analyst follows the replacement invitation', async () => {
    await openInvitation(page, replacementInvitation);
  });

  await test.step('Then My to-do list opens for the analyst', async () => {
    await expect(page.getByRole('heading', { name: 'My to-do list' })).toBeVisible();
  });

  await test.step('When an uninvited visitor requests a fresh link with their work email', async () => {
    await page.context().clearCookies();
    await page.goto('/');
    await requestFreshLink(page, visitor.email);
  });

  await test.step('Then the visitor sees the same acknowledgement', async () => {
    await expect(page.getByText(/eligible.*fresh sign-in link/)).toBeVisible();
  });

  await test.step('And the visitor cannot receive a sign-in link', async () => {
    await expect(page.getByRole('link', { name: /sign-in link/i })).toHaveCount(0);
  });

  await test.step('And the visitor remains on Sign in without access to My to-do list', async () => {
    await expect(page.getByRole('heading', { name: 'One place for your work' })).toBeVisible();
    await expect(page.getByRole('heading', { name: 'My to-do list' })).toHaveCount(0);
  });
});
