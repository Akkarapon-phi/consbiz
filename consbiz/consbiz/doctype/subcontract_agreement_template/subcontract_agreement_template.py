# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

"""แม่แบบสัญญาจ้างเหมาช่วง: ตัวแปรอยู่ consbiz/subcontract_terms.py การแทนค่า/หน้าเอกสารอยู่ consbiz/contract_terms.py"""

from frappe.model.document import Document


class SubcontractAgreementTemplate(Document):
	def validate(self):
		from consbiz.contract_terms import validate_template

		validate_template(self, "subcontract")
