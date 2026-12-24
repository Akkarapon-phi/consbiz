# Assigned work (Todo) · `/conserp/todo`

Work assigned inside a project ("ตามเหล็กล็อต 2"), agreed 2026-12-24. It is NOT the construction plan: never link it to % progress of the plan.
Backend `consbiz/project_todo.py`, DocTypes `Project Todo` + `Project Todo Assignee` + `Project Todo Item`. CSS `shared/styles/14-todo.css` (`td-`).

- Several assignees share one task (first row = main person). Anyone of them can tick, add checklist items and send for review.
- % = ticked checklist items / all items. No checklist = no % shown.
- Pressing done does NOT finish the task: `Open → Working → To Review → Done`, or back to `Working` with a required reason (`rework_count`, shown as "ต้องแก้").
  Reviewer = the assigner or a project manager. Only exception: a task assigned to yourself alone finishes at once.
- While `To Review` / `Done` the checklist is locked (withdraw or reopen first).
- "ผ่านมาแล้ว" = calendar time from `assigned_on` to now, or to `done_on` (includes waiting for review and holidays). Computed on the server.
- Follow-up log = Comments (typed by people) + Info comments (events written by `log()`), one timeline.
- Visibility: assigner, assignees, and anyone who can read the Project (`query_conditions` / `has_permission` hooks). Assignees without Project read
  still see their own tasks, so the section is shown by `is_member()`, not by Project read.
- Desk User has DocType write only for attachments. `ProjectTodo.guard_direct_edit` rejects direct field edits so nobody can skip the review through the REST API;
  every change goes through `project_todo.py`, which sets `flags.from_app`.
- One list component for two places: `todo` (all projects, starts at "ของฉัน", own project filter) and `pm-todo` (menu in the project section, selected project).
- Reminders: `remind_due` (daily): on the due date, 1 day late, then every 7 days.
