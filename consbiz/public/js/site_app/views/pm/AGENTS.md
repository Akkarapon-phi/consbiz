# Plan editor (`plan-edit`) and planner print

Domain rules (schedule, baselines, structure, resources): `consbiz/consbiz/doctype/construction_management/AGENTS.md`.

## Editor

- Needs write on CM. Full-screen page `plan-edit` (`PlanEdit.vue`, no desk).
- Toolbar in 2 rows: tabs "แผนงาน" / "มุมมอง" / "พิมพ์", and a tool row that scrolls horizontally.
  Column menu lets users toggle and drag-order columns (`settings.column_order`; WBS/task name always first) + table + Gantt + task panel + status bar.
- Plan page and editor share the task/resource/monthly switch in tabs "แผนงาน" and "มุมมอง".
  "แผนงาน" has the task-view filter, the Cut-off group and the autosave switch (editor only).
  "มุมมอง" has groups "แกนเวลา" and "แสดงบนแถบ". The ⋯ menu uses `PlanMenu.vue` and opens desk in a new tab.
- WBS level control sits after the column control. The Baseline picker is next to the Baseline bar button in "มุมมอง";
  the choice is remembered per CM in `consbiz.planner.settings`; if the remembered set no longer exists, `active_baseline` is used.
- Detail panel open state is separate from the selected task; open with the button in "แผนงาน", double-click, or Enter on the focused row.
  Narrow screens use a Sheet that still allows picking other tasks.
- State/edits/Undo/autosave = `planner/planner.js` (computed with `construction_management/schedule.js`, APIs `get_schedule_data` / `save_tasks` like desk Gantt).
  Logic changes in desk `App.vue` must be mirrored in `planner.js`.
- Table + Gantt = `planner/PlanSheet.vue` (one scroll box, table sticky left, drag bars with mouse, touch taps select a task).
  Weeks-in-month and monthly scales have equal-width cells: compute positions with `x()` / `axis.day_at()`, never multiply `ppd` directly.
  Tooltip = `planner/PlanTooltip.vue` (pages write `title`). Task details = `planner/PlanInspector.vue`.
- Editable: start/finish/duration, predecessors, % plan per period (tab "% แผน", `planner/PlanDistribution.vue`, matches desk `plan_dialog.js`),
  people/machines + materials (tab "ทรัพยากร", `planner/PlanResources.vue`, matches `TaskPanel.vue`, saved with `save_tasks`), actual % at the Cut-off date.
  Right-click a row = menu (`planner/PlanMenu.vue`, items in `open_menu` of PlanEdit).
- Structure edits (tab "แผนงาน": add task/subtask, indent/outdent, delete, Shift multi-select) call `construction_management/structure.py`, save immediately, no Undo.
- Excel, saving a Baseline and resource plans still open the desk Gantt page (new tab).
- Leaving the page goes through `set_leave_guard` (api.js), which flushes pending edits first (`planner.flush`).

## Print (tab "พิมพ์", `planner/PlanPrint.vue`)

- Preview on the left + Properties on the right. One "พิมพ์" button opens `shared/components/HtmlViewer.vue`
  (iframe of the same document as the preview, full screen, sharp at any zoom, prints that iframe; 2026-11-18, replaced print + PDF.js preview that blurred), so they always match.
- End-of-bar labels place themselves (`placed_end_texts` in print.js): right/left/truncate, and the timeline end leaves room for status labels.
- Share/download PDF in HtmlViewer = `print_pdf.get_plan_pdf` (generated in the background when the viewer opens, because Web Share must run right after the tap).
  Font family "ConsBiz Print" = Noto Thai + digits/Latin, both embedded as base64 (otherwise digits fall back to the server's wider DejaVu);
  `text-rendering: geometricPrecision` stops Chrome PDF hinting from spacing Thai. Equal-width week/month cells as on screen: positions via `x()` / `vday`, never multiply ppd.
- Server-side Chromium checks HTML against an allowlist: new tags/attributes used in print.js must be added to `ALLOWED_*`.
- Themes = `THEMES` in print.js (screen / formal / desk sidebar keep their layout). Screen/sidebar themes (`screen: true`) use the app palette `options.palette`,
  which PlanPrint reads from `--ss-*` + `.tone-*` of the light theme. Never hard-code colours (2026-11-23).
- Header, summary table and S-curve compare against the Baseline. Print WBS collapse is separate from the table; settings remembered per plan in `consbiz.planner.print.<CM>`.
- Data `planner/print_model.js`; builder `build_print` in `construction_management/print.js`, shared with desk; `print_env.js` replaces desk functions.

## Look-ahead (`Lookahead.vue`)

- Mobile = one week of cards; tablet = 2-week table from the selected week; desktop = tab "ทั้งหมด" (whole range) or from the selected week (matchMedia).
- List header = week tabs + as-of date (`date` of `get_lookahead`) + print (new window copying the app CSS, A4 landscape) + reload.
