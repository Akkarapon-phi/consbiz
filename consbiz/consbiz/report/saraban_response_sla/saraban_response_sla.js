frappe.query_reports["Saraban Response SLA"] = {
	filters: [
		{ fieldname: "company", label: __("บริษัท"), fieldtype: "Link", options: "Company" },
		{ fieldname: "project", label: __("โครงการ"), fieldtype: "Link", options: "Project" },
		{
			fieldname: "only_overdue",
			label: __("เฉพาะเกินกำหนด"),
			fieldtype: "Check",
		},
	],
};
