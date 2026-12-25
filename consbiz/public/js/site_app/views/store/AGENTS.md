# Site stock, store, employer-supplied materials, concrete, equipment

Backend: `consbiz/store_app.py` (store section API), `consbiz/site_stock.py`, `consbiz/employer_supplied.py`,
`construction_management/stock.py`, DocTypes `Concrete Usage`, `Equipment Borrowing`.

## Employer-supplied materials (`employer_supplied.py`)

- = ERPNext "Customer Provided". Use the term "ผู้ว่าจ้างจัดหา" everywhere.
  The employer buys the material and deducts its cost from progress billing; stock value 0, not in company accounts, never create a PO.
- Customer Provided is set on the Item only, so each main Item gets a system-created twin (`custom_base_item` points to the main Item, unique). Users never create twins.
  Name = main Item name + " (ผู้ว่าจ้างจัดหา)". Group/UOM/UOM table always follow the main Item (Item doc_events, merge included).
- Users pick the main Item: an MR of type Customer Provided switches to the twin (series `OPO-`, no VAT, Print Format `Employer Material Order`).
- Material plan: tick `employer_supplied` and the row stores the twin. Totals are per Item, so `get_supply` / `allocate` need no change.
- ERPNext counts receipts of employer-supplied MRs in `per_ordered` / `ordered_qty` (not `per_received`); the app shows them as received via `site_docs.received_as_received`.

## Site stock (`site_stock.py`, ERPNext stock documents)

- One warehouse per project: `Project.after_insert` creates `All Warehouses / โครงการ (or an existing Project/Projects group) / <warehouse name>`.
  The user names it when creating the project (`Project.custom_warehouse_name`), because ERPNext hides the name after save and disables Rename.
- Receipt/issue/MR/borrowing forms fill this warehouse (`custom_project`, `consbiz.set_project_warehouse`). Older projects use a button on the Project form.
- Employer materials are separated by twin Item and may share the company warehouse. A separate employer warehouse (`custom_is_owner_warehouse`) is optional;
  if present it only accepts twins.
- Material Issue of a main Item: on draft save rows are split to consume twins first (same warehouse, then employer warehouse, per `Project.custom_issue_priority`).
  Processed rows have `custom_employer_checked` = 1 and are not split again. Twin rows do not reference the MR (ERPNext requires the Item to match the MR).
- Item WBS (`custom_wbs` on Stock Entry Detail / Material Request Item) is validated against the leaf tasks of the project's CM.
- Receipts: Stock Entry Material Receipt has delivery note no / sender / vehicle plate. Report `Site Delivery Summary` combines it with Purchase Receipts.
- CM tab "คลังวัสดุ" (`project_dashboard/Stock.vue`) and report `Project Stock Summary` share `construction_management/stock.py`:
  one row per main Item (twins merged in), split own/employer: not yet delivered, received, issued, balance (SLE of warehouses linked to the project) + used by task + open PO qty.

## Store section in the app (`/conserp/store`)

- Receive: project PO → Purchase Receipt (accounting makes the PI from the PR); employer-supplied MR → Stock Entry Material Receipt.
- Reject at site = not received. Outstanding stays on the PO/MR in row fields `custom_site_rejected_qty` / `custom_site_reject_reason`.
- Reject everything = no receipt; a Comment is written on the PO/MR. Photos upload first, then the server attaches them to the document (`attach_files`).

- New phone look (`site_app/mobile/Store*.vue`, 2026-12-25, switched by `looks()` in `views.js`): counting happens in the row (`QtyBox` lets the user type over the limit and says so;
  buttons stop at the limit). Receive and issue open a check sheet before saving; no delivery-note photo = a warning there, never a stop. Low stock = 20% or less of everything received (`LOW` in `mobile/store.js`).
- Borrow form lists tools only (`warehouse_items` → `is_tool`: item group whose name contains "เครื่องมือ" incl. sub-groups, or borrowed before) with a link to see the whole warehouse.
  "คืนครบ ปกติ" on the list returns everything as Good after a confirm sheet; damaged/lost/signature go through the borrowing page.

## Concrete

- `Concrete Usage`: one per pour location (WBS + position); one ticket row per truck; does not go through stock.
- Tick `employer_supplied` per ticket = deducted from employer billing by actual quantity. Leftover poured elsewhere goes in remarks.
  Report `Concrete Usage Summary` (can show per ticket).
- Supplier/plant not in the system: anyone who may create Concrete Usage can add one from the form (`Picker` `create_label` → sheet →
  `store_app.quick_create_supplier`, decided 2026-12-17). Short data only (name, type, tax ID, branch), inserted with `ignore_permissions`,
  plus a Comment "สร้างจากหน้างาน" for accounting to review. Same name (case/spacing ignored) returns the existing Supplier.
- App screens (`site_app/views/work/Concrete.vue`, `ConcreteForm.vue`, 2026-12-17): list KPIs count drafts too (note shows confirmed qty),
  because pours are often left as drafts. Below 1180px a saved document collapses its header into one summary row so tickets and "เพิ่มตั๋วรถ" stay near the top.
  Ticket sheet has "เพิ่มแล้วคันต่อไป" (keeps the sheet open, next ticket number). `planned_qty` 0 = not entered (shown blank).
- Concrete list is filtered by month (`MonthNav.vue`, `?month=YYYY-MM`, default this month; `get_concrete(project, month)`); KPIs = selected month + whole project
  (`project_total`). The month filter uses `FilterButton.vue` (`ListHead` `filter_count` + `@clear-filters` trailing × button + "ตัวกรอง" sheet, per `DESIGN.md`),
  URL `?month=all` = every pour; Excel then covers the whole project. Excel button = `store_app.export_concrete` (sheets: by concrete type/supplier, per pour, per ticket; drafts included and marked "ร่าง"),
  built from the `Concrete Usage Summary` report rows (`include_drafts`), so change both together.
- Concrete list on mobile (2026-12-17): 2 KPIs (month with pours/trucks in the note, whole project), search + filter icon row like `DocList`, Excel = download icon
  in the TopBar, cards like `DocCard` (task name + status / date · WBS · location + qty / trucks, plan, employer, concrete name truncated),
  no day groups, no icon box. Ticket numbers are not shown in the list (a pour has several; decided 2026-12-18).
- "ยืนยัน" on the concrete form opens a confirmation sheet (`confirming`) summarising task, date, concrete, trucks and quantities before submitting.

## Equipment borrowing

- `Equipment Borrowing` is recorded by the store. Borrower = employee / subcontractor / worker (a subcontractor's worker names the subcontractor as responsible).
- Submit = transfer to the "borrowed equipment" warehouse. Returns via `record_return` (dialog `consbiz.equipment_return_dialog` in utils.js):
  normal/damaged transfer back, lost = Material Issue. Saved return rows cannot be edited/deleted. Report `Borrowed Equipment Outstanding`.
