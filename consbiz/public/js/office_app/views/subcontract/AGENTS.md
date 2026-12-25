# Subcontracting and the contractor app

Office section `subcontract` (`/conserp/subcontract`, 2026-11-14): rules/calculation `consbiz/subcontract.py`, app API `consbiz/subcontract_app.py`, pages here.
Variations `consbiz/subcontract_variation.py`. Contractor app (`/contractor`) in `public/js/contractor_app/`, API `consbiz/contractor_app.py`.

## Agreement (`Subcontract Agreement`)

- Items (WBS in the plan, qty x rate) + retention/cap (% of contract value), WHT, advance / % recovered per claim, daily penalty, warranty period.
- Billing method `Measured` (enter this claim's qty per row; system computes cumulative/remaining, 2026-11-15) / `Milestone`
  (pick a milestone = % of every row; the last milestone claims the remainder; milestone % total 100). Both are quantity per row,
  and PO/PI link per row (`purchase_order_item`), so committed cost on the finance page is correct.
- Company always follows the project (`set_company` also in before_insert, because `.ABBR.` naming runs before validate and user defaults fill company before fetch).
- After submit, a button creates a draft PO (`make_purchase_order`, Item = `Labour Settings.subcontract_item` in that Item's UOM; real qty/UOM in the description).
  Not automatic (user chose 2026-11-14).
- Advance = draft Payment Entry against the PO (`make_advance_payment`); paid amount is read from `Purchase Order.advance_paid`.
- Plan quantity check (`check_plan_quantity`, 2026-11-15): this agreement + other submitted agreements (closed ones count only what was claimed) must not exceed the plan quantity
  (VO addition rows with `source_wbs` = the original task count together). Over = cannot save; an employer VO is needed first.
  Only rows with WBS + UOM matching the plan are checked; lump sums are not (the form fills UOM from the plan: `wbs_options` includes `uom`).
- No omissions for subcontractors (2026-11-15): work ends below contract or the subcontractor stops = close the agreement
  (`close_agreement`: status `Closed` + reason + `warranty_end`, closes the PO with ERPNext Close; not allowed with pending drafts). Can reopen (`reopen_agreement`).
- Accounts: Labour Settings section "สัญญาจ้างเหมาช่วง" (`subcontract_expense_account`, `penalty_income_account`) in the app's labour settings page.

## Contract document (2026-12-19)

- Printed contract = same engine as HTML employment contracts (`views/hr/AGENTS.md`), kind `subcontract` in `consbiz/subcontract_terms.py`
  (`VARIABLES`, `BLOCKS` `items_table` / `milestones_table`, `context_of` works on a Document or a dict for unsaved preview).
- Templates = DocType `Subcontract Agreement Template` (one default per company, empty company = all; DocType permissions: Purchase/Projects Manager write).
  Settings topic `subcontract-contract-templates` (⋯ of the subcontract section). Seed "สัญญาจ้างเหมาช่วงมาตรฐาน" from patch
  `seed_subcontract_agreement_template` + install.py: draft wording, the company's lawyer should review before real use.
- Agreement fields `contract_template`, `heading`, `signed_at` ("ทำที่", empty = company full name), `employer_signer`, `contractor_signer`, `witnesses`, `layout`, `terms` (section "เนื้อหาสัญญา").
  New/draft agreements without terms get the default template (`apply_default`); old agreements without terms print with the default template
  at render time without saving (`with_default`, kind `prepare`).
- Page tab "เนื้อหาสัญญา" (`AgreementPage.vue`): template, signers, witnesses, edit (paper editor) / preview; print = FormHead print → `DocPrint` (`HtmlViewer`, fast PDF via `html_format_pdf`)
  with Print Format `Subcontract Agreement TH` (chrome, `agreement_pdfs`). Footer signs both parties on every page; witnesses on the last page.
- Tables come from the agreement rows (main work, then variation groups; total before VAT) and milestones (amount = % × main total).
- Heading under the title follows the real sample contract (kind `meta="stacked"`, `contract_terms.meta_html`, 2026-12-19):
  "สัญญาเลขที่" + "ทำที่" right-aligned on separate lines, then "วันที่" centered. Employment contracts keep the one-line number/date row.
- Optional sections (2026-12-20, engine `contract_terms.apply_conditions`, kind `conditions` = `subcontract_terms.CONDITIONS`):
  a paragraph with only `{{ if_advance }}` / `if_retention` / `if_penalty` / `if_warranty` ... a paragraph with only `{{ end_if }}`;
  source variable empty (0 %) = whole section prints `-ไม่มี-`. No nesting; pairs checked on save (`condition_errors`). Markers never print.
- Standard template text v2 (patch `update_subcontract_agreement_template_v2`, also in install.py) follows the sample contract order:
  1 ข้อตกลงว่าจ้าง, 2 เอกสารแนบ ("จำนวน 1 ชุด"), 3 ค่าจ้างและการจ่ายเงิน, 4 advance, 5 retention, 6 time, 7 penalty, 8 variations, 9 duties,
  10 paying the subcontractor's workers (complaints: pay directly / withhold claims / inspect payroll records), 11 liability, 12 defects, 13-18 general.
  It overwrites only the template titled "สัญญาจ้างเหมาช่วงมาตรฐาน"; agreements keep their own copied terms. A new wording change = a new patch.
  Not done: contract PDF in the contractor app.

## Claim (`Subcontract Claim`)

- Drafted by an engineer (Projects User) or the subcontractor (contractor app). Submit = approval (Projects/Purchase Manager), then a button creates a draft PI (`make_purchase_invoice`).
- Amounts before VAT: advance recovery = % of the claim, capped at actually paid advance not yet recovered; retention = % of the claim, capped at the remaining cap;
  penalty = days x daily penalty.
- PI: WHT/retention amounts come from the claim (`set_deductions`; the existing system creates Retention Payable on PI submit); advance via the advances table
  (allocated up to the recovery amount); penalty as a deduction row to `Labour Settings.penalty_income_account`.
- Agreement totals are recomputed from submitted claims every time (`refresh_agreement`). Cancelling a claim deletes the draft PI (a submitted PI must be cancelled first).
- Actual % per row comes from `Construction Management Task.progress` by WBS. Over-claiming warns (does not block). The app form computes amounts on the server live (`preview_claim`).

## Send for approval (claims + variations, 2026-12-25)

- Same module as purchase documents: `consbiz/doc_approval.py`, kinds `sc_claim` / `sc_variation`, mode `review` (send back only, no "decline"). UI = `ApprovalStep.vue`
  (banner, approver sheet, reason sheet) + `approval` in `get_claim` / `get_variation`. Approver roles: purchase settings > approval (default Projects / Purchase Manager).
- The fields are the DocTypes' own fields but keep the `custom_*` names of the purchase Custom Fields so the module works for both.
- Pending = nobody can edit; only the chosen approver approves (`Submit`) or sends back; the sender withdraws. Not sent = anyone with the role may still approve directly.
- Withdraw / send back use `db_set` (no validation): another claim approved first can make this one exceed the agreement, and it must still be possible to return it.
- Contractor claims: staff check first (`Pending Review`), then send for approval. While pending approval it cannot be returned to or withdrawn by the subcontractor.
- Menu numbers: `to_approve` (waiting for me) and `claims_review` (sent by the subcontractor, staff must check). Plain drafts are no longer counted as "รออนุมัติ".

## Variations (`Subcontract Variation`, `SCV-`, page `VariationPage.vue`, 2026-11-15)

- Always an "appendix" to the agreement: new agreement rows with `variation`; the main work doesn't change (milestone % only from main work).
  Appendix rows are always billed by actual quantity. A milestone agreement without a chosen milestone = claims only appendix rows.
- Agreement keeps `original_amount` (main) + `variation_amount` + `revision` (count). Claims and the agreement page group appendix rows by variation.
- Submit = approve: PDF of the current PO attached to the PO (`<PO>-Rev<n>.pdf`, link `po_snapshot`; if it can't be generated, approval fails)
  → appendix rows in the agreement → same PO number updated via ERPNext `update_child_qty_rate` + deductions recalculated
  + `Purchase Order.custom_revision` / `custom_revision_note` (put into the PO print format yourself).
- Only the latest variation can be cancelled, and only while its appendix rows are unclaimed (removes rows from agreement and PO; PO goes back to the previous Rev.).
- PO edits/closing for agreements are done "by the system" (`subcontract.as_system`, 2026-11-15): checks the user's right to approve variations/close agreements,
  no PO permission needed. Writes a Comment on the PO saying who approved, then notifies all purchasing users of the company
  (`notify_purchasing`, Roles in `PURCHASE_ROLES` + User Permission on Company), not tied to the PO creator.
- A submitted PO that was changed = `custom_revision_pending` (purchasing task: purchase home "PO แก้ไขแล้ว รอส่งผู้รับเหมา" `po_resend`, banner on PO view `revision_of` + PDFs of earlier revisions).
  Anyone in purchasing can click "ส่งผู้รับเหมาแล้ว" (`mark_po_sent` → `custom_revision_sent_by/on`). Agreement/variation pages show the sent status.

## Contractor app (`/contractor`, outsiders, 2026-11-15)

- www `contractor.html`, bundle `public/js/contractor_app/` (AppShell `no_project`, single section `contractor`), API `consbiz/contractor_app.py`. Two ways in, same screens:
  1. Agreement link `/contractor/k/<Subcontract Agreement.contractor_token>`, no login (main way, 2026-11-15: no PIN). Sees only that agreement;
     valid until the agreement is Closed or cancelled (reopening = old link works again). Staff click "ลิงก์ผู้รับเหมา" on the office agreement page
     (`subcontract_app.contractor_link`, anyone who can read the agreement). "สร้างลิงก์ใหม่" invalidates the old link immediately (`reset_contractor_link`, agreement approvers).
     The server sends only the path; the screen prepends `location.origin` (`get_url` on dev includes port 8000).
     Router base `/contractor/k/<token>`, home = agreement page (`boot.agreement`); every request sends `token` (`contractor_app/api.js`).
     Link users = `boot.guest` (no bell/user menu).
  2. User account: Website User in the Supplier's Portal Users table sees all agreements of that subcontractor. Login / opening `/` goes to `/contractor`
     (hook `get_website_user_home_page` = `contractor_app.website_user_home_page`, only for Website Users linked to a Supplier).
     Never use `role_home_page` of Role Supplier (Administrator/System Manager have every Role and would be sent there).
     consbiz `add_to_apps_screen` has `has_permission` = `erpnext.check_app_permission`, otherwise login goes to `/app/consbiz`.
- Every endpoint is `allow_guest` and calls `use(token)` on its first line (scope = subcontractor + agreement of the link), then checks documents against the scope
  before reading/writing with ignore_permissions. New endpoints must do the same.
- Accepts only `CLAIM_INPUT` + quantities per row (penalty and plan % are ours; the subcontractor neither enters nor sees them).
- Claims drafted by the subcontractor (`Subcontract Claim.from_contractor`, `prepared_by` = user, empty from a link): Draft → send for review
  (`Pending Review`, notifies `CLAIM_REVIEW_ROLES` of the company) → staff adjust qty/penalty then Submit, or send back (`Returned` + `return_reason`, `subcontract.return_claim`).
  While pending the subcontractor can withdraw (`withdraw_claim`). While Draft/Returned staff cannot edit/approve (`subcontract_app.contractor_busy`, `before_submit_claim`).
  One unapproved subcontractor claim per agreement. Claims drafted by staff become visible to the subcontractor once approved.
- Attachments: `contractor_app.upload_file` (multipart, image/PDF ≤ 10 MB, ≤ 30 files per claim, private, attached immediately, because non-logged-in users can't use Frappe's upload_file).
  Opened via `open_file`; staff view files on desk.
- Notifications for Subcontract Claim open the app page (`APP_PAGES` in `shared/notifications.js`). Not done yet: PO PDF view, attachment cards on staff pages.
