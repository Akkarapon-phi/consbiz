# Daily workers (labour)

Office section `labour` (`/conserp/labour`, project admin group; formerly site section `admin`, `/conserp/admin` redirects; moved 2026-11-16 so switching with saraban/subcontract doesn't reload).
Pages here wrapped in `needs_project`. Started 2026-11-13, separate from HRMS. Backend `consbiz/labour.py`, `consbiz/social_security.py`.

- `Daily Worker` (register): wage history in `rates` (each day uses that day's rate); paid via Company or Subcontractor (= Supplier).
  Edited in the app (`WorkerSheet.vue`, `get_worker` / `save_worker`: new wage = new history row; bank account + paid via someone else's account `account_holder*`).
  Register list `Workers.vue`.
- Teams (`Daily Worker.team`; empty + via subcontractor = subcontractor name, `labour.team_of`) group the timesheet page: collapsible team header rows,
  a team row cell = fill the whole team, team filter tabs (red dot = team with no hours on the selected day; over 5 teams = tabs all/selected + searchable team picker,
  because tabs overflow), collapse/expand all, paste from Excel, move several people to a team in the register (`set_team`).
- `Labour Timesheet`: one per project per period (`period_of`: rules in `Labour Settings.pay_cycles` by effective date (half-month cut on day N / weekly / monthly);
  unset = 1-15 / 16-end of month; trimmed to not overlap the project's previous/next sheet, so it always continues from the previous end date;
  draft period adjustable via `set_period` (click the period label on the timesheet page, 2026-11-23)).
  Rows `days` = actual hours, one person per day (over 8 = OT). Whole-day holidays in table `holidays`.
- Pay by hours (6 h = 6/8 day); holiday x 2; OT ÷ 8 x 1.5 (holiday x 3) or flat OT (`ot_flat`). Table `pay` recomputed every time (only "other deductions" is editable).
- Submit = approve + post per `Labour Settings` (one per company, set in the app: labour section ⋯ > settings > labour accounts `settings/LabourSettings.vue`,
  editable by Accounts Manager; no matching account = button to create a new account/Item, `suggest_account` proposes name, parent group, next number):
  paid by company = Journal Entry linked to Project; via subcontractor = draft Purchase Invoice to the subcontractor (WHT via `deductions.calculate`).
  Cancel = cancel JE / delete draft PI.
- Accrual/advance accounts must not be Payable/Receivable (JE would require a party). erpnext_thailand requires a company row in Thai Tax Settings before JE (settings page has a checklist).
- Advances `Labour Advance` (only company-paid workers; Submit = pay via JE). Timesheets deduct open advances (oldest first, up to pay after social security/other deductions)
  into `advances`; outstanding/status recomputed (`update_deduction`).
- Advance flow (2026-12-19, Codex design `request → review → pay`): `request_advance` (site staff for a worker, always `approval_status` Pending, no draft, no account)
  → `review_advance` (role `Projects Manager` with an Active Employee: `custom_project` set = that project only (company not compared), empty = projects of the employee's company;
  permission only, requesters may approve their own request (user 2026-12-19); reject needs reason).
  The request names one `approver` (form select from `approvers_of(project)` = everyone who can review, last choice remembered locally); only that user is notified,
  anyone else with the right may still approve (inbox lists Pending for all reviewers)
  Review on behalf (2026-12-19, `Advances.vue` only, not `ApprovalSheet`): a reviewer picks "พิจารณาในชื่อ" (`get_advance.behalf_options` = other reviewers)
  + `sign_mode`: `Paper` = the person signed the paper original (print: their name, no signature image, note "ลงนามในเอกสารฉบับจริงแล้ว") /
  `Proxy` = signed with the entering user's own `Signature` (required; print: their signature + name + "ลงนามแทน <owner>").
  `reviewed_by` = the owner, `review_entered_by` = who pressed, `review_mode`; the owner is notified; inbox "reviewed" includes entries made on behalf.
  → `pay_advance` (anyone with Submit permission on Labour Advance, set on the permission settings page; requester/reviewer may pay (user 2026-12-19);
  `payers_of` = users of roles with submit; account + actual date = Submit + JE). No attachments on requests (user 2026-12-19: no bulk file storage yet;
  old attachments still open in the detail). `withdraw_advance` = requester withdraws Pending /
  payer returns Approved with reason. Sent requests are never deleted; only legacy drafts (empty `approval_status`) can be.
  Limit `advance_limit` = open-period draft timesheet gross − SSO − other deductions − all outstanding − Pending/Approved unpaid of the worker.
  It is a warning, not a cap (changed 2026-12-19 at the user's request): over-limit / zero-limit requests can be sent (form + confirm warn),
  approving over the limit requires a reason (`review_advance`, also enforced in `ApprovalSheet` / `Advances.vue`), pay does not recheck.
  `request_limit` / `review_limit` keep the value; `get_advance` returns `over_request` / `over_review`. `LimitBreakdown` `mode` = request / review / view. Flow fields are written only with `flags.flow` (`LabourAdvance.guard_flow`); direct Submit is refused.
  Approval inbox module `labour`, kind `labour_advance` (`approvals.py` ↔ `shared/approvals/kinds.js`, `LimitBreakdown.vue` shared with the page).
  Old paid advances show "ก่อนเริ่มระบบอนุมัติ". Legacy drafts (empty `approval_status`): detail shows creator/date/remark; "ส่งเข้าขั้นตอนอนุมัติ" opens the request form
  prefilled and `request_advance(replace=<name>)` converts the same document in place (write permission, no delete needed), or delete.
  Print = Print Format `Labour Advance` (A4 portrait, paginate.js, `HTML_FORMATS`; look by Codex Astra 2026-12-19). One fixed layout for every status
  (user: printed once at request, approval happens in the system): request details, limit at request, Codex over-limit box (at request / at approval + approver reason),
  footer chosen by the user: receipt + consent with worker signature, then ผู้ตรวจสอบ (= requested_by) / ผู้อนุมัติ (approved only) / ผู้จ่ายเงิน (paid only),
  filled with `Signature` image + name + date when done in the system; blanks are solid lines, never dotted. No status stamps / timelines on paper.
  The detail sheet in `Advances.vue` (not the paper) follows Codex's full layout: worker + amount, bank/needed date, reason, review timeline with limits,
  over-limit box, payment, repayment from wages (`get_advance` sends `daily_rate`, `bank_text`, `account_holder`).
  print button = first button of the detail sheet footer (full width when no other action) via `DocPrint` (`get_advance.print_html`; other formats → `get_print_url(name, "Labour Advance")`).
  `timesheet_of` returns a document, not a name.
- Period list `labour-periods` (2026-12-18) = KindList (`labour/kinds.js`, `labour.get_list`), all projects when none selected; draft of a period not yet ended = "กำลังลง", ended = "รออนุมัติ".
  Page `labour` with no project shows this list (third arg of `needs_project`) instead of the picker; clicking a row selects its project (`kind.project_of` → `choose_project`) and opens that period.
  Section `home` stays `labour`: never make it depend on `state.project` (the router parses the URL before the remembered project is restored).
- Pages: `Labour.vue` (click a name = pay totals + other deductions `set_deduction`; print = Print Format `Labour Timesheet`, A4 landscape = timesheet + signature for payment), `Advances.vue`.
- Print (2026-12-19) = HTML preview via `DocPrint` (`landscape`), not PdfViewer: the format paginates with paginate.js (`data-page="297 210"`, `.ec-sheet` resized),
  is in `print_settings.HTML_FORMATS` + `LANDSCAPE_FORMATS`, PDF share/download = `site_docs.html_format_pdf` (297x210). `get_sheet` returns `print_html`.
- Grid cells (2026-12-19): state colours (holiday/changed/bad/team) fill the whole `td`; the `input` is transparent and absolutely fills the cell;
  focus/bad ring = `td` outline over the grid lines. Every cell has the same right+bottom border. Grid sits in `ListCard` joined to `ListHead`.
- `Daily Worker.nickname` (2026-12-19): shown in grid sub-line, searchable, printed on the second line "(ชื่อเล่น) · ตำแหน่ง"; print has column บัญชีรับเงิน
  (account no. grouped by `utils.bank_account_text`: 10 digits xxx-x-xxxxx-x, 12 digits xxxx-xxxx-xxxx, else as typed; bank; holder when paid to someone else).
- Grid shows deduction columns หักเบิก / ประกันสังคม / หักอื่นๆ (`DEDUCTIONS`) between ค่าแรง and สุทธิ. No "เติม 8 ชม." button (removed 2026-12-19: fills without checking each person).
- Period list uses `table_pair` (status under doc no., columns คนงาน = pay rows count, ประกันสังคม = `total_sso`); `get_list` uses `row_social.get_list` for comments/likes.
- `save_sheet` sends only changed cells and locks the Project before finding/creating the sheet.
- Daily Report button "ดึงจำนวนจากลงเวลาคนงาน" (`labour_on`).
- Social security (`social_security.py` + table `Social Security Rate`; narrower range wins = temporary rate cut; rate by work month).
  Monthly cap is cumulative across sheets (this period = due up to this period − due up to previous). Minimum base only on the sheet closing the month. Round baht half up.
  HR's SSO formula is generated from the same table (`hr_setup.sso_formula`).
