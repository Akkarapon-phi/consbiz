// ตัวกรองละเอียด: แถว {field, op, value} (consbiz/advanced_filter.py)
export const OP_LABELS = {
	"=": "เท่ากับ",
	"!=": "ไม่เท่ากับ",
	like: "มีคำว่า",
	"not like": "ไม่มีคำว่า",
	">": "มากกว่า",
	"<": "น้อยกว่า",
	">=": "ตั้งแต่",
	"<=": "ไม่เกิน",
	between: "อยู่ระหว่าง",
	set: "มีค่า",
	notset: "ว่าง",
};

export const blank_row = () => ({ field: "name", op: "like", value: "" });

export const no_value = (op) => op === "set" || op === "notset";

// แถวที่กรอกครบ (ส่งให้ server)
export function complete_rows(rows) {
	return rows.filter((r) => {
		if (no_value(r.op)) return true;
		if (r.op === "between") return Array.isArray(r.value) && !!r.value[0] && !!r.value[1];
		return r.value !== "" && r.value !== null && r.value !== undefined;
	});
}
