# Purchase and sales documents in ConsERP

Purchase (Material Request type Purchase → PO → PI) and sales (Quotation → SO → SI) share one set of screens in `shared/docs/` for all 6 kinds.
`DOC_KINDS` in `kinds.js` must match `DOCS` in `consbiz/site_docs.py`. Card-document look: DESIGN.md "card documents".

## Sections and routing

- Office sections `purchase` / `sales` use document sets `buy` / `sell` (`sections[].docs`, `DOC_KINDS[].section`, page names `buy-doc`, ...). Full sets (`doc_kinds`, all 6).
- Site section "ขอซื้อ" (`buy`, site group): site staff request materials from the office, MR only, no main page.
  Pages `mr` / `buy-doc` / `buy-form` are shared with the purchase section (`shares` in sections.js → `routes[view].sections`).
  For a page in several sections, `go` picks the section with `section_for` (open section > same group > first accessible; `kinds` = document kinds a section accepts).
  The route stores `section`; switching section passes `{ section }` to go. Purchase is visible when the user can read PO/PI.
- Kinds the app doesn't handle: `open_doc` / `doc_url` (`kinds.js`) open in the office app (no permission = desk). Next-document buttons are hidden (`in_app`).
  `site_app.APPS` + `available_apps` → `boot.apps` is used to find the app for a document (`doc_url`).
- Old URLs `/site/sell/...`, `/site/buy/(po|pi)...`, `/site/buy/(buy-doc|buy-form)/(po|pi)/...` redirect to `/conserp/purchase`, `/conserp/sales` (`website_redirects`).
- `get_summary` returns `drafts_by_kind`; the main page counts drafts only for that app's kinds.
- Scope this project / all projects (`state.doc_scope`). Lists/numbers use `scope_args()` (api.js) → `get_docs`/`get_summary` accept `company`.
  Forms choose company (new documents) and project (`site_docs.set_project` must be the same company; item warehouses move along).

## Lists

- `DocList.vue`: status tabs with counts, search (number/party/bill no/item name or code via `search_filters`), date range, party, overdue, scope,
  column sorting, multi-select submit (`submit_docs`, savepoint per document), CSV export.
- Columns per kind in `DocTable.vue` (at the end: assigned `_assign` / last modified / like via `frappe.desk.like.toggle_like`).
- `get_docs` returns rows + total + sums (whole set) + counts (per tab). Mobile = cards (`DocCard.vue`) + filters in a sheet; tablet/desktop = table + pagination.
- ≥1480: table + preview on the right (`DocPreview.vue`; click = preview, ↑↓ move, double-click/Enter = open full page).
  The preview must fit a laptop screen (~760 px tall) without scrolling: first 3 items + key totals (total/net/outstanding); the rest is on the full page.
  The table beside the preview (`is-compact`) hides `col-wide` columns (required/due date, %, purpose, outstanding, assigned, last modified), so the preview must show those,
  without repeating visible columns (project, bill no), but keeps number/status/party/date as its header.
- Tabs "รออนุมัติ"/"รอลงนาม" (`filter=pending`, `DOC_KINDS[].pending`). Menu shows a red count of items the user can act on (`get_summary` → `to_approve`).

## Form (`DocForm.vue`, pages `buy-form` / `sell-form`)

- Editable fields are listed in `FORM` of `site_docs.py` (includes bill discount %).
- WHT/retention in the app: `consbiz/deductions.py`, called from `apply_form` only (not bound to validate).
  Same formulas as the desk scripts `purchase_order.js`, `quotation_cal.js`, `sales_order_cal.js`, `purchase_invoice.js`, `sales_invoice_cal.js`: change one, change the other.
  PI/SI write table `custom_payment_entry_deduction` (accounts from Company). SI with `custom_edit_wht` / `custom_edit_retention` ticked = use the entered amounts.
- Items: `LineEditor.vue`. ≥768 = inline-edit table; "add item" = empty row searching in the item cell (↑↓/Enter; Enter qty → rate → next empty row); mobile = cards.
  Drag handle reorders rows (send idx in order); tick several rows and delete; pen = row details (description, WBS, no tax).
- Item search `site_docs.search_items`: all words in any order + near matches (`fuzzy`, `coverage`). Excel/CSV import `import_items`.
- Pull from documents (PO, 2026-12-11): button "ดึงรายการจาก" in the form head before saving (like desk Get Items From) →
  MRs not fully ordered / supplier quotations (`site_docs.pull_sources` filters by number + required date, several documents, Switch to pick items = `pull_items(rows=)`).
  `pull_items` uses ERPNext mappers; new rows carry `links` (source document/row), re-checked by `apply_pull_links` before saving. New sources go in `PULL_SOURCES`.
  Party search shows tax id + branch (`party_note`).
- MR: purpose ซื้อ (buy) / ผู้ว่าจ้างจัดหา (employer supplied; no PO may be made from it). Prepared by / approved by = Signature.
- MR totals/tax = `consbiz/request_totals.py` (doc_events validate), same formula as `material_request.js`.
- New MR: ERPNext `update_item_rates` overwrites rates from the Price List on first save; `save_doc` puts the user's rates back (`keep_request_rates`).
- Totals/tax are computed on the server (`preview_doc`) then always rolled back (ERPNext creates Item Prices automatically while filling values).
- PI has a tax invoice number (erpnext_thailand requires it when there is input VAT).
- Side panel = item insight for the selected row (`ItemInsight.vue`, `site_docs.get_item_insight`: stock on hand / material plan vs requested-ordered-received / last rates / open PO qty).

## View page (`DocView.vue`)

- Header = party/status + info fields as a table; ≥768 = items table + totals at the bottom; ≥1180 = side panel (related documents/notes).
- Step bar (`steps_of`) and totals summary (`summary_of`: rows + net total + amount in words) are used on both view and form.
- Next document (`MAPPERS`: MR→PO, PO→PI, QTN→SO, SO→SI) uses ERPNext mappers. On save the mapper runs again and rows are matched by `key`
  (saved rows = name, mapper rows = order).
- Edit after submit: pencil next to the field (`components/InlineEdit.vue`, edit in place on every screen, ✓/✕, no popup, 2026-11-18) → `site_docs.save_after_submit`.
  Editable fields = `AFTER_SUBMIT` in site_docs.py ∩ fields with Allow on Submit (no account/cost-center fields). Required/schedule dates cannot be empty or before the document date.
- Right sidebar content (`DocActivity.vue`, `site_docs.get_activity`): like, assign (`frappe.desk.form.assign_to`), attachments
  (`upload(file, {doctype, docname})` / `remove_attachment`), related documents, comments (`add_comment` through `clean_html`, users delete only their own)
  + activity from Version/Comment as a desk-style timeline.
- Pay button on SI/PI ("รับชำระ"/"จ่ายชำระ", `PaymentSheet.vue`): see `office_app/views/accounting/AGENTS.md`.

## Approval / signing (2026-11-19, `consbiz/doc_approval.py`)

Also used by subcontract claims/variations (`office_app/views/subcontract/AGENTS.md`).

Who may approve = the roles on the settings page only (2026-12-25): `doc_approval.submit` skips the Submit DocPerm for them; read permission is still required. The permission table decides who can
see, create, edit and cancel. The settings page lists approvers who cannot really approve (no read right, MR approver without a Signature).

Cancel and amend in the app (`consbiz/doc_cancel.py`, MR / PO / PI, 2026-12-25): "ยกเลิก" on an approved document (Cancel right, reason required, refused with the document numbers
when anything follows, drafts included) → "แก้ไขฉบับใหม่" on the cancelled one = Amended draft (`-1`), approval starts over, one live amendment per document. The user presses it; never automatic.
A PI made from a subcontract claim: the claim follows to the amended PI.

- MR (buy / employer supplied) = draft → sent for approval → approved. PO / PI = draft → sent for signing → signed. Approve/sign = Submit.
  Sending back needs a reason; the sender can withdraw; users with the right can approve directly from draft (own documents too).
- Approver/signer roles + "record signing on behalf" role = purchase settings > approval/signing (`settings/ApprovalSettings.vue`,
  global default `consbiz_approval::<DocType>`, unset = `DEFAULTS`). Every Submit path (desk too) checks the Role in `before_submit` (`guard_submit`);
  pending documents cannot be edited (`guard_pending`).
- The approver/signer is chosen in the form (MR `custom_approve_by` = Signature, PO/PI `custom_approver`, `APPROVER_FIELD`). Sending needs one selected who has the Role.
  Approve/sign button = only that person (none selected = anyone with the Role; old/desk documents). Others with the right get "ลงนามแทน" (document already signed on paper).
- Sending without an approver = picker dialog in DocView (`send(approver=)` saves it with the send, 2026-11-25). Withdraw notifies the approver that nothing is needed.
- Record signing on behalf (PO/PI, ⋯ on the view page): signer + date + signed file (required, attached to the document) → Submit in the signer's name + Comment + notify signer.
  Fields `custom_approval_status` / `custom_sent_*` / `custom_signed_*` / `custom_review_note`. PO print format 4 shows the issuer's signature from sending; approver = `custom_signed_by`.
- Notifying the sender on approval/signing is in on_submit (`after_submit`) so it covers every path (bulk confirm, desk).
  The approval module has a "จัดซื้อ" menu (`approve-purchase`, `inbox_rows`); tapping opens the document in the purchase section.
- MR has 2 rejections (2026-11-19): send back (Rejected, back to draft) / decline (`decline` → Declined = closed: no edit/send/submit,
  only System Manager may delete (`guard_trash`), can be duplicated as a new one, releases material plan rows, `get_supply` ignores it).
  PO/PI only have send back (`WORDS` has no decline).

## Print viewer choice (2026-12-21)

- Printing a single document always goes through `DocPrint.vue` → `HtmlViewer` (`/printview` or `html_url`, sharp at any zoom, prints the iframe directly, background PDF for share/download).
- `site_docs.print_html_of(doctype, print_format=None)` always returns `{ format, copies, fast_pdf, landscape, no_letterhead }` (`format` falls back to `"Standard"`).
- Background PDF in `DocPrint.vue`: `copies` (`COPIES_FORMATS`) → `download_pdf` with `pdf_generator=chrome`; `fast_pdf` (`HTML_FORMATS` in `print_settings.py`, including `Subcontract Agreement TH` and `Employment Contract TH`) → `site_docs.html_format_pdf`; all other formats → `pdf_url` (or `download_pdf`).
- Regular employees without `Salary Slip` print permission open their own slip via `self_service.slip_html` (`html_url`).
- Never use `PdfViewer` directly for one document. `ReportList.vue` (several selected documents merged into one PDF) and `SarabanFiles.vue` (user-attached PDF files) stay `PdfViewer`.

## Advanced filter (`DocList.vue`)

- Rows `{field, op, value}` (`shared/filter_rows.js`, `FilterRows.vue`, `FilterPopover.vue`) go to `get_docs` as `advanced`; fields come from `get_filter_fields`.
- Server: `consbiz/advanced_filter.py`, generic for any DocType. Only visible fields the user may read; child rows are turned into parent names
  (no join, so rows and sums are not doubled); negative operators mean "no row matches". Tab counts, totals and CSV follow the same filters.

## Card-document layout and print preview

- Under the steps: document facts beside purchase details → items → accounts full width → notes and delivery place stacked in the left column beside the summary
  → "more", collapsed on open. Narrow screens: notes → delivery place → summary. Cards are as tall as their content; skip fields a kind doesn't have.
- Under the items table: left add / multi-select / delete / clear selection, right download / upload. Item search runs while typing, supports IME
  and labels near matches "ใกล้เคียง". The totals box is inset 12px.
- Lists with a preview can print up to 50 documents at once.
- Use `HtmlViewer.vue` when the app sends HTML, `PdfViewer.vue` for server PDFs. Default Purchase Order format is number 4
  (change in purchase settings → print formats).
