# Self Service (`/conserp/self`) and approval inbox (`/conserp/approve`)

Bundle `public/js/self_app/`, www `self.html`, section `self` in `_SELF_SECTIONS` of hooks.py. The approval inbox moved to the main bundle on 2026-12-25 (below).
APIs `consbiz/self_service.py`, `self_home.py`, `self_advance.py`, `approvals.py`. HR-side pages: `office_app/views/hr/AGENTS.md`.

## Staff app (`/staff`, 2026-12-25)

- A second PWA (own icon, manifest `site_app/staff.webmanifest`, scope `/staff`, login `/staff/login`) with the same www page (`self.html`), bundle and views as `/conserp/self`.
  `shared/staff.js` (`STAFF`, `BASE`, `LOGIN_URL`) tells them apart by URL. `/conserp/self` stays for people who work in ConsERP (links, shortcuts, old notifications).
- Installing (2026-12-25): `/staff/install` (`www/staff_install.html`, no login, shareable by LINE) installs it as its own app: browsers install the app of the page that is open,
  so ConsERP only links there (avatar menu "ติดตั้งแอพพนักงาน" + `InstallCard` on `/conserp/self`). Both apps share localStorage: keep install keys separate.
- In `/staff`: phones always use the new look (no switch), no ☰, no link to desk. It is for check-in, leave and money only: no assigned tasks and no "to do" list on its home (user decision 2026-12-25). Tasks and approvals live in ConsERP.
- New phone look (`self_app/mobile/`, agreed "A" 2026-12-25), also in `/conserp/self` when the switch is on: `StaffHome` (check-in card, 4 shortcuts, week dots),
  `StaffCalendar`, `StaffRequests`, `StaffMe`, `StaffClock` (live camera in a circle, one button takes the photo and checks in). Bottom bar = home / calendar / requests / me;
  leave and advances sit under requests, pay and shift booking under me (`PARENT_TAB`). `looks.js` switches between old and new per view.
- Leave / money / pay / shift pages (one-page forms, agreed "A" 2026-12-25): `leave` = form, `leave/<name>` = `StaffDoc`; `advances` = `StaffMoney`, `advances/<type>` = `StaffAdvance`,
  `advances/reimburse` and `advances/clear/<name>` = `StaffBills` (photo first, then type + amount), `advances/advance|claim/<name>` = `StaffDoc`. `by_params` (`looks.js`) picks the page; the old views accept the same URLs.
  Past documents are listed only in `StaffRequests`; shared data in `mobile/store.js`. Pay and shift logic: `pay.js`, `dayoff.js` (used by both looks).
- Days and balance before sending come from `self_service.leave_preview` (balance for the chosen dates, same rule as HRMS `validate_balance_leaves`), never from today's balance.
- `tab.menu_only` = `when` only hides the menu item; the page still opens by URL. Without it, `parse_path` sends direct links (notifications, reload) to the home page. While hidden it counts as a sub page (`is_tab`): no bottom menu, so forms only have their send bar.
- Frappe's esbuild has no `defineModel`: use props + emits.
- Logic lives in `attendance.js` (`use_attendance`), sheets in `views/AttendanceSheets.vue`, shared by the old `Checkin.vue` and the new pages. `light` skips the year totals (slow).
- Pay amounts are hidden until the user taps the eye (new look, when never chosen before).
- Push: each app registers its own service worker scope; `web_push.app_for` picks one app per notification (own HR documents → staff app, the rest → ConsERP; no device there = the other one).
- In `:disabled="..."` never let the expression end as an empty string (`problem && ...`): Vue treats `""` as disabled. This kept "ยืนยันลงเวลา" disabled inside the area.

## Security model

- Every API finds the employee from `Employee.user_id` = logged-in user. Never accept an employee id from outside
  (writes use ignore_permissions after the owner check). No linked Employee = section hidden.
- `configure({ no_project: true })`: AppShell neither loads nor shows projects (employees may not read Project).
- Daily workers are not in Self Service (they belong to the labour section).

## Menu (2026-11-17)

- Overview (view `checkin`, old name) / leave / shift booking (`dayoff`) / advances / pay (`pay`, old URL `slips` still works).
- Shortcuts open forms directly via param `action` (`leave/new`, `advances/<Salary Advance|Expense Advance|reimburse>`).

## Overview (`views/Checkin.vue`, `self_home.get_home` / `get_month`)

- Greeting + check-in, month numbers present/leave/absent/late + year (`year_totals`), to-dos (`suggestions`: forgot check-out, absent days still reportable,
  overdue expense advance, next week not booked, leave expiring in 60 days, no check-in location), month calendar, my pending items (`my_pending`), shortcuts.
- The calendar uses statuses from `hr_attendance.build`, the same as the HR attendance summary (never compute statuses separately).
  Cards/layout = `.ss-work-*` of the work overview + `.ss-self-*` in style.css.

## Check-in (`Employee Checkin`)

- Requires a live selfie (`shared/components/LiveCamera.vue`, getUserMedia, no file picker; 480px JPEG 0.6 sent as a data URL in the same request; private file)
  + being inside the radius of the `Shift Location` (radius 0 = not set, cannot check in):
  `Employee.custom_checkin_location`, else `Project.custom_checkin_location` of the assigned project (`Employee.custom_project`). No repeat within 60 seconds.
- Employees cannot create/edit Checkins outside the app (doc_events `guard_checkin`; HR/Administrator can). App fields on Checkin are permlevel 1 (Employee read only).
- Selfies are viewed via `self_service.selfie` (owner + HR). Daily scheduler `purge_selfies` deletes only the file once a submitted Salary Slip covering that day
  has posting_date older than 90 days, unless HR ticked `custom_keep_evidence` (2026-11-11). Time/coordinates are kept.
- Needs confirmation (2026-11-11): outside the radius, or GPS accuracy worse than `ACCURACY_LIMIT` (100 m) = allowed with a reason;
  forgot check-out = report back up to `MISSING_OUT_DAYS` (7) days (`request_checkout`, no GPS/photo).
  Both = `custom_approval_status` Pending + `skip_auto_attendance` (HRMS ignores until confirmed).
- Approver for leave + check-ins = Role `Leave Approver` (`APPROVER_ROLE`; not Reports To / employee `leave_approver`, 2026-11-11).
  Approvers assigned to a project (`Employee.custom_project`) see only employees of that project; unassigned = everyone (`scope_employees` / `can_approve_employee`); HR sees all.
  Notifications go to everyone in scope (`approvers_of`). Checkin `custom_approver` is no longer used.
  Rejecting needs a reason; you cannot confirm your own; both approver and owner are notified via Notification Log.

## Attendance request (no check-in)

- = HRMS `Attendance Request` (`On Duty` at work/off-site, `Work From Home`), back-dated up to `ATTENDANCE_REQUEST_DAYS` (7) to today.
  Not for days with issued slips or with Attendance other than absent.
- Approver = Leave Approver in project scope (like leave). Approve = Submit (HRMS creates Attendance).
  Reject = stays draft with `custom_approval_status` Rejected + `custom_review_note`. A new request over the same range must delete one's own rejected request first (HRMS forbids overlaps).

## Leave and payslips

- Leave = `Leave Application` status Open (`leave_approver` = first approver in scope as placeholder; replaced by the actual approver on approval).
  Withdraw only Open drafts.
- Slips = submitted Salary Slips; PDF via `slip_pdf` (bypasses print permission after owner check).
- Pay page (`Pay.vue`, `self_home.get_pay`): current/previous pay + upcoming change (Salary Structure Assignment with future from_date),
  YTD income/net/social security (deduction `SSF`) + slips. Eye button hides numbers (remembered locally).

## Weekly day off / "จองกะ" (2026-11-11, named 2026-11-17)

- DocType `Weekly Day Off` (name `WDO-<employee>-<Monday>`, one per person per week). Off on Saturday or Sunday.
- Screen "จองกะ": pick the Saturday or Sunday you work; the other is the day off (work Saturday = day_off Sunday). Same rules/data, not a full shift system.
- No quota (removed 2026-12-26). A request is `Pending` until the supervisor approves, but the requested day already counts (`hr_attendance` ignores the status), so nobody turns absent because an approval was forgotten.
- `requested_on` = when the employee pressed (shown to the supervisor, first request on top; changing the day = new time). `requested_day` keeps the asked day when the supervisor changes it.
- Approval (`consbiz/day_off.py`, inbox kind `dayoff`): one card = one team (current `Employee.custom_project`) + one week; approve all at once, may change days, no reject.
  The client sends the day it saw (`was`); if someone changed meanwhile nothing is saved. Approvers = same as leave. They get a notification only for the team's first waiting request.
- Bookable: this week + `DAY_OFF_WEEKS` weeks, until that day off. Approved = change (pending again) but no cancel. HR can edit in the system anytime (= approved).
- Not tied to Holiday List: `hr_attendance.py` reads Weekly Day Off itself.

## Advances and expenses (`self_advance.py`, page `advances`, 2026-11-11)

- `Employee Advance.custom_advance_type` = Salary Advance ("เบิกเงินเดือนล่วงหน้า") / Expense Advance ("เบิกทดรองจ่าย").
- User-facing terms (2026-11-17, accounting usage): "ทดรองจ่าย" = receive money first then clear (Expense Advance);
  "สำรองจ่าย" = pay yourself first then reclaim (Expense Claim without advance). Never call Expense Advance "เงินสำรองจ่าย".
- Approver = Role `Expense Approver` (not Reports To). Approve in app = Submit; reject = stays draft + reason; no self-approval.
  Payment/refund are done by accounting with Payment Entry on desk.
- Salary advance limit = `Company.custom_salary_advance_limit_percent` (50%) of base in the Salary Structure Assignment, including advances not fully repaid.
  Over the limit = also Role `Executive Approver` (fixtures `role.json`) (`Pending Executive`).
  `guard_advance_submit` (before_submit) enforces the same rules on desk Submit.
- Repayment 1-6 instalments chosen by the approver (`review_advance(installments)`; the requester doesn't choose, 2026-11-17; the executive can change it).
  Payment Entry on_submit creates Additional Salary (`Company.custom_salary_advance_component`) one per month; first = month paid (slip already issued = next month).
- Expense advance: once paid, `custom_clear_due_date` = pay date + `Company.custom_expense_clear_days` (15). Cleared with an Expense Claim allocating the advance
  (HRMS `get_expense_claim_advances`). Overdue = remind the employee every 3 days (no automatic deduction).
- Reimbursement ("เบิกสำรองจ่าย", formerly "เบิกค่าใช้จ่ายคืน") = Expense Claim without advance. Every row needs a receipt photo
  (`Expense Claim Detail.custom_receipt`, viewed via `self_advance.receipt`). The company needs a Default Expense Claim Payable Account.
- The employee advance account must be Receivable (HRMS finds paid amounts from Advance Payment Ledger Entry by account type).

## Approval inbox (`/conserp/approve`, `approvals.py`, `shared/approvals/`, 2026-11-11, redesigned 2026-12-25)

- Lives in the main bundle (`site_app.bundle.js`, section/routes in `shared/approvals/section.js`) so Home ↔ inbox ↔ document never reloads the page.
  It still belongs to the "พนักงาน" group (`MODULE_META.self`, `section_apps.approve = "self"`). `self_service.boot_data` leaves it out of `sections`: Self Service only links to it.
- Stays a tab in ConsERP, not a separate app (user, 2026-12-25). No tabs per document kind and no module menus: the user found them too many. Kinds are piles, oldest waiting first.
- `ApproveInbox.vue` picks the layout: `ApproveWide.vue` (≥768: piles left, whole document right, arrow keys, next one opens by itself), `mobile/ApproveMobile.vue` (new look: summary card + piles) →
  `mobile/ApproveFlow.vue` (`approve-pile/<kind|all>`, one document at a time, skip = to the end), `ApproveList.vue` (old phone look). `approve-done` = reviewed in the last 31 days.
- Shared parts: `inbox.js` (data kept across pages, piles, details cache, flow state), `review.js` (`use_review`: all approve/reject calls, confirm before every approval, 0.7 s guard so a double tap never hits the next one),
  `ReviewBody.vue` (details), `ReviewBar.vue` (buttons + reason), `ApprovalSheet.vue` (body + bar in a sheet, used by the HR pages too).
- `approvals.MODULES` / `KINDS` must match `shared/approvals/kinds.js`. New kind = both + rows in `get_inbox` / `get_history` / `get_summary`; kinds with `open` also need a builder in `consbiz/approval_detail.py`.
- Kinds: leave (`review_leave`) / check-in (`self_service.review_checkin`) / attendance request (`self_home.review_attendance_request`) / advances + clearances (`self_advance.review_*`) / labour advances /
  purchase documents, subcontract claims and variations (`doc_approval`, only those sent to the user) / letters in proposed to the user (`saraban.decide`).
  Assigned tasks waiting for review are NOT here (own tab in the task app).
- Approvers are defined by Role only (leave/check-in = Leave Approver; advances/clearances = Expense Approver + Executive Approver).
  The section is visible when the user can approve at least one kind (`approve_sections`, `boot.can.approve_<kind>`). The self app group on Desktop is named "พนักงาน".
- Detail page context (`shared/components/EmployeeContext.vue`, `approvals.get_context`): leave/check-in = leave balance, leave history,
  overlapping leave in the same project, this month's attendance (approver of that person). Advances/clearances = salary, limit, outstanding repayment (`repayment_of`),
  only for expense roles/HR; site supervisors never see salaries (2026-11-11).
- HR document notifications open the approval module when permitted, otherwise the user's own Self Service page (`APP_PAGES`).
