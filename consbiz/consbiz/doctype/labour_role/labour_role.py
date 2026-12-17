# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class LabourRole(Document):
	def validate(self):
		self.role_name = (self.role_name or "").strip()
		if not self.role_name:
			frappe.throw(_("กรอกชื่อ"))
