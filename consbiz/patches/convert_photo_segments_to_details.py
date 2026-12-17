"""รูปถ่ายรายงานประจำวันเดิมที่ระบุช่วง (Daily Report Photo.segment) -> แถวงานย่อย (Daily Work Detail) ผูกด้วย detail_key
ชื่อช่วงเดิมเป็น STA ของงานย่อยนั้น (ไม่มีชื่องานย่อย) ผ่านได้ซ้ำ (ไม่มี segment แล้วไม่ทำอะไร)"""

import frappe


def execute():
	if not frappe.db.has_column("Daily Report Photo", "segment"):
		return
	rows = frappe.db.sql(
		"select name, parent, wbs, segment from `tabDaily Report Photo` where parenttype = 'Daily Report' "
		"and ifnull(segment, '') != '' and ifnull(detail_key, '') = '' order by parent, idx",
		as_dict=True,
	)
	keys = {}
	for row in rows:
		pair = (row.parent, row.wbs, row.segment.strip())
		if pair not in keys:
			keys[pair] = frappe.generate_hash(length=10)
			idx = (frappe.db.count("Daily Work Detail", {"parent": row.parent, "parenttype": "Daily Report"})) + 1
			frappe.get_doc(
				{
					"doctype": "Daily Work Detail",
					"parent": row.parent,
					"parenttype": "Daily Report",
					"parentfield": "details",
					"idx": idx,
					"wbs": row.wbs,
					"remarks": sta_note(row.segment),
					"key": keys[pair],
				}
			).db_insert()
		frappe.db.set_value("Daily Report Photo", row.name, "detail_key", keys[pair], update_modified=False)


def sta_note(segment):
	"""ช่วงที่เป็นตัวเลข (1+045 - 1+025) เติม "STA " ให้อ่านรู้ว่าเป็นช่วงสถานี (งานย่อยเก็บเป็นหมายเหตุ)"""
	text = segment.strip()
	return f"STA {text}" if text[:1].isdigit() else text
