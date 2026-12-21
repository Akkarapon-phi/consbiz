frappe.query_reports["BOQ vs Actual Cost"] = {
	filters: [
		{ fieldname: "company", label: __("บริษัท"), fieldtype: "Link", options: "Company" },
		{ fieldname: "boq", label: __("BOQ"), fieldtype: "Link", options: "BOQ" },
		{ fieldname: "project", label: __("โครงการ"), fieldtype: "Link", options: "Project" },
	],
};
