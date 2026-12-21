# Construction planning

Covers Construction Management (CM) + Task, Daily Report / Daily Request, Construction Progress Entry, Construction Baseline,
Variation Order, Extension of Time, delay/EVM/cost/finance, Construction Resource Plan / Material Plan, BOQ and BOQ → plan sync.
Code: this folder, `public/js/construction_management/` (desk Gantt, `schedule.js`, `print.js`), `public/js/project_dashboard/` (CM form tabs),
`consbiz/consbiz/page/construction_gantt/`, `consbiz/boq_app.py`, `office_app/views/boq/`.
ConsERP plan editor UI: `public/js/site_app/views/pm/AGENTS.md`.

## Plan and progress

- Actual progress is stored in `Construction Progress Entry`, created by the system when a `Daily Report` is submitted or progress is entered on the Gantt page.
  Users never enter it directly.
- `Daily Request` (request to approve work in advance) creates no Progress Entry. Submit = approved; then exactly one Daily Report can be created from it.
  Status `Draft` (2026-12-17) = saved but not sent: no approver needed, no ToDo, cannot be approved/rejected. Saving with any other status = send (`Pending`, approver required, ToDo assigned);
  desk saves still send. App: `save_report(submit=1)` sends, `submit=0` keeps `Draft`; `site_app.send_request` sends a draft from the view.
- One day may have several DR / DRQ (split between people). The form shows which ones exist for that day (`consbiz.show_same_day` in `utils.js`).
- % plan / S-curve in `public/js/construction_management/schedule.js` must always match Python.
- Predecessors (FS/SS/FF/SF + lag) are ASAP: `apply_dependencies` exists in Python and `schedule.js` and must match.
- Users see "แผนสัญญา" instead of "Baseline" everywhere (code strings + `th.csv`). DocType/field names and the `plan_basis` value stay "Baseline".
- Several baselines can be stored in `Construction Baseline` (copy of dates / % plan / weight of every row); the Gantt page shows one at a time.
  The one used for reports (`active_baseline`) is copied into the `baseline_*` fields of task rows and cannot be deleted.
- Daily Report/Request compare actual % with the Baseline (no Baseline → current plan `target_progress`) and store the values in the document.
- Dragging/editing the start of a task that has predecessors on the Gantt page = adjusts lag (`hold_start`).
- Excel: `schedule_excel.py`. Import only reads the file; the Gantt page applies the values (undoable).

## Plan structure (`structure.py`)

- Add task / subtask / indent / outdent / delete (Shift = multi-select) save immediately and cannot be undone.
- Tasks added in the plan (`boq_detail` empty) have value 0. A BOQ task cannot become a group or be deleted.
- Saving the first Baseline = confirming the plan: all structure commands are disabled (WBS then only comes from BOQ/VO).
  `unconfirm_plan` (deletes every Baseline) is allowed only while the plan has no progress, no documents referencing a WBS, and no VO tasks.
- Before confirmation: no referencing documents = WBS renumbered for the whole plan; with references = used tasks are locked and new tasks get the next number at the end of the group.
- Tasks added manually do not appear in Daily Report / Daily Request (`is_planning_task`); the planner updates their % in the plan editor.
- Column "เลข BOQ" (`boq_wbs`) = original number in the BOQ.
- New documents that reference a WBS must be added to `CHILD_REFERENCES` / `HEADER_REFERENCES`.

## Variations, extensions, critical path

- Submitted `Variation Order` affects the plan (`apply_variations` in CM). Omissions reduce existing quantities.
  Additions are rows `VO.n` under group `VO` at the end of the table, but count in contract value and % only when `employer_status = Approved`.
- % progress = value of work done ÷ revised contract value (`revised_amount`). The actual S-curve uses the divisor in force at each VO approval date.
- `Extension of Time` with `employer_status = Approved` moves the CM `revised_finish_date` (calendar days).
  `finish_date` stays the original contract date, and task dates are not moved.
- Critical path: `total_float` exists in Python and `schedule.js` and must match (backward pass from the latest finish of leaf tasks).
- Delay/penalty (`delay.py`) and EVM (`evm.py`, AC from GL Entries of Expense accounts linked to the Project) feed the reports
  `Construction Delay Analysis`, `Construction Earned Value` and the CM overview tab.

## Value visibility

- Money fields of CM and Task are permlevel 1. For users without it, `get_schedule_data` sends values as shares of the contract
  (`hide_values`, total = 100 so % and S-curve still compute); `get_dashboard` strips money (`hide_money`). UI hides via `can_view_value` / `show_values`.
- CM `budget_cost` is permlevel 1 (Projects Manager only), so the EVM report is Projects Manager only.

## CM form tabs (desk)

- Tabs "ภาพรวม" / "Gantt" / "ทรัพยากร" / "คลังวัสดุ" / "Look-ahead" / "การเงิน" / "เอกสารโครงการ" are Vue, loaded when opened (`PROJECT_TABS` in `construction_management.js`).
- Overview/documents: `public/js/project_dashboard` (data `dashboard.py`). The CM header has no add button.
- Look-ahead: daily plan over several weeks grouped by top-level WBS, data `lookahead.py` against the current plan.
  Each day is a box coloured by its status as of the view date (done / missed plan / view date / upcoming / done off-plan / completed).
- Finance (`Finance.vue`, `finance.py`): monthly cash flow (Cash Plan matches the summary table under the Gantt) + EVM.
- Cost by category (`cost.py`, no extra input on purchase documents): category = `Cost Category` (data, not code),
  linked via `custom_cost_category` on Item Group / Account (unset = parent's). Actual = same GL as EVM AC.
  Split by the Item Group of the document line (PI/PR/Stock Entry); no line = the account's category. Committed = PO amount not yet invoiced.
  Budgets in CM table `cost_budgets` (permlevel 1). Button "เติมงบวัสดุจากแผน" = material plan x latest purchase rate.
- The Gantt inside the form is `embedded` mode = view only (thin bar `ViewBar.vue`) on a dummy page (`embedded_page.js`). Never touch the form header.
  Editing happens only on the full-screen page `/app/construction-gantt/<CM>` (button "แก้ไขแผนงาน" in `ViewBar`, toolbar `Toolbar.vue`).
- ConsERP has its own plan editor (`PlanEdit.vue`) using the same `schedule.js` and APIs; `schedule.js` changes affect both.
- Tabs reload when the plan changes (`activate` → `check_remote`); after a plan change the form calls `reload_doc`. Opening a tab hides the side panel (`.consbiz-wide-form`).
- Toolbar menus/panels use `frappe.ui.Dropdown` / `frappe.ui.Popover` (via `EsDropdown.vue` / `EsPopover.vue`); never Bootstrap dropdowns.

## Resource and material plans

- `Construction Resource Plan`, `Construction Material Plan`: one per CM, named like the CM.
- Resource names must match those entered in Daily Reports. Material order-by dates follow the plan via `refresh_dates` in `CM.on_update`.
- Full-screen Gantt: clicking a WBS/task name opens the right panel `TaskPanel.vue` to edit that task's items
  (undoable, saved with `save_tasks` → `resources.py` `save_plans`, which checks the plan's `modified`). Material rows are always editable/deletable.
- Order-by / reserve-by dates (calendar days) exist in `resources.py` and `prep_by_task` in `schedule.js` and must match. Column "เตรียมล่วงหน้า (วัน)".
- CM tab "ทรัพยากร" (`project_dashboard/Resources.vue`, data `resources.get_overview`) is view only.
- Material status is not tied to MRs row by row: `get_supply` sums MR (including drafts) / PO / receipts (PR, PI with update stock,
  Stock Entry Material Receipt) per (project + Item) in stock UOM, split own purchase / customer provided, then `allocate` assigns them to the earliest-needed rows first.
  Python (`construction_material_plan.py`) and `allocate_materials` in `schedule.js` must match.
- MR project = `custom_project` (doc_events `set_item_project` copies it to items so PO/PR inherit the project).
- Gantt "ทรัพยากร" view (`ResourceGantt.vue`): rows are people/machines/materials, view only.
- Employer-supplied materials in the plan: see `public/js/site_app/views/store/AGENTS.md`.

## BOQ

- ConsERP office section `boq` (`/conserp/boq`, `office_app/views/boq/`, API `consbiz/boq_app.py`): create/edit drafts, Excel import/export,
  submit, create plan. Replaces the desk form. Projects Manager / System Manager only.
- A plan can be created while the BOQ is a draft. Edit the draft then "อัปเดตแผนงาน" (`boq_sync.py`, shows a summary first):
  existing rows keep dates/predecessors; name/qty/rate/order/WBS follow the BOQ, matched by `boq_detail` then task name + UOM;
  lump-sum items keep their plan value; rows in use cannot be deleted/renumbered/made into groups. Only allowed while there is no Baseline/VO.
  `boq_app.fill` must keep BOQ row ids (the plan references them).
- A Baseline needs a submitted BOQ. Submitting a BOQ requires the plan to be in sync (`BOQ.before_submit`). After submit, changes go through VO.
  A BOQ with a plan cannot be cancelled (`BOQ.before_cancel`).
- Totals/WBS numbers in `BoqForm.vue` must match `calculate_row` / `assign_wbs` in `boq.py`.

## Daily Report photos and print (2026-12-13)

- Photos = child table `photos` (`Daily Report Photo`: `image` Attach Image, `wbs` empty = day photo, `caption`). `wbs` must be an item of the same report (`validate_photos`).
  App: `PhotoStrip.vue` in `ReportForm.vue` (per item + day photos; upload without attach, saved via `save_report`), shown in `ReportView.vue`.
  Loose image Files attached to the document (from desk) show as day photos (`site_app.legacy_photos`).
- Print: Print Format `Daily Report` is in `print_settings.HTML_FORMATS`, so the app shows it in the HTML preview (`DocPrint.vue`, `/printview` + iframe print, no PDF needed first);
  `print_html_of` returns `copies: 0` (no original/copy ticks). Keep the format to one page when possible: a page holding only the signature block looks blank.
- Daily Report PDF from the HTML preview (share/download) = `site_docs.html_format_pdf` (`print_settings.standalone_html` inlines CSS, fonts, photos; no scripts). Frappe's `download_pdf` waited ~60 s because the Print Format's font URLs use `get_url()` (e.g. `https://host:8000`) that headless Chromium cannot reach.
- Daily Report print format paginates with `paginate.js` (`#ec-src`, `sheet_css()`, `paginate_script()`, `data-class="pf"`) so preview = print = PDF page for page. New HTML formats in ConsERP must do the same.
  Print Formats `Daily Request` and `Daily Request Modern 3` (same look as Daily Report Modern 3, no money: current + this request = expected %, approver comment box, two signatures) are HTML formats too (in `HTML_FORMATS`, sub-tasks under their task row). App default for Daily Request is still the standard one (`DEFAULTS`). A format left out of `HTML_FORMATS` goes through Frappe `download_pdf` and takes ~60 s (font URLs).
- Daily Report / Daily Request have sub-tasks (`details`, child `Daily Work Detail`: wbs, detail name, remarks (free note: STA range, location, etc.; replaced the old STA field), qty, uom, key) added in the form with `SubWorks.vue`. Photos link to a sub-task by `Daily Report Photo.detail_key` (= `Daily Work Detail.key`, client-generated; empty = general photo of the work item). Sub-task quantity is informational and not added to task progress (units differ). A row may have qty/% 0 only when it has a non-empty sub-task (`wbs_with_details`, matched by `has_details` in `ReportForm.vue`); on submit it still creates a 0% Progress Entry, and any Progress Entry = task started (`task_status(..., started)`, `forecast_dates` uses its first date). Sub-tasks never become CM tasks. `daily_work_detail.validate_details` runs in both documents. Neither form asks for `location` any more (2026-12-17): the task row has only `remarks` (placeholder suggests the location), sub-task `remarks` holds STA/location; `location` stays in the DocTypes for old documents and prints as `location · remarks`. Construction Management Task has `abbr` (short name, e.g. DR04-1; editable in the desk grid only so far) used in the LINE text.
- "ส่งเข้าไลน์" (report/request view menu) builds the LINE message with `shared/line_text.js` (`build_line_text`, `share_to_line`: Web Share with photos, clipboard fallback). Keep the format in line with how the site team writes reports in LINE.
- Daily Report formats are chosen in the app (Reports list, ⋯ > ตั้งค่า, `print_settings.SECTIONS["work"]`): standard and Modern 3 (default, `print_settings.DEFAULTS`; grayscale, few solid fills to save ink; task short name follows the same nearest-group rule as `abbr_of` in `shared/line_text.js`). A new one must be added to `LABELS` and `HTML_FORMATS`.
  `render_pdf` for them uses margin 0 (the A4 sheet already has its margins; adding more makes Chromium shrink the page). `<img>` must use double quotes, the company logo needs `class="pf-logo"` before `src` (else it is cropped 3:2).
  Sub-tasks (`details`) print under their task row, first one in the same `<tbody>`.
- Daily Report weather: `weather` options แจ่มใส/มีเมฆบางส่วน/มีเมฆมาก/ฝนตก/ฝนตกหนัก/พายุ; rainy ones (`RAINY_WEATHER`) take `weather_periods` (child `Daily Report Weather`: start/end time, any number of periods); `has_weather_impact` + `weather_lost_hours` (hours work stopped that day, required when ticked) are the data for weather reports / extension-of-time claims. Shown in form, view, print and the LINE text.

## Daily Report manpower / equipment masters (2026-12-14)

- `Labour Role` / `Equipment Type` (name = the text, so old reports stay valid) are Link targets of `Daily Report Labour.role` / `Daily Report Equipment.equipment`
  (the child tables are shared with Daily Request). Edited in ConsERP master data (`md-labour-roles`, `md-equipment-types`).
- Checkbox `is_default` (+ `sort_order`) = shown in every new report with qty 0 (`get_default_resources`); `DEFAULT_LABOUR` / `DEFAULT_EQUIPMENT` are only the seed and the fallback when no master exists.
- Names typed in a report are created as masters by `ensure_resource_masters` (in `remove_empty_resources`, `ignore_permissions`); the form picks from `get_report_form.resource_options` (ComboBox) with "+ สร้างใหม่".
- Seed + merge of old text: patch `seed_resource_masters` (also called from `install.py`). Construction Resource Plan `resource` stays free text.

## BOQ table in ConsERP

- Two-level table header with column dividers; a group is created from a child row and moved by dragging.
