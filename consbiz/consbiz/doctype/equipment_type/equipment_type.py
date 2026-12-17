# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class EquipmentType(Document):
	def validate(self):
		self.equipment_name = (self.equipment_name or "").strip()
		if not self.equipment_name:
			frappe.throw(_("กรอกชื่อ"))
