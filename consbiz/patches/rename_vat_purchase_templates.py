import frappe

TITLES = {
	"VAT Excluded": "ภาษี 7% (ไม่รวม VAT)",
	"VAT Included": "ภาษี 7% (รวม VAT)",
}
DOCTYPE = "Purchase Taxes and Charges Template"


def execute():
	"""Show the purchase VAT templates in Thai and make "ไม่รวม VAT" the company default.

	Only the display title changes: the record name (e.g. `VAT Excluded - ST`) stays, so links keep working.
	A company that already has a default purchase template keeps it.
	"""
	for old, new in TITLES.items():
		for name in frappe.get_all(DOCTYPE, filters={"title": old}, pluck="name"):
			frappe.db.set_value(DOCTYPE, name, "title", new, update_modified=False)

	for name, company in frappe.get_all(
		DOCTYPE, filters={"title": TITLES["VAT Excluded"], "disabled": 0}, fields=["name", "company"], as_list=True
	):
		if not frappe.db.exists(DOCTYPE, {"company": company, "is_default": 1}):
			frappe.db.set_value(DOCTYPE, name, "is_default", 1, update_modified=False)
