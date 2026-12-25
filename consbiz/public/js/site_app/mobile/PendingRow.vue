<!-- ใบที่รอรับ 1 แถว: ผู้ขาย / ของในใบ / เลขที่ + ป้ายกำหนดส่ง -->
<template>
	<button type="button" class="m-row m-todo" @click="go('receive-form', { doctype: d.doctype, name: d.name })">
		<span><b>{{ d.party || d.name }}</b><small class="st-one st-ink">{{ names_text(d.items) }}</small><small>{{ d.name }}{{ d.employer ? " · ผู้ว่าจ้างจัดหา" : d.progress ? ` · รับแล้ว ${Math.round(d.progress)}%` : "" }}</small></span>
		<em v-if="tag" class="m-status" :class="tag.tone">{{ tag.label }}</em>
	</button>
</template>

<script setup>
import { computed } from "vue";
import { go } from "../../shared/api.js";
import { due_tag, names_text } from "./store.js";

const props = defineProps({ d: { type: Object, required: true } });
const tag = computed(() => due_tag(props.d.schedule_date));
</script>
