// params.name (จากการแจ้งเตือน): หาใบนั้นหลังโหลดรายการครั้งแรก ไม่เจอ = บอกว่าพิจารณาไปแล้ว
import { watch } from "vue";
import { state, toast } from "../api.js";
import { inbox, items_of } from "./inbox.js";

export function use_opened(name, found) {
	if (!name) return;
	const stop = watch(
		() => !inbox.loading.pending && inbox.pending,
		(ready) => {
			if (!ready) return;
			stop();
			const item = items_of("pending").find((i) => i.row.name === name || i.row.people?.some((p) => p.name === name));
			if (item) found(item);
			else if (state.route.params.name === name) toast("ใบนี้พิจารณาไปแล้ว หรือไม่ได้รอคุณอนุมัติ", "warning");
		},
		{ flush: "post" }
	);
}
