import frappe

WAREHOUSE_DELIVERY_FIELDS = (
	"name",
	"warehouse_name",
	"address_line_1",
	"address_line_2",
	"city",
	"state",
	"pin",
	"mobile_no",
	"phone_no",
	"custom_map",
	"custom_receiver_primary",
	"custom_receiver_secondary",
)


def joined(*parts):
	return " ".join(str(part).strip() for part in parts if part and str(part).strip())


def warehouse_delivery(warehouse, *, legacy=False):
	"""ข้อมูลสถานที่จัดส่งจากคลัง ในรูปแบบเดียวกับใบสั่งซื้อ"""
	warehouse = warehouse or frappe._dict()
	place = [warehouse.address_line_1, warehouse.address_line_2, joined(warehouse.city, warehouse.state, warehouse.pin)]
	phones = []
	for number, receiver in (
		(warehouse.mobile_no, warehouse.custom_receiver_primary),
		(warehouse.phone_no, warehouse.custom_receiver_secondary),
	):
		if legacy:
			phones.append(joined(f"โทร. {number}" if number else "", f"( {receiver} )" if receiver else ""))
		else:
			phones.append(joined(number, f"({receiver})" if receiver else ""))
	if legacy:
		place.extend(phones)
	return frappe._dict(
		warehouse=warehouse.name,
		warehouse_name=warehouse.warehouse_name,
		place=[line for line in place if line],
		phone=" · ".join(phone for phone in phones if phone),
		custom_map=warehouse.custom_map,
	)


def get_warehouse_delivery(name, *, legacy=False, override=None):
	"""override = ข้อความสถานที่จัดส่งที่แก้เองในเอกสาร (บรรทัดแรก = ชื่อสถานที่ บรรทัดถัดไป = ที่อยู่/เบอร์โทร) ว่าง = ใช้ข้อมูลคลัง"""
	warehouse = frappe.db.get_value("Warehouse", name, WAREHOUSE_DELIVERY_FIELDS, as_dict=True) if name else None
	delivery = warehouse_delivery(warehouse, legacy=legacy)
	delivery.base_text = delivery_text(delivery)
	lines = override_lines(override)
	delivery.override = bool(lines)
	if lines:
		delivery.warehouse_name = lines[0]
		delivery.place = lines[1:]
		delivery.phone = ""
	return delivery


def override_lines(text):
	return [line.strip() for line in str(text or "").splitlines() if line.strip()]


def delivery_text(delivery):
	"""ข้อความตั้งต้นสำหรับแก้เอง: ชื่อสถานที่ ที่อยู่ และเบอร์โทร บรรทัดละรายการ"""
	phone = f"โทร {delivery.phone}" if delivery.phone and not delivery.get("override") else ""
	return "\n".join([line for line in [delivery.warehouse_name or delivery.warehouse, *delivery.place, phone] if line])


def get_doc_delivery(doc, *, legacy=False):
	return get_warehouse_delivery(
		doc.get("set_warehouse"), legacy=legacy, override=doc.get("custom_delivery_override")
	)
