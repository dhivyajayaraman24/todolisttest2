# Product Requirements Document (PRD)

## Document Metadata

- **Product/Application:** Private To-Do List
- **Version:** 1.0

---

## 1. Executive Summary

Give the owner and staff of a small business one private to-do list each, accessible in desktop and mobile browsers. Invited users sign in with an email link, then add, view, rename, complete, reopen, or delete their own tasks. Sign-in is part of the single feature, not a separate feature.

## 2. Problem Statement

The owner and staff miss work because tasks are scattered across notes and messages. The business has examples of missed tasks but has not yet counted how often they occur.

## 3. Product Vision

Each employee has one place to capture their work and see what remains open, without exposing their list to coworkers or the owner.

## 4. Goals and Success Measures

### 4.1 Goals

- Give each owner and staff account a single private place to track work.
- Reduce the number of tasks missed by their agreed deadlines.

### 4.2 Success Measures

| ID | Measure | Baseline | Target | Measurement Method |
|---|---|---|---|---|
| KPI-001 | Number of tasks not completed by their agreed deadline, even if finished later | TBD (OQ-001) | TBD (OQ-001); set the reduction target after collecting the baseline | The same owner and staff record missed deadlines in a separate tally across two comparable, equal-length periods: one before launch and one after. Compare the totals against the agreed target. |

## 5. Scope

### 5.1 In Scope

- One feature: a private to-do list with invitation-only email-link sign-in and self-service replacement links.
- Add, view, rename, complete, reopen, and delete tasks in desktop and mobile browsers.
- Launch team sends all invitations outside the app; users manually copy any existing open tasks they still need.

### 5.2 Out of Scope

- Shared lists, task assignment, and access to another user's list, including access by the owner.
- Public sign-up, in-app invitation management, password login, and native apps.
- Task due dates, reminders, automated imports, and in-app missed-task reporting. Deadline tracking stays in the separate tally.

## 6. Personas and Users

### PERSONA-001 — Business Owner

- **Description:** Small-business owner using the app for their own tasks.
- **Primary Need:** See and manage their own open work in one place.
- **Key Pain Point:** Work is missed when tasks are scattered across notes and messages.

### PERSONA-002 — Staff Member

- **Description:** Invited employee with a private list.
- **Primary Need:** Capture and update their own tasks without sharing the list with coworkers.
- **Key Pain Point:** Unfinished tasks are easy to overlook when tracking them across notes and messages.

## 7. Assumptions and Dependencies

### Assumptions

- ASM-001 — (assumption) Users can access the inbox associated with their invitation.

### Dependencies

- DEP-001 — Email delivery for initial invitations and replacement sign-in links.
- DEP-002 — The launch team has the intended users' email addresses and sends invitations outside the app.
- DEP-003 — The owner and participating staff maintain the separate tally before and after launch.

## 8. Functional Requirements

### PRD-FR-001 — Invitation-Only Sign-In

- **Priority:** Must
- **Feature:** FEAT-001
- **Persona:** PERSONA-001, PERSONA-002

**Requirement**

The system shall let invited users sign in to their own list using an email link, without a password. An invited user shall be able to request a fresh link from the sign-in page if their previous link has expired or been used.

**Business Rationale**

Users can regain access without asking the launch team to resend an invitation, while access remains limited to invited accounts.

**Acceptance Criteria**

1. Opening a valid, unused sign-in link signs the invited user in and opens their own list.
2. Opening an expired or previously used link does not create a session; the sign-in page lets the invited user request a fresh link, and the new link signs them in.
3. An uninvited email address cannot obtain access through the sign-in page.

---

### PRD-FR-002 — Manage Personal Tasks

- **Priority:** Must
- **Feature:** FEAT-001
- **Persona:** PERSONA-001, PERSONA-002

**Requirement**

The system shall let signed-in users add, view, rename, complete, reopen, and delete tasks on their own list in desktop and mobile browsers.

**Business Rationale**

Users can record what needs doing and keep the list current as work changes.

**Acceptance Criteria**

1. On both desktop and mobile, a signed-in user can add a task and see it on their list as open.
2. Renaming a task displays its updated title; completing and reopening it visibly changes its status to completed and open, respectively.
3. After refreshing the page, saved tasks retain their titles and statuses, and deleted tasks do not reappear.

## 9. Non-Functional Requirements

### PRD-NFR-001 — Task Privacy

- **Category:** Privacy
- **Priority:** Must

**Requirement**

The system shall allow only the authenticated owner of a task to read or change it. The business owner account shall have no special access to staff lists.

**Acceptance Criteria**

1. An unauthenticated session cannot read or change tasks.
2. Given separate owner and staff accounts, neither account can view or change the other's tasks, including through a direct request for the other account's task. Denied requests disclose no task data and leave the task unchanged.

## 10. User Journeys

### JOURNEY-001 — Sign In and Track Work

1. The launch team emails the user an invitation outside the app.
2. The user follows the sign-in link. If it has expired or already been used, they request a fresh link on the sign-in page and use that instead.
3. The user opens their private list, manually copies any open tasks they still need, and updates the list as work changes. Other users cannot see their tasks.

**Related Requirements:** PRD-FR-001, PRD-FR-002, PRD-NFR-001

## 11. Feature Breakdown

### FEAT-001 — Private To-Do List With Login

- **Summary:** One private task list per invited owner or staff account, with email-link sign-in and task management on desktop and mobile browsers.
- **Priority:** Must
- **Related Requirements:** PRD-FR-001, PRD-FR-002, PRD-NFR-001

#### Single Specification — Five Implementation Tasks

1. **Build invitation-based sign-in**: Enable account setup for invitations sent outside the app, valid-link sign-in, and fresh-link requests from the sign-in page. (PRD-FR-001)
2. **Store tasks and enforce account ownership**: Persist each task's title and status, and restrict all reads and changes to the authenticated task owner. (PRD-FR-002, PRD-NFR-001)
3. **Build the responsive task list**: Add controls to create, view, rename, complete, reopen, and delete tasks on desktop and mobile. (PRD-FR-002)
4. **Verify acceptance criteria**: Test valid, expired, and used links; task updates and persistence on desktop and mobile; and denied access for signed-out users and other accounts. (PRD-FR-001, PRD-FR-002, PRD-NFR-001)
5. **Prepare launch and measurement**: Coordinate the baseline tally and target with the owner, prepare invitation and manual-copy instructions, then send invitations to all intended users at launch. (KPI-001)

## 12. Constraints

- CON-001 — Deliver one feature, one specification, and five implementation tasks.
- CON-002 — Support desktop and mobile browsers; invitation sending remains outside the app.
- CON-003 — No fixed deadline, budget cap, required vendor or platform, or special compliance requirement has been identified.

## 13. Risks

| ID | Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|---|
| RISK-001 | Invitation or sign-in email is delayed or filtered | High: users cannot sign in | Not assessed | Verify delivery before rollout and tell users how to request a fresh link. |
| RISK-002 | Inconsistent tallies obscure whether missed work decreased | High: the business cannot judge the result | Not assessed | Use the same participants, missed-task definition, and equal-length periods before and after launch. |
| RISK-003 | Users overlook open work during the move from notes and messages | Medium: existing work may still be missed | Not assessed | Ask each user to review their notes and messages and manually copy the open tasks they still need. |

## 14. Open Questions

| ID | Question | Owner | Status | Decision/Due Date |
|---|---|---|---|---|
| OQ-001 | What are the two measurement windows, the observed baseline count, and the agreed reduction target? | Business owner | Open | Choose the windows before baseline collection; set the target after the baseline and before launch. |
| OQ-002 | How long should sign-in links and sessions last, and how should the launch team revoke access when a staff member leaves? | Launch team | Open | Before implementation of sign-in. |
| OQ-003 | Which email delivery service will the launch team use, and who handles persistent delivery failures? | Launch team | Open | Before rollout. |

## 15. Release and Rollout Considerations

- **Target Release:** First release; no fixed launch date identified.
- **Rollout Approach:** Collect the baseline before launch. At launch, the launch team sends invitations outside the app to the owner and all intended staff.
- **Migration Considerations:** Users manually copy the open tasks they still need from notes and messages. No automated import.
- **Training/Support Considerations:** Include short instructions on signing in, requesting a fresh link, and copying existing open tasks with the rollout materials.

## 16. Definition of Product Success

The product is successful when:

- The post-launch missed-task count meets the reduction target agreed after baseline collection, using the same participants and an equal-length, comparable measurement period.
- All Must-priority requirements are accepted.
- Required quality, security, and compliance outcomes are evidenced, including successful task and sign-in flows on desktop and mobile and verified isolation between accounts. No special compliance requirement has been identified.