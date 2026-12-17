# Master data (`/conserp/master`, 2026-11-15)

Employees / items-materials / customers / suppliers / projects, created and edited without desk.
Wraps existing DocTypes (Employee, Item, Customer, Supplier, Project), no new DocType. API `consbiz/master_data.py`,
list via KindList (`kinds.js` here), one view+edit page `MasterPage.vue` (`md-doc/<kind>/<name>`).

- Forms are built from `KINDS[kind].sections` on the server (tab = form section). Field type/options/required come from meta (`schema`).
  Adding a field = add it to KINDS only. Thai labels for Select options in `labels`.
- Field options: `create_only` (editable only on create: company, project abbreviation/warehouse name, standard selling rate), `filters` (Link filtered by another form field,
  e.g. department by company), `show` (conditional, e.g. relieving date when left), `digits` (ID/tax id 13 digits, also checked on the server).
- `save_doc` sets only KINDS fields that are not read only and are in a writable permlevel. Link search (`search`) only for DocTypes in that kind's form (via Frappe `search_link`).
- Employee: sets `custom_year_of_joining` from the joining date like `employee.js` (number EMP-<year>).
- Project: abbreviation required (part of the project number); warehouse created per `site_stock`.
- Item: UOM conversion table (`uoms`; stock UOM = 1 added automatically; purchase UOM must be in the table). Employer-supplied twins (`custom_base_item`) are hidden from lists and read only when opened.
- Customer/Supplier: address tab = primary Address (`*_primary_address` or a linked Address, Billing first); edit it or create a new one.
  Tax id/branch are copied to the Address (erpnext_thailand tax invoices read from the address).
- Permissions = DocType permissions (`boot.master`), set in settings under master data (Address included).
- Check-in location (2026-11-17): field `custom_checkin_location` of project/employee (`widget: checkin_location`) has a button to set/edit with device GPS (`CheckinLocation.vue`).
  API `master_data.save_checkin_location` creates/edits a Shift Location (name = location name, coordinates, radius 10-5000 m, geolocation for the desk map),
  returns the name for the form to save with the record (works for new records).
  A location shared by other projects/employees = create a new one (doesn't affect others). Permission = write on Project/Employee or HR (no Shift Location permission needed).
  HR setup checks "จุดลงเวลา" (`check_checkin_locations`).
- An employee's assigned project is not filtered by company (2026-11-17).
