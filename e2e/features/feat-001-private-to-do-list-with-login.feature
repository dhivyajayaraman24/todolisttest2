Feature: FEAT-001 Private To-Do List With Login
  The private to-do list lets invited people enter through a one-use sign-in
  link and manage their own saved work without seeing another person's list.

  @FEAT-001 @FAC-001
  Scenario: Invited user opens an unused invitation and lands on their saved list
    Given an invited project lead has a valid unused invitation
    And the project lead already saved "Prepare board update" as an Open task
    When the project lead opens the invitation in a browser
    Then the project lead is signed in
    And My to-do list opens
    And Open tasks shows "Prepare board update"
    And Completed tasks is available for the project lead's finished work

  @FEAT-001 @FAC-002
  Scenario: Invalid invitations return to Sign in while fresh requests stay private
    Given an invited analyst has an expired invitation
    And the same analyst also has an invitation that was already used
    When the analyst opens either invalid invitation
    Then Sign in opens without signing the analyst in
    And the page asks the analyst to request a fresh link
    When the analyst requests a fresh link
    Then the acknowledgement says that eligible addresses will receive a fresh sign-in link
    When the analyst follows the replacement invitation
    Then My to-do list opens for the analyst
    When an uninvited visitor requests a fresh link with their work email
    Then the visitor sees the same acknowledgement
    And the visitor cannot receive a sign-in link
    And the visitor remains on Sign in without access to My to-do list

  @FEAT-001 @FAC-003
  Scenario Outline: Invited user adds an open task and sees useful group counts on each viewport
    Given an invited operations coordinator is signed in on a <viewport> viewport
    And the coordinator has no saved tasks
    When My to-do list opens
    Then Open tasks shows useful guidance instead of a blank space
    And Completed tasks shows useful guidance instead of a blank space
    When the coordinator adds "Confirm caterer arrival window"
    Then Open tasks shows 1 task
    And Open tasks includes "Confirm caterer arrival window" with an Open badge
    And Completed tasks shows 0 tasks

    Examples:
      | viewport |
      | desktop  |
      | mobile   |

  @FEAT-001 @FAC-004
  Scenario Outline: Invited user corrects invalid titles and keeps status changes after refresh
    Given an invited product manager is signed in on a <viewport> viewport
    And My to-do list includes "Draft planning notes" as an Open task
    When the manager tries to add a task with only blank space
    Then a task title field error appears
    And no new task is saved
    When the manager tries to rename "Draft planning notes" to only blank space
    Then a task title field error appears
    And the task remains named "Draft planning notes"
    When the manager renames the task to "Draft planning notes for Friday"
    Then Open tasks includes "Draft planning notes for Friday" with an Open badge
    When the manager completes "Draft planning notes for Friday"
    Then Completed tasks includes "Draft planning notes for Friday" with a Completed badge
    And Open tasks no longer includes "Draft planning notes for Friday"
    When the manager reopens "Draft planning notes for Friday"
    Then Open tasks includes "Draft planning notes for Friday" with an Open badge
    And Completed tasks no longer includes "Draft planning notes for Friday"
    When the manager refreshes the browser
    Then Open tasks still includes "Draft planning notes for Friday" with an Open badge

    Examples:
      | viewport |
      | desktop  |
      | mobile   |

  @FEAT-001 @FAC-005
  Scenario: Invited user cancels and confirms deletion with saved results after refresh
    Given an invited delivery owner is signed in
    And My to-do list includes "Send vendor checklist" as an Open task
    When the owner starts deleting "Send vendor checklist"
    And the owner cancels deletion
    Then Open tasks still includes "Send vendor checklist"
    And Open tasks shows 1 task
    When the owner deletes "Send vendor checklist" and confirms
    Then Open tasks shows 0 tasks
    And Open tasks no longer includes "Send vendor checklist"
    When the owner refreshes the browser
    Then Open tasks still shows 0 tasks
    And "Send vendor checklist" is absent from My to-do list

  @FEAT-001 @FAC-006
  Scenario: Recoverable service problems show retry and avoid false success
    Given an invited team member is signed in
    And the task list service is temporarily unavailable
    When My to-do list tries to load
    Then an error appears with a retry option
    And the empty-list guidance is not shown as the result
    When the service recovers
    And the team member retries loading the list
    Then My to-do list opens with the team member's saved tasks
    When the team member adds "Call venue about access badges"
    But the save is not confirmed by the service
    Then the page does not claim the task was added
    And the team member can refresh the list to reconcile the saved work
