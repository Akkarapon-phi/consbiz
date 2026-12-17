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
- Pages: `Labour.vue` (click a name = pay totals + other deductions `set_deduction`; print = Print Format `Labour Timesheet`, A4 landscape = timesheet + signature for payment), `Advances.vue`.
- `save_sheet` sends only changed cells and locks the Project before finding/creating the sheet.
- Daily Report button "ดึงจำนวนจากลงเวลาคนงาน" (`labour_on`).
- Social security (`social_security.py` + table `Social Security Rate`; narrower range wins = temporary rate cut; rate by work month).
  Monthly cap is cumulative across sheets (this period = due up to this period − due up to previous). Minimum base only on the sheet closing the month. Round baht half up.
  HR's SSO formula is generated from the same table (`hr_setup.sso_formula`).
