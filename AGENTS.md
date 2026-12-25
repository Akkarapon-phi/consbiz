# ConsBiz

Frappe app for construction companies (single module `ConsBiz`) on Frappe/ERPNext v16 together with `hrms`, `erpnext_thailand`, `print_designer`.
Covers BOQ, retention, letters in/out and transmittals, construction planning + Daily Report, bar cut plans, employee WHT certificates,
employment and subcontract agreements, and the ConsERP app (`/conserp`) that wraps ERPNext/HRMS for site and office staff.

Machine-specific values (site names, paths, ports) live in `CLAUDE.local.md` (not committed).
Here `<dev-site>` = development site, `<test-site>` = separate site for running tests.

**This repo is public.** Never commit passwords, tokens, `site_config.json`, backups, real customer/employee data or cost prices.

## How these instructions are organized

- This file holds repo-wide rules only. Each subsystem has its own `AGENTS.md` next to its code (see "Subsystem docs" below).
  Read the relevant one before changing that subsystem, including when you only touch backend modules in `consbiz/*.py`,
  which sit outside those folders.
- Every folder with an `AGENTS.md` also has a `CLAUDE.md` containing only `@AGENTS.md` (Claude Code reads `CLAUDE.md`, Codex reads `AGENTS.md`).
  A folder that only points elsewhere has an `AGENTS.md` pointer plus a `CLAUDE.md` that imports the real file by relative path.
- New rule: put it in the nearest subsystem `AGENTS.md`. Only rules that apply everywhere go here. Keep this file short.
- Shared visual rules live only in `DESIGN.md` (do not create another design-rules file). Page-specific behaviour and layout go in the subsystem `AGENTS.md`.
- These files are written in English for agents. User-facing strings quoted here stay in Thai.

## Commands (run from `frappe-bench`)

```bash
bench --site <dev-site> migrate                          # after changing DocTypes, patches, fixtures, hooks
bench build --app consbiz                                # after changing files in public/
bench --site <dev-site> clear-cache                      # after build or hooks.py changes
bench --site <dev-site> export-fixtures --app consbiz    # after changing Custom Field/Property Setter/Client Script/Print Format in the web UI
bench --site <test-site> run-tests --app consbiz         # whole app
bench --site <test-site> run-tests --doctype "Daily Report"   # one DocType
pre-commit run --all-files                               # ruff + prettier (install pre-commit first)
```

- `<test-site>` must have consbiz installed and `bench --site <test-site> set-config allow_tests true`.
  Never run tests on `<dev-site>`: tests write to the database.
- Files in `app_include_js` / `app_include_css` have no version in the URL; after a build hard-reload (Ctrl+Shift+R).
- Rollback-style tests on dev: statements that do DDL (e.g. Frappe adding the `_liked_by` column the first time) commit immediately,
  so test data can be left behind. Check and delete it yourself every time.

## Never

- Never change code, DocTypes, Sidebar or Dock of frappe/erpnext/hrms/erpnext_thailand/print_designer.
  Do it through consbiz only (`hooks.py`, Custom Field, Property Setter, `doctype_js`, overrides).
  Edits to other apps on dev land in that app and are lost on update.
- Never set Module `ConsBiz` on a field created by another app (conflicts on upgrade).
- Never edit a patch already listed in `patches.txt` (patches run once per site). Write a new patch.
- Never hand-edit files in `consbiz/fixtures/`. Change in the web UI and export again.
- Never commit directly to `main`. Never change DocTypes/customizations on the production server.

## Always

- After changing DocTypes, patches or fixtures, `migrate` on `<dev-site>` must pass without errors.
- New features or logic changes need tests in the DocType's `test_<doctype>.py`, and `run-tests` must pass.
- A DocType that links to an ERPNext DocType (e.g. Project) must list it in `IGNORE_TEST_RECORD_DEPENDENCIES`,
  including links in child tables. Otherwise tests build ERPNext's whole test-record set, clash with existing data,
  and reach DocTypes of apps that are not installed (e.g. `Payment Gateway`) and fail.
  Only allowed in tests inside a DocType folder: test files outside (reports, `consbiz/test_*.py`, `consbiz/tests/`) must not set it
  (Frappe v16 raises `NotImplementedError`).
- Tests that need a BOQ use `consbiz.tests.utils.insert_boq` (BOQ always recomputes `total_amount` = qty x rate).
- Frappe v16: `frappe.copy_doc` keeps the source `docstatus`; an amended copy in tests must set `docstatus = 0`.
  No Version during tests (`ignore_version = in_test`). A `cancel` that fails has already written docstatus: roll back with a savepoint.
- Work that changes DocTypes, fixtures, Sidebar or Dock: restore the latest production backup onto a test site and migrate.
  The log must have no "Orphaned ... found" lines and no data may be lost.

## Branches and deployment

- Develop on `develop`, then open a PR `develop` → `main`. Production pulls from `main`.
- Production update: backup → `git pull` → `bench setup requirements` (when Python deps changed) → `bench --site <site> migrate`
  → `bench build --app consbiz` → `bench restart`.
- Before shipping UI, check layout with `bench build --app consbiz --production` (production build behaves differently, see `public/js/shared/AGENTS.md`).
- `apps/print_designer` on production must come from the fork `Akkarapon-phi/print_designer` (has Thai fonts).

## Getting things created in the web UI into git (dev needs `developer_mode`)

| Item | How | Resulting files |
|---|---|---|
| DocType | standard (not Is Custom), Module = `ConsBiz`, Save | `consbiz/consbiz/doctype/<name>/` |
| Custom Field, Property Setter, Client Script, Print Format (non-standard) | Module = `ConsBiz` then `export-fixtures` (filters in `fixtures` of `hooks.py`) | `consbiz/fixtures/` |
| Non-standard Report | add its name to the `Report` list in `fixtures`, then export | `consbiz/fixtures/` |
| Sidebar, Dock, Workspace | tick Standard, Module/App = ConsBiz, Save | `consbiz/consbiz/sidebar/<name>/`, `consbiz/dock/consbiz/`, `consbiz/consbiz/workspace/<name>/` |

Known traps:

- A standard DocType must not have `default_print_format`; use a Property Setter (as Customize Form does).
- A new DocType folder needs `__init__.py`.
- Standard records in the database without files in the repo are deleted by `migrate` as orphans (happened to WHT Employee, Dock, Sidebar "Docs").
- migrate skips importing a DocType file if the database `modified` is newer than the file.
- If a record's name on the server differs from the file (e.g. Dock named by hash vs `consbiz`), migrate hits a unique key.
  Write a `[pre_model_sync]` patch that deletes or renames the old one first; see `consbiz/patches/remove_hash_named_dock.py`.
- After adding a module to `modules.txt`, the first migrate skips that module's DocTypes/Pages (redis caches the old module list).
  Add a new `[pre_model_sync]` patch that calls `frappe.cache.delete_value("app_modules")` then `frappe.setup_module_map()`.
- A new site via `install-app` skips all patches, so seed patches are also called from `consbiz/install.py` (`after_install`).
  New seed patches must be added there too.

## Layout

- `consbiz/hooks.py`: `doc_events`, `doctype_js`, `fixtures`, `scheduler_events`, `jinja`, `naming_series_variables`, `website_route_rules`, `website_redirects`.
- `consbiz/api.py`: tax invoice number from Payment Entry.
- `consbiz/utils.py`: naming series variable `ABBR`, `thai_date()` (Thai Buddhist-era date for Print Formats), `thai_baht_text()` (must match JS in `utils.js`).
- `consbiz/*.py`: backend of subsystems and ConsERP APIs (see Subsystem docs for which file belongs where).
- `consbiz/consbiz/doctype/`: app DocTypes, each with `test_<name>.py`.
- `consbiz/consbiz/page/construction_gantt/`: Gantt page (named so because `construction-management` clashes with the DocType list route).
- `consbiz/consbiz/print_format/<name>/`: standard Print Formats. Edit HTML in `<name>.html`, not the HTML field on the web (Frappe reads the file first).
- `consbiz/templates/print/print_style.html`: shared Print Format CSS via `{% include %}`, classes prefixed `pf-`.
- `consbiz/consbiz/sidebar/`, `consbiz/consbiz/workspace/`, `consbiz/workspace_sidebar/`, `consbiz/dock/`, `consbiz/desktop_icon/`: desk menus and home.
- Desk home (Workspace `ConsBiz`) = Custom HTML Block `ConsBiz Home` (fixtures) calling `consbiz.render_home` in `public/js/home.js`.
  Icon list is `HOME_GROUPS`. The block is in shadow DOM: CSS goes in home.js, and icon `<symbol>`s are copied as `<svg>` manually.
  Workspace export uses `title` as file name when title differs from label: never change the ConsBiz title (you get a second Workspace).
- `consbiz/patches/` + `consbiz/patches.txt`: migrate patches. `consbiz/fixtures/`: `export-fixtures` output. `consbiz/translations/th.csv`: Thai translations.
- `consbiz/public/js/`: desk form scripts (`doctype_js`), shared helper `utils.js` (e.g. `thai_baht_text()`), Gantt Vue bundle in `construction_management/`,
  ConsERP bundles in `shared/`, `site_app/`, `office_app/`, `self_app/`, `contractor_app/`.
- `consbiz/public/css/style.css`: desk fonts and colours in numbered sections. `consbiz/public/fonts/`: Noto Sans Thai (OFL), Sarabun.
- Company switcher (`public/js/company_switcher.js`) appears in 2 places with the same avatar and menu:
  Dock: box `.dock-company` above `.dock-user`; never inside `.dock-user` (Frappe binds the whole box to the user menu).
  Sidebar: uses Frappe's `.dropdown-navbar-user`, so it hides when the Dock is Pinned and shows when Floating.

## Subsystem docs

Read the doc before touching its code. Backend modules listed are in `consbiz/` unless a path is given.

| Subsystem | Doc | Backend |
|---|---|---|
| Planning: CM, Daily Report/Request, Baseline, VO, EOT, EVM, cost, resource/material plans, BOQ | `consbiz/consbiz/doctype/construction_management/AGENTS.md` | that folder, `boq_app.py`, `project_info.py` |
| ConsERP framework: AppShell, router, bundles, PWA, permissions, settings, push, lists, layout | `consbiz/public/js/shared/AGENTS.md` | `site_app.py` (boot), `app_settings.py`, `form_actions.py`, `web_push.py` |
| Purchase/sales documents in ConsERP, approvals/signing | `consbiz/public/js/shared/docs/AGENTS.md` | `site_docs.py`, `doc_approval.py`, `doc_cancel.py`, `deductions.py`, `request_totals.py` |
| Site app sections: work, pm, resources, finance, project docs, buy | `consbiz/public/js/site_app/AGENTS.md` | `site_app.py`, `project_docs.py`, `project_info.py`, `warehouse_delivery.py` |
| Plan editor (`plan-edit`), planner print, look-ahead UI | `consbiz/public/js/site_app/views/pm/AGENTS.md` | `construction_management/print_pdf.py`, `structure.py` |
| Assigned work per project (Todo) | `consbiz/public/js/site_app/views/todo/AGENTS.md` | `project_todo.py` |
| Site stock, store, employer-supplied materials, concrete, equipment borrowing | `consbiz/public/js/site_app/views/store/AGENTS.md` | `store_app.py`, `site_stock.py`, `employer_supplied.py` |
| Office app general (sections, boot, company/project filter, KindList) | `consbiz/public/js/office_app/AGENTS.md` | `site_app.py` |
| HR: attendance, shifts, payroll, advances, employees, contracts, WHT employee | `consbiz/public/js/office_app/views/hr/AGENTS.md` | `hr_*.py`, `contract_terms.py` |
| Self Service and approval inbox | `consbiz/public/js/self_app/AGENTS.md` | `self_service.py`, `self_home.py`, `self_advance.py`, `approvals.py`, `approval_detail.py` |
| Accounting: payments, WHT certs, tax invoices/reports, cheques, bank, ledger | `consbiz/public/js/office_app/views/accounting/AGENTS.md` | `accounting_app.py`, `bank_app.py`, `account_dashboard.py`, `account_ledger.py`, `received_wht.py` |
| Retention (core + app) | `consbiz/public/js/office_app/views/retention/AGENTS.md` | `retention.py`, `retention_app.py` |
| Saraban (letters, transmittals, envelopes) | `consbiz/public/js/office_app/views/saraban/AGENTS.md` | `saraban.py` |
| Subcontract agreements/claims/variations + contractor app | `consbiz/public/js/office_app/views/subcontract/AGENTS.md` | `subcontract*.py`, `contractor_app.py` |
| Daily workers (labour) and social security | `consbiz/public/js/office_app/views/labour/AGENTS.md` | `labour.py`, `social_security.py` |
| Master data | `consbiz/public/js/office_app/views/master/AGENTS.md` | `master_data.py` |
| Bar cut plans (desk + site app) | `consbiz/consbiz/doctype/bar_cut_plan/AGENTS.md` | `bar_cut_app.py` |

## Logic duplicated in Python and JS (change both)

- `public/js/construction_management/schedule.js` ↔ Python: % plan / S-curve, `apply_dependencies`, `total_float`, `prep_by_task` ↔ `resources.py`,
  `allocate_materials` ↔ `construction_material_plan.py` `allocate`.
- `BoqForm.vue` totals/WBS ↔ `boq.py` `calculate_row` / `assign_wbs`.
- `deductions.py` ↔ desk scripts `purchase_order.js`, `quotation_cal.js`, `sales_order_cal.js`, `purchase_invoice.js`, `sales_invoice_cal.js`.
- `request_totals.py` ↔ `material_request.js`. `payment_entry_deduction.js` ↔ `accounting_app.payment_defaults`.
- `thai_baht_text()` in `utils.py` ↔ `utils.js`.
- Kind registries: `DOC_KINDS` (`shared/docs/kinds.js`) ↔ `DOCS` (`site_docs.py`); `PROJECT_KINDS` ↔ `project_docs.KINDS`;
  approvals `MODULES`/`KINDS` ↔ `shared/approvals/kinds.js`; saraban `KINDS` ↔ `kinds.js`.
- Desk Gantt `App.vue` ↔ ConsERP `planner.js`.

## Naming

- DocType: English Title Case, full words (e.g. `Daily Report`, `Retention Release`).
- Submittable documents: `autoname = naming_series:`; use `.ABBR.` for company/project abbreviation.
- Used prefixes, never reuse: `BCP-` Bar Cut Plan, `CM-` Construction Management, `CU-` Concrete Usage, `DR-` Daily Report, `DRQ-` Daily Request,
  `EB-` Equipment Borrowing, `EOT-` Extension of Time, `DW-` Daily Worker, `IR-` Inspection Request, `LA-` Labour Advance, `LT-` Labour Timesheet,
  `OPO-` employer-supplied Material Request, `PL-` Punch List, `PT-` Project Todo, `SCA-` Subcontract Agreement, `SCC-` Subcontract Claim, `SCV-` Subcontract Variation,
  `TX-` Transmittal, `VO-` Variation Order, `WRN-` Employee Warning, `WDO-` Weekly Day Off (named in code), `WHTE-` WHT Employee.
- Masters named by a field value use `field:<fieldname>` (e.g. Rebar Type, Bar Shape).
- Custom Field fieldnames start with `custom_`.
- Print Format CSS classes start with `pf-`. New colours in `style.css` use `--consbiz-*` variables.

## Code style

- Python: tab indent, double quotes, ruff per `pyproject.toml`. JS: prettier per `.pre-commit-config.yaml`.
- User-facing text is Thai, wrapped in `_()` / `__()`.
- Prefer `frappe.qb` or `frappe.db.get_*` over `frappe.db.sql`; always pass values as parameters.
- Before touching Frappe UI (Dock, sidebar, menus) read the source in `apps/frappe/frappe/public/js/frappe/ui/` and use Frappe components
  (`frappe.ui.Dropdown`, `frappe.ui.Tooltip`, Frappe classes) instead of writing your own.

## Thai translations

- consbiz installs last, so `th.csv` overrides frappe/erpnext/hrms translations (same source string = same translation system-wide).
- Keep placeholders (`{0}`, `%s`, HTML tags) exactly as in the source string.
- `Translation` DocType records (database) override all files.

## UI and printed documents

- Visual rules: `DESIGN.md` only. Read it before changing ConsERP (`/conserp`) UI: shared sizes/colours/components; never override sizes per page.
  When a new look is agreed, update `DESIGN.md` too.
- Design skills (2026-12-10): Impeccable is installed in the project (`.claude/skills/impeccable`, `.agents/skills/impeccable`, no hook,
  telemetry off in `.impeccable/config.json`) for reviewing/polishing UI (`critique`, `audit`, `polish`). Always follow our `DESIGN.md`;
  `/impeccable document` may overwrite `DESIGN.md` only after a new look is agreed. `ui-ux-pro-max` (user level) is an idea library only; `DESIGN.md` wins.
- ConsERP uses navy and gold in every section; shared colours/sizes are in `public/js/shared/style.css`.
- In dev, if `bench build` overlaps `bench watch` and pages hang, build again and check the files in assets.json.
- Fonts: Inter for Latin (shipped by Frappe), Noto Sans Thai for Thai (`@font-face` from `public/fonts`).
  Change the system font only via `--font-stack` in `:root`; never `font-family ... !important` on every element (overrides Print Designer/Print Format fonts).
  In the stack put `"Noto Sans Thai"` before `system-ui`, and never quote `system-ui` / `-apple-system`.
- Desk colours: headings `#383838`, tabs `#525252`, printed table lines `#BFBFBF`, highlight background `#E8F0FE`.
  New colours are declared as `--consbiz-*` in `:root` of `style.css` and referenced; never repeat raw colour codes.
- Status uses Frappe's standard indicators (green/orange/red/blue/gray); never invent status colours.

## PDF

- Print Formats repeat header/footer with `<thead>`/`<tfoot>`, because unpatched wkhtmltopdf lacks `--header-html`, `@media print`
  and bold of variable fonts. This works for browser printing and Chrome PDF.
- PDF page margins: Frappe reads the literal `.print-format { margin-* }` rule, not `@page`.
- Jinja in Print Formats cannot use `frappe.get_cached_value`; use `frappe.db.get_value`.
- Machine setup for PDF:
  - wkhtmltopdf loads CSS/fonts from the site URL, so the site name must be in `/etc/hosts` (`127.0.0.1 <dev-site>`), else `HostNotFoundError`.
  - PDF Generator `chrome` uses `frappe-bench/chromium` and needs `libnss3 libasound2t64 libatk1.0-0t64 libatk-bridge2.0-0t64 libatspi2.0-0t64 libxdamage1`
    (Ubuntu before 24.04: no `t64` suffix), else "Chromium took too long to start".
    Find missing libs with `ldd chromium/chrome-linux/headless_shell | grep "not found"`; restart bench after installing.
