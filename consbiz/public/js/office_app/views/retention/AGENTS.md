# Retention

Core rules `consbiz/retention.py` (desk buttons/dialogs `public/js/retention.js`); app wrapper `consbiz/retention_app.py` + pages here (`kinds.js`, `RetentionPage.vue`).

## Core (`retention.py`)

- Employer side: Sales Invoice → `Retention Receivable` (RR) → `Retention Invoice` (RI) → JE receipt (Dr. cash/bank, Cr. `Company.custom_retention_receivable`).
- Subcontractor side: Purchase Invoice → `Retention Payable` (RP) → `Retention Release` → JE payment (Dr. `Company.custom_retention_payable`, Cr. cash/bank).
- RR/RP are created and submitted by the system when the invoice is submitted (cancelling the invoice cancels them). They post nothing themselves
  (amounts hit the retention accounts when the invoice is paid, via `custom_payment_entry_deduction`).
- RI/Release combine several RR/RP and can claim partially. Rows `Retention Claim Item` reference RR/RP via Dynamic Link (`retention_doctype` + `retention_reference`).
  Claimed totals include drafts, preventing over-claiming. `Retention Items` are only the source rows (invoices) of RR/RP.
- `billed_amount` / `paid_amount` / `outstanding_amount` / `status` of RR/RP are always recomputed (`update_source`); never set them directly.
- RI/Release become Paid when the JE in `journal_entry` is submitted (Journal Entry doc_events). Cancelling a claim requires cancelling the JE first.
- `due_date` of RR/RP = retention return due date, editable after submit. Daily scheduler `update_overdue` sets Overdue.

## App (`retention_app.py`)

- Side `in` = RR + RI (employer withholds from us) / `out` = RP + Release (we withhold from subcontractors). Screen types (`params.type`) = `rr`/`ri`/`rp`/`rl`.
- List pages (KindList, retained amounts + claims/releases of the side, split by `row.type`): `acc-retention-in`, `acc-retention-out` (accounting),
  `sell-retention` (sales, side in), `buy-retention` (purchase, side out).
  Document page = `<list page>-doc` (same section as the list, never jumps section; `parent_tab` from `DOC_PAGES`). New list pages must be added to `LISTS` in retention_app.py.
- Permission = DocType permissions of the side (`boot.retention.sides`), settable in settings: side in under sales, side out under purchase, all + Journal Entry under accounting (`app_settings.MODULES`).
- Retained amounts (RR/RP, created by the system; cannot be created in the app): view + edit due date (`set_due_date`) + "ทำใบขอคืน/ใบคืน" (`get_doc(type, source=)` = `retention.make_claim`).
- Claims/releases: drafts edited on the same page, pick returnable retention of the party (`open_sources`), partial amounts (`save_claim`); confirm = Submit, then PDF.
- "บันทึกรับ/จ่ายเงิน" (`record_payment`) = `retention.make_journal_entry`, then submit the JE if permitted (otherwise left as draft). Status Paid via the JE doc_events.
- Menu counts (`side_counts`): due for return (RR/RP Overdue) + awaiting receipt/payment; red dot = overdue claims/releases.
  Sales/purchase sections get counts via `site_docs.get_summary` (`retention_in` / `retention_out`).
