frappe.query_reports["Subcontract Summary"] = {
	filters: [
		{ fieldname: "company", label: __("บริษัท"), fieldtype: "Link", options: "Company" },
		{ fieldname: "project", label: __("โครงการ"), fieldtype: "Link", options: "Project" },
		{ fieldname: "supplier", label: __("ผู้รับจ้าง"), fieldtype: "Link", options: "Supplier" },
	],
};
