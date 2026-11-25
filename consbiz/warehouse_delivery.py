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


def get_warehouse_delivery(name, *, legacy=False):
	warehouse = frappe.db.get_value("Warehouse", name, WAREHOUSE_DELIVERY_FIELDS, as_dict=True) if name else None
	return warehouse_delivery(warehouse, legacy=legacy)
