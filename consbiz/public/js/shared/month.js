import { computed, ref } from "vue";
import { state } from "./api.js";

export function use_month_period({ max_current = false } = {}) {
	const now = new Date();
	const this_month = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`;
	const month = ref(
		/^\d{4}-\d{2}$/.test(state.route.params.month || "") ? state.route.params.month : this_month
	);
	const month_label = computed(() =>
		new Date(`${month.value}-01T00:00:00`).toLocaleDateString("th-TH-u-ca-buddhist", {
			month: "long",
			year: "numeric",
		})
	);
	function shift(step) {
		const d = new Date(`${month.value}-01T00:00:00`);
		d.setMonth(d.getMonth() + step);
		const next = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
		if (max_current && next > this_month) return;
		month.value = next;
	}
	return { this_month, month, month_label, shift };
}
