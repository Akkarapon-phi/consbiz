# Accounting section (`/conserp/accounting`, 2026-11-15)

Receipts/payments, WHT, output/input VAT, tax reports, cheques, bank accounts, ledger, retention (both sides; see `../retention/AGENTS.md`).
API `consbiz/accounting_app.py`; pages here (`kinds.js` = KindList kinds, `PaymentPage.vue`, `WhtPage.vue`, `TaxInvoicePage.vue`, `TaxReport.vue`).
Permissions `boot.accounting` (`boot_permissions`).

- Section visible when any menu can open (`accounting_app.can_account`: read the menu's DocType / report, or `retention_app.can_account` =
  read Journal Entry + retention of at least one side). Sales/purchase users who are not accounting see only the retention menu in their own section.

## Receipts and payments (Payment Entry)

- Buttons "รับชำระ"/"จ่ายชำระ" on SI/PI view pages (`doc.can_pay` = outstanding + can create PE; sheet `shared/docs/PaymentSheet.vue`).
- `payment_defaults` / `make_payment`: `get_payment_entry`, then set bank account, mode, reference no, allocated amount (partial allowed), deductions.
  Same formula as `payment_entry_deduction.js`: deductions follow `custom_payment_entry_deduction` of the invoice
  (filled only on the first receipt/payment; payments = negative amounts).
  The row for the company's WHT account gets `withholding_tax_type` (Withholding Tax Type with matching account + rate) + `withholding_tax_base` (= net_total) so a certificate can be issued.
- Undue VAT: erpnext_thailand clears it on PE save (`clear_invoice_undue_tax`). Receipt = output tax invoice created automatically.
  Paying a PI with undue input VAT: tick "ได้รับใบกำกับแล้ว" + number/date (`has_purchase_tax_invoice`).
- Submit immediately if permitted, otherwise draft. Afterwards open the accounting payment page
  (`acc-payment/<acc-receipts|acc-payments>/<PE>`, menu highlighted via `kind_pages`) when the user can access accounting.
  "เอกสารที่เกี่ยวข้อง" of SI/PI shows draft PEs too.
- Cancel in app (`cancel_payment`): cancels WHT certificates + tax invoices referencing the PE first (submitted Dynamic Links block cancelling the PE).

## WHT certificates (Withholding Tax Cert, only ones we issue = paying suppliers)

- Issued from the payment page (`acc-wht-doc/new/<PE>`, `cert_from_payment` like erpnext_thailand `make_withholding_tax_cert`).
- Form PND3 = Supplier type Individual, otherwise PND53. Default income type `DEFAULT_INCOME` (5, hire of work). Field description = income type in the PND report.
- One non-cancelled certificate per PE. Menu count = payments with WHT but no certificate (`to_issue_count`).
- WHT deducted from us ("ภาษีถูกหัก ณ ที่จ่าย", `received_wht.py`, `ReceivedWht.vue`): Payment Entry (Receive, customer) with deduction rows to the company's received-WHT account
  (Withholding Tax Type whose for_payment_type includes Receive + `wht_accounts`; none = account name contains "ถูกหัก").
  Certificate 50 ทวิ = PE attachment whose name contains "50 ทวิ" (no new field/DocType). Tax base from `withholding_tax_base` of the deduction row.

## Tax invoices and reports

- Sales/Purchase Tax Invoice (created by the system from GL): view + edit Allow on Submit fields (`TAX_EDIT`: purchase = supplier invoice no/date + late filing; sales = late filing).
- Tax reports (`acc-tax-report/<sales|purchase|pnd3|pnd53>/<YYYY-MM>`) call `execute` of erpnext_thailand Script Reports and filter by company here
  (the original reports only filter by address). Excel = `export_report`. Monthly report printed from the filtered table in HtmlViewer (A4 landscape, Thai font).
  Permission = Report Roles + DocType read.
- Tax menu group order: input VAT / output VAT / WHT / WHT deducted from us. The first three pick month and branch, then print or export Excel from the list header;
  the WHT page can pick PND3 / 53. The reports menu is a "coming soon" page; old report links still open.

## Cheques and bank

- Finance > cheques received / paid = Payment Entry Receive / Pay whose Mode of Payment name contains "เช็ค" or "cheque" (case-insensitive).
  Menu count = submitted entries without clearance_date, by permission and company/project scope.
  Set/clear the date on the payment page via `bank_reconciliation_tool.update_clearance_date` (needs write on Payment Entry and Bank Clearance, read on Account).
- Bank accounts (`acc-bank-accounts` / `acc-bank-detail/<name>`, `consbiz/bank_app.py`: `list_accounts`, `get_account`, `form_options`, `save_account`):
  company Bank Accounts, create/edit by permission, pick or create Bank and link a company Account of type Bank.
  Users who can read GL Entry see balance in company currency and entries of the last 3 months / chosen month
  (opening balance + debit − credit, non-cancelled only). Payment Entry links open in accounting. Permissions in `app_settings.MODULES`.

## Dashboard and ledger

- Dashboard (`account_dashboard.dashboard`, `AccountDashboard.vue`): receivables/payables (+ ageing by due_date) / bank balances / cheques pending /
  retention / VAT this month / WHT to issue + recent receipts/payments. Every card checks its own read permission; no permission = hidden.
- Ledger (`account_ledger.py`, `AccountChart.vue` / `AccountLedger.vue`): chart of accounts + balance today
  (balance sheet = cumulative, income/expense = since fiscal year start, matches Trial Balance). Click a leaf = GL book
  (opening/closing, 500 rows per page, Excel). Permission = read Account + GL Entry.
