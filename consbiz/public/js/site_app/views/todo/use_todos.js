// โหลดงานที่ผู้ใช้เห็นได้ + คำสั่งที่ใช้ร่วมกันของหน้าวันนี้และหน้าทั้งหมด
import { inject, onMounted, ref } from "vue";
import { call, show_error, toast } from "../../../shared/api.js";
import { act, API, finish } from "./todo.js";

export function use_todos(args = () => ({})) {
	const reload_summary = inject("reload_summary");
	const data = ref(null);
	const loading = ref(true);
	const failed = ref(false);

	async function load() {
		loading.value = true;
		failed.value = false;
		try {
			data.value = await call(`${API}get_todos`, args());
		} catch (error) {
			failed.value = !data.value;
			show_error(error);
		} finally {
			loading.value = false;
		}
	}
	const refresh = () => Promise.all([load(), reload_summary("todo")]);
	onMounted(refresh);

	const user = (id) => data.value?.users[id] || id || "?";
	async function done(row) {
		try {
			if (await finish(row, user(row.assigned_by))) {
				toast("บันทึกแล้ว", "success");
				await refresh();
			}
		} catch (error) {
			show_error(error);
			load();
		}
	}
	async function set_status(row, action, note) {
		try {
			await act("set_status", { name: row.name, action, note });
			await refresh();
			return true;
		} catch (error) {
			show_error(error);
			load();
			return false;
		}
	}
	return { data, loading, failed, load, refresh, user, done, set_status };
}
