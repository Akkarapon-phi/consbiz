<!-- ยืนยันลบเอกสารผ่าน ConfirmDialog (ask(), ตกลง 2026-12-20) คง interface เดิมให้ทุกหน้าดูเอกสาร -->
<template><span v-if="false"></span></template>

<script setup>
import { ref, watch } from "vue";
import { ask, post, show_error, toast } from "../api.js";

const props = defineProps({
	open: Boolean,
	label: { type: String, default: "เอกสาร" },
	name: { type: String, default: "" },
	method: { type: String, required: true },
	args: { type: Object, required: true },
});
const emit = defineEmits(["close", "deleted"]);
const busy = ref(false);

watch(
	() => props.open,
	async (open) => {
		if (!open || busy.value) return;
		const ok = await ask(`ลบ ${props.name} ถาวร ย้อนกลับไม่ได้`, {
			title: `ลบ${props.label}?`,
			ok: "ยืนยันลบ",
			danger: true,
		});
		if (!ok) {
			emit("close");
			return;
		}
		busy.value = true;
		try {
			await post(props.method, props.args);
			toast(`ลบ ${props.name} แล้ว`, "success");
			emit("close");
			emit("deleted");
		} catch (error) {
			show_error(error);
			emit("close");
		} finally {
			busy.value = false;
		}
	}
);
</script>
