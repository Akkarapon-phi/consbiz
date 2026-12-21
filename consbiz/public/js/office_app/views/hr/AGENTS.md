# HR section (`/conserp/hr`)

Office bundle section `hr`, only for HR users who can submit Attendance (2026-11-11). Backend `consbiz/hr_*.py`.
Employee self service and the approval inbox: `public/js/self_app/AGENTS.md`.

## Menu and settings

- Menu groups (2026-11-17): time (attendance `hr-attendance`, shifts `hr-shifts`) / pay (salary advances `hr-salary-advances`, payroll `hr-payroll`,
  adjustments, salaries, WHT certificates) / expenses (expense advances `hr-expense-advances`, claims `hr-claims`) / people (employees `hr-employees`, contracts, warnings `hr-warnings`).
- Section settings (System Manager only, 2026-12-16) = ⋯ of the list header → dialog "ตั้งค่าระบบบุคคล" (`SettingsDialog` + `module_topics`, also on `/conserp/settings/hr`, first topic = `groups[open group].settings`).
  Topics `hr-time` / `hr-pay` / `hr-expense` / `hr-people` (`settings/HrSettings.vue`: values from `hr_setup.PARAMS`, one row each like Frappe settings,
  + readiness checks `hr_setup.MODULES`). Old URL `hr-setup/<module>` opens this dialog.
- HR setup checks (`hr_setup.py` `CHECKS`/`FIXES`, `HrSetup.vue`): company holidays, accounts, deductions, Payroll Settings, salary by working days,
  social security `SSO_FORMULA` = 5% of (base x payment_days/total_working_days + OT), base 1,650-17,500, progressive tax slabs, Payroll Period,
  leave policies/periods/quotas `STATUTORY_LEAVES` (sick 30, personal 3, annual 6; sick/personal not prorated by joining month `FULL_YEAR_LEAVES`), Roles.
  Auto-fix = System Manager, re-runnable. Items needing an account choice link to desk. Run after every production deploy (these settings are data, not code).
- Social security formula is built from the same table as labour (`hr_setup.sso_formula`); setup checks warn when the rate changes.

## Attendance summary (`hr_attendance.py`, `HrAttendance.vue`)

- Monthly: rows = company employees (project filter available; without a filter grouped by project, `groups`), columns = days.
- Day status (`employee_days`): existing Attendance always wins > holiday (Holiday List) > weekly day off
  (Weekly Day Off; weeks without booking = the Saturday/Sunday without check-ins, Sunday first) > hours
  (`work_hours` = check-in/out inside the shift, minus break). ≥ 4 h = present (no half-day for lateness: Labour Protection Act s.76);
  < 4 h = needs review; no check-ins = absent (2026-11-11).
- Late = after shift start + grace (default shift: after 08:05), counted in minutes from shift start (08:10 = 10 min); early exit = minutes before shift end, no grace;
  after shift end is not OT (no policy yet). Written to `late_entry` / `early_exit` of Attendance.
- Full pay always; late/early minutes are for discipline. For excessive lateness HR clicks "ไม่จ่ายเวลาที่ไม่ได้ทำงาน" per month
  (`set_unpaid_time`, No Work No Pay) = Additional Salary (component `Company.custom_unpaid_time_component`),
  amount = total minutes x salary ÷ 30 ÷ 8 ÷ 60, one per month, cancellable until the slip is issued.
- Remaining = waits for HR (pending confirmations, leave awaiting approval, in-only/out-only, a whole month without check-ins suggests present). No OT yet.
- Open drafts of Attendance Request make that day "รอตัดสิน" (`open_requests` in `hr_attendance.load_period`).
- Mobile: one card per person; tap = that person's month calendar + days to decide (desktop: click the name for the same panel). Month/year picker = `DateInput picker="month"`.
- Decide (`decide_days`, several days of one person) = create Attendance immediately (half day = Half Day + half_day_status Absent).
  Changing = cancel the old one and create new. Leave days are changed on the leave application. Periods with issued slips cannot change.
- Tick "ไม่หักเงิน (ตักเตือน)" separate from status (absent/half day, `WAIVABLE`): saved as Present so pay is full; real status in `Attendance.custom_waived_status`.
  Counted separately (`totals.waived`) for discipline. If frequent, HR clicks "หักเงินวันที่ยกเว้นไว้" (`charge_waived` = save as the real status) before confirming slips.
- "บันทึกการเข้างาน" (`close_period`) = create Attendance for present/absent days up to yesterday; requires no pending days; links `Employee Checkin.attendance` of that day.
- Forgotten check-out not reported/confirmed: no automatic Attendance; HR decides here. Overnight shifts not supported.
- Weekly day off is read from `Weekly Day Off` directly (not via Holiday List).
- Approvals on HR pages: advances page (pending advances) and the day panel of the attendance summary (check-ins to confirm / Open leave).

## Shifts (2026-11-17)

- Lateness/hours follow the day's shift: `hr_attendance.shift_of` = Shift Assignment covering the day > `Employee.default_shift` > `Company.custom_default_shift` > `DEFAULT_SHIFT`
  (08:00-17:00, break 12-13, grace 5).
- Shift Type: break = `custom_break_start/end` (unset = no break deduction), grace = `late_entry_grace_period`, half day = shift hours ÷ 2.
  Overnight shifts not supported (cannot be saved; old overnight ones use DEFAULT_SHIFT).
- Shift page (`hr_shifts.py`, `HrShifts.vue`): weekly shift table (status from `employee_days`, same as attendance).
  Assign a shift for a range `assign_shift` (overlapping existing: starts before = trim end_date; starts inside = Inactive + create the part beyond the range),
  default shift `set_default_shift`, shift types `save_shift_type`, all check-in locations (`CheckinLocation in_place` edits shared locations, HR only).
- Shift Request not done: HRMS only lets department/employee approvers approve; must be designed together with Self Service.

## Payroll (`hr_payroll.py`, `HrPayroll.vue`, `boot.can.payroll`)

- Payroll is based on Attendance (patch `set_payroll_based_on_attendance`; days without records count as present, `consider_unmarked_attendance_as` = Present).
- Monthly only, one period (Payroll Entry) per company per month.
- Holidays = HRMS v16 Holiday List Assignment (employee's > company's; otherwise `Employee.holiday_list`). The company must have one or slips cannot be created.
  The company Holiday List holds public holidays only, never weekly days off (those come from Weekly Day Off; otherwise 2 days off).
- Steps: check attendance (pending days + past days without Attendance must be 0 for employees in the period) → create slips
  (Payroll Entry Submit, HRMS creates draft slips) → review/recalculate → confirm slips (`submit_slips` re-checks attendance and recalculates first;
  HRMS posts accrued payroll). A period can be cancelled only before confirmation.
- Slip = standard Print Format `Salary Slip TH` (`consbiz/consbiz/print_format/salary_slip_th/`, default via Property Setter), A4 single page flowing with content.
  Logo embedded via jinja `image_data_uri` (private file). YTD income = sum of year_to_date of earning rows (slip year_to_date is net).
  The old Print Designer "Salary Slip" is retired.
- Bank Entry for paying salaries belongs to accounting (desk for now). Set `salary_slip_based_on_timesheet` = 0 manually (empty = HRMS can't find the structure).
- Adjustments (`hr-adjustments`, `hr_salary.py`) = Additional Salary, period = last day of month. System-computed components are not allowed
  (`managed_components`: formulas in the structure, SAL/SSF/WHT/SAD/UNP, company components).
- Salaries (`hr-salaries`) = a new Salary Structure Assignment per change (history kept); tax slab from the latest assignment of the structure.

## Advances on behalf (`hr_advances.py`, `HrAdvances.vue`)

- One `HrAdvances.vue` for several pages (`MODES` by page name); `hr-advances` = all (old URL).
- Advances/clearances of the whole company grouped by stage (`stage_of`) + record on behalf of employees without phones (2026-11-18):
  "บันทึกแทน" → pick employee → type by page / clear an open advance. Same form as Self Service (`shared/components/AdvanceForms.vue`).
  `self_advance` APIs accept `employee` (`employee_for`: passing one requires HR `hr_attendance.can_manage`). Rules/limits/approvers as if the employee asked.
  Writes Comment "... บันทึกแทนพนักงาน" + notifies the employee (`on_behalf`).

## Employees and documents

- Employees (`hr_people.py`, `HrEmployees.vue` DataTable + preview panel ≥1180 (click row = preview, click again = full page), `HrEmployee.vue` full page `hr-employee/<id>`,
  content `EmployeePanel.vue`): main info, this month's time, leave balance, salary (only `hr_payroll.can_manage`),
  linked documents (`LINKS`, only readable kinds; with an app page = hr-doc, else desk). Editing info = master data section.
- Documents (2026-11-15): API `consbiz/hr_docs.py`, list via KindList (`office_app/views/hr/kinds.js`), page `HrDocPage.vue` (`hr-doc/<kind>/<name>`, kind = list page, highlighted via `kind_pages`).
  Menu by DocType permission (`boot.hr_docs`) and HR section access. Defaults: contracts = System Manager, WHT = Accounts; set in settings.
- Warnings = DocType `Employee Warning` (`WRN-.YY.-.####`, Submit = issue letter, after submit only acknowledged/refused to sign editable).
  Page = HrDocPage (`is_warning`). Print Format `Employee Warning` (shows past warnings + 3 signature boxes).
- Employment contract (`hr-contracts` = Employment Contract): probation end = start + days - 1 (filled, editable). After submit only probation result is editable
  (`probation` allow on submit, `after` in KINDS). Menu count = probation ended but not evaluated (`get_summary`, merged in `hr_attendance.get_summary`).
- WHT certificate for employees (`hr-wht` = WHT Employee): picking an employee fills name/ID/address; tax = base x rate (server). Print Designer PDF uses chrome (`pdfs`).

## HTML employment contracts (2026-11-18)

- Template = DocType `Employment Contract Template` (HR settings > contract templates `settings/ContractTemplates.vue`; one default per company, empty company = all;
  initial template from patch `seed_employment_contract_template` + install.py). Contracts copy the content into `Employment Contract.terms`, then edit per person
  (tab "เนื้อหาสัญญา" of HrDocPage).
- Variables `{{ key }}` are replaced by `consbiz/contract_terms.py` (`VARIABLES`; not Jinja; always escaped; empty = dotted line; unknown = cannot save).
  One `render_contract` for the standard Print Format `Employment Contract TH` (jinja method) and live preview
  (`preview` → `shared/components/contract/ContractPreview.vue`, sandboxed iframe without scripts; ≥1180 right column, smaller = ⋯ menu).
  Contracts without content print with the old Print Designer `Employment Contract`.
- Page layout (`layout` JSON of the template, copied to the contract, `LAYOUT`/`layout_of`): fonts `FONTS` (Sarabun in `public/fonts/sarabun/`, Noto Sans Thai)
  embedded as data URIs in the PDF (Frappe's Chrome PDF here doesn't load @font-face from URLs); preview uses URLs.
  Margins = `.print-format { margin-* }` rule. Indents `INDENTS` (default first-line indent, Thai document style; indent buttons = ql-indent-N).
  Letterhead (`letterhead`: logo, name, address, tax id, phone, email of Company; per template the items `HEAD_ITEMS` can be unticked and the logo
  placed left or centred `head_align` (2026-12-19); overrides per template: `head_logo_file` (public `/files/` only, uploaded with `upload(..., { is_public: true })`;
  private URLs are dropped so a template cannot embed someone else's file), `head_name`, `head_lines` (typed lines replace the company detail lines);
  template preview without company uses the user's default company). Body text `text_align` left / justify (paragraphs with their own ql-align keep it); footer (`footer_sign`: employee on every page + employer/witness on the last page only).
- Pagination (2026-11-18): `shared/components/contract/paginate.js` (`ec_paginate`), one file for preview (ContractPreview imports it) and PDF
  (`PAGINATE_SCRIPT` embedded, runs on load before Chrome prints, one sheet per page, page margin 0). Not Frappe #header-html/#footer-html
  (footer must be the same height on every page + Frappe adds 17 mm padding from head).
  Fonts must be ready before paginating: `SYNC_FONTS` creates FontFace from data URIs (synchronous).
  Cancel Frappe print rules that change text flow when printing (`p { orphans/widows: 3 }`, `.print-format p { margin: 0 1px }`).
  paginate.js must be ES5 with no imports (embedded in the PDF by stripping `export`).
- Frappe fills the user's default company into new documents' Company link; templates for all companies must be reset to None.
- Contract kinds (2026-12-19): `contract_terms.kinds()` = `employment` (here) + `subcontract` (`subcontract_terms.KIND`, see `views/subcontract/AGENTS.md`).
  Each kind has its own doctype/template DocType, variables, `blocks` (variables that render a whole table and must sit alone in a paragraph),
  context, parties/signers and `every_page` footer (`right` = employee only, `both` = both parties). Every API takes `kind` (default `employment`).
  `ContractTemplates.vue` takes prop `kind`. New contract kinds go into `kinds()`; never copy the engine.
- Editor (2026-12-19) = `shared/components/contract/TermsEditor.vue` shared by every kind: A4 "paper" (template font/size/margins/indents from `layout`,
  scaled to fit), variables as chips (`contenteditable=false`, saved back as `{{ key }}` via RichEditor `to_view`/`from_view`), table blocks as locked boxes,
  "แสดงค่าจริง" fills chips with real values (`preview_values`). Red lines = real page breaks when the parent passes `preview` (same data as ContractPreview):
  `page_breaks.js` loads `contract_terms.preview` in a hidden iframe, runs `ec_paginate(doc, { measure })` (same column flow as the PDF) and returns
  `{ index, offset }` per new page = child index of `.ec-body` + px into that block; the editor draws them as backgrounds of its area
  (editor children must stay 1:1 with `.ec-body` children). Without `preview` the line is approximate.
  Sarabun for the editor is injected at runtime (`ensure_fonts`, family "EC Sarabun"): `/assets` URLs in style.css break esbuild.

## HR layout

- Work-day summary is grouped by project. Labour timesheets use 28px cells split by team; with more than five teams use a team picker.
- Employment contracts preview as real pages with letterhead/footer and Thai paragraph style; colours and paper size follow the print file.
