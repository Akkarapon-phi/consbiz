# ConsERP site app (`/conserp`, mobile first)

www page `consbiz/www/site.html` + Vue in `public/js/site_app/`, one app split into sections; installable to the home screen.
This bundle also carries the office sections (`office_app/`, see its AGENTS.md). Framework rules: `shared/AGENTS.md`.
Plan editor: `views/pm/AGENTS.md`. Store/stock: `views/store/AGENTS.md`. Purchase requests (`buy`): `shared/docs/AGENTS.md`. Bar cut: `consbiz/consbiz/doctype/bar_cut_plan/AGENTS.md`.

- Sections in `sections.js`, page → component in `views.js`: store (`views/store/`, API `consbiz/store_app.py`) / work control (`views/work/`, incl. concrete) /
  plan (`views/pm/`) / resources (`views/resources/`). API of the last three + the plan's finance menu (`views/finance/`) is `consbiz/site_app.py`.
- Site sections require a project.
- `/store/...` redirects to `/conserp/store/...` (`website_redirects`), so installed icons still work. `/app/site-store` redirects to `/conserp/store`.

## Work control (`work`)

- Overview: actual/plan % + S-curve (`SCurve.vue`, data `dashboard.progress_curve`), report calendar (`get_site_calendar`)
  + tabs report table / requests; multi-select and print as one file (`ReportList.vue`, `site_app.get_report_list` / `reports_pdf`).
- Write Daily Report / request-approve-decline Daily Request in the app (`ReportForm.vue` step form, `ReportView.vue`, API `site_app.save_report`).
  Steps/tabs have no numbers and can be switched freely; all checks run only on save (`step_error`). Required fields carry a red `*` (`.ss-field-label em`, or `.ss-req` where there is no label).
  Like desk, the form has one primary "บันทึก" (saves as draft: Daily Request `Draft`); confirm (report) / "ส่งขออนุมัติ" (request, `send_request`) is on the view page after saving.
  View page = one column whose cards follow the edit tabs (facts/KPIs → items → people/machines → notes, titles = tab labels, `STEP_LABELS` must match `STEPS`);
  a row's remarks show under the task name; each card's pencil opens the form at that tab (`report-form?step=<key>`). No day photos section (photos belong to tasks/sub-tasks).
  The app sends only fields in `FORM_FIELDS` / `ITEM_FIELDS`; everything else is computed in the document's validate as on desk.
- New forms keep a draft in localStorage while typing (survives lost signal).
- Requests can be made for any day (back-dated allowed).
- PDF/share: `site_app.pdf_url` picks the PDF generator like desk printing (Print Format → Print Settings).
- Inspection Request / Punch List are created in `views/project_docs/` (shared with the plan section, same data).
- Daily Report button "ดึงจำนวนจากลงเวลาคนงาน" (`labour_on`) pulls counts from labour timesheets.

- New phone look (`site_app/mobile/Work*.vue`, 2026-12-25): lists and home are separate files (`looks()` in `views.js`); `ReportForm.vue`, `ReportView.vue`, `ConcreteForm.vue` keep data, saving
  and sheets and render `WorkReportForm` / `WorkReportView` / `WorkPour` with one `m` object on `lab_on`. The report is one page; "ส่งรายงาน" / "ส่งขออนุมัติ" send straight from the form
  after a check sheet (`save_report` submit=1), unlike the other looks. Crew numbers of the previous report come only from the button (`site_app.last_crew`), never automatically.
  Inspection, punch list and bar cut plan pages reuse the old files with CSS only. Bar cutting stays its own section, reached from the shortcut on the home page.

## Plan section (`pm`, needs read on CM)

- Overview (`dashboard.get_dashboard`), plan (`Plan.vue` = `PlanEdit.vue` in `readonly`, same Gantt table as the editor),
  look-ahead (`lookahead.get_lookahead`, day status matches `LookAhead.vue`),
  documents (`PmDocs.vue`, one document kind = one tab: VO / EOT / inspection request / punch list / daily report / request / Baseline / plans and reports;
  counts `get_documents`, rows `site_app.get_pm_document_rows`; new kinds go in `DOCUMENT_LISTS` and `TABS`).
- Create/edit/view VO, EOT, inspection request, punch list in the app: `views/project_docs/` (`PROJECT_KINDS` in `kinds.js` must match `KINDS` in `consbiz/project_docs.py`).
  VO/EOT live in `pm` (`pm-doc`, `pm-doc-form`); inspection request / punch list in `work` (`site-doc`, `site-form`).
  Cancel/amend uses desk. VO is editable in the app only by users who can see cost budget.
- Project info (`/conserp/pm/pm-info`, `views/pm/PmInfo.vue`): `consbiz.project_info` reads/saves by permissions of Project, CM and the project's main warehouse.
  Money uses `show_values` (same rule as overview). `contract_days` counts contract days including the first day.
  Signature fields and contractor representative are on CM; document titles are stored in `File.custom_project_document_title` of Project attachments.
- Site address uses the same Warehouse as the PO (`warehouse_delivery.py`): `address_line_1` = address, `address_line_2` = sub-district,
  `city` = district, `state` = province, `pin` = postcode, `custom_map` = coordinates/map.
- Finance (menu in `pm`, shown by `boot.can.finance` via the menu's `when` in sections.js, `views/finance/Finance.vue`): tabs Cash Flow / cost / Earned Value
  (`/conserp/pm/finance/<tab>`; old `/conserp/finance` redirects). Data `finance.get_finance` via `site_app.get_project_finance`,
  only for users who can see the cost budget (`site_app.can_view_finance` = CM permlevel 1).
- The `pm` summary is `lazy`: loaded only when the section opens.

- New phone look (2026-12-25, `site_app/mobile/Pm*.vue`): `plan` = the Gantt with a task-name column (user's choice 2026-12-25), the task list per top-level group (`site_app.get_plan`) is `/conserp/pm/plan/list`, icon top right. `PmDocs.vue`, `Lookahead.vue` and the
  resource tables render phone parts with one `m` object or `PmStuff.vue` rows on `lab_on`. Finance, project info and the resource Gantt/monthly tables keep the old layout with CSS only.
  `tab.phone_last` moves a menu into "อื่นๆ", `tab.phone_label` is a short name for the bottom bar (both only in the new look).

## Resources section (`resources`, anyone with site access)

- `views/resources/Resources.vue`: to order / material totals / people-machines / Gantt / monthly. Each menu is a view of one page sharing the planner (`resource_board.js`).
- Display parts `pm/planner/ResourcePane.vue`, `MaterialOrders.vue`, `MaterialSupply.vue`, `ResourcePeople.vue`, `ResourceBoard.vue`, `ResourceMonthly.vue`, `resource_rows.js`
  (plan page views use the same; time axis `planner/time_axis.js`). API `site_app.get_resource_board` sends no values/weights.
- Ticking "ขอซื้อ" needs create permission on Material Request and opens a new MR form (`buy-form` source `plan`, `site_docs.plan_request`), not saved until the user saves.
  Own purchase and employer supplied mixed = one MR at a time.

## Overview and documents layout (`work`, `pm`)

- `WorkHome.vue` "ภาพรวม": same cards as Self Service; columns by space 1 / 2 from 640px / 3 from 1080px; labels and numbers coloured by meaning.
  Late tasks 5 rows per page, categories 6; long lists use `PagedList`. UI term "แผนสัญญา" is the main S-curve comparison.
- Report calendar day cells are at most 76px high (short screens shrink them to fit).
- Finance sits in the plan section. Plan documents show one kind per tab. The print tab has the preview on the left and Properties on the right.
- The plan ⋯ menu opens the desk in a new tab.
