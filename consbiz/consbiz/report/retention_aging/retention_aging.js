frappe.query_reports["Retention Aging"] = {
	filters: [
		{ fieldname: "company", label: __("บริษัท"), fieldtype: "Link", options: "Company" },
		{ fieldname: "project", label: __("โครงการ"), fieldtype: "Link", options: "Project" },
		{
			fieldname: "side",
			label: __("ฝั่ง"),
			fieldtype: "Select",
			options: "\nReceivable\nPayable",
		},
		{
			fieldname: "as_of_date",
			label: __("ณ วันที่"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
		},
	],
};
