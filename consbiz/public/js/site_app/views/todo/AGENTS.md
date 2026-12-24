# Assigned work (Todo) · `/conserp/todo`

Work assigned inside a project ("ตามเหล็กล็อต 2"), agreed 2026-12-24. It is NOT the construction plan: never link it to % progress of the plan.
Backend `consbiz/project_todo.py`, DocTypes `Project Todo` + `Project Todo Assignee` + `Project Todo Item`. CSS `shared/styles/14-todo.css` (`td-`).

- Several assignees share one task (first row = main person). Anyone of them can tick, add checklist items and send for review.
- % = ticked checklist items / all items. No checklist = no % shown.
- Pressing done does NOT finish the task: `Open → Working → To Review → Done`, or back to `Working` with a required reason (`rework_count`, shown as "ต้องแก้").
  Reviewer = the assigner or a project manager. Only exception: when the assigner presses done, the task finishes at once and
  the assignees are told (`finishes_now` in Python and `todo.js`); a manager who did not assign it still sends it for review.
- While `To Review` / `Done` the checklist is locked (withdraw or reopen first).
- "ผ่านมาแล้ว" = calendar time from `assigned_on` to now, or to `done_on` (includes waiting for review and holidays). Computed on the server.
- Follow-up log = Comments (typed by people) + Info comments (events written by `log()`), one timeline.
- Visibility: assigner, assignees, and anyone who can read the Project (`query_conditions` / `has_permission` hooks). Assignees without Project read
  still see their own tasks, so the section is shown by `is_member()`, not by Project read.
- Desk User has DocType write only for attachments. `ProjectTodo.guard_direct_edit` rejects direct field edits so nobody can skip the review through the REST API;
  every change goes through `project_todo.py`, which sets `flags.from_app`.
- Pages (agreed 2026-12-24): `todo` = "วันนี้" (`TodoToday.vue`, only my work: 7-day strip, overdue always on top, waiting for my review, the chosen day).
  `todo-all` (all projects, own project filter) and `pm-todo` (menu in the project section, selected project) = `TodoAll.vue` with 4 views over the same rows and
  filters: list, board, calendar, timeline. Last view is kept in `consbiz.todo.mode`. Timeline only ≥768px. No separate calendar page and no Inbox view.
- New mobile look: `todo` belongs to Home (Home bottom bar). `todo-all` is its own app: back arrow, bottom bar = its views + "รอตรวจ" (the `review` tab), set through
  `inject("page_nav")` (AppShell) and cleared on unmount; all filters (scope, project, person) are in one sheet behind the filter icon, the active ones are written under the title. Home grid and ☰ open `todo-all` (`open_module` in `mobile/home.js`).
  Elsewhere the views are the `ViewModes` buttons.
- Moving between steps from a row circle or a dragged card goes through `move_action` / `finish` in `todo.js`; only a reviewer can drop on "เสร็จ".
- Timeline bar = `start_date` (optional, falls back to the assigned date) → `due_date`; no due date = open-ended bar up to today.
- Calendar also shows holidays, approved leave and PO deliveries (`project_todo.get_calendar`, only what the user can read), always, without switches
  (user, 2026-12-24). Invoices due were removed: only accounting cares and they have their own pages. Dots/labels: task blue, overdue red, done green,
  delivery brown (`--ss-earth`). Day number: holiday red, someone on leave yellow (`--ss-day-leave`), no dot for either; cells are tinted only ≥768px. Phones show one
  dot per kind (tasks: overdue > open > done). Always 6 weeks and a fixed-width month box, so nothing moves when the month changes. Leave is not tied to a project.
- Reminders: `remind_due` (daily): on the due date, 1 day late, then every 7 days. `remind_review`: nobody reviewed
  for 2 days → the assigner, again every 2 days; day 5, then every 7 days → project managers who can read the project (from day 2 if the assigner's account is disabled).
