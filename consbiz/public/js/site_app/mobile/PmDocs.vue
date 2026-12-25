<!-- เอกสารโครงการบนมือถือ: แท็บชนิดเอกสาร → แถว m = ข้อมูลจาก views/pm/PmDocs.vue -->
<template>
	<div class="m-page">
		<ListState :loading="m.data === null && !m.failed" :ready="m.data !== null" :failed="m.failed" :empty="m.data === false || !m.tabs.length" icon="layers" :title="m.data === false ? 'โครงการนี้ยังไม่มีแผนงาน' : 'ไม่มีเอกสารที่เปิดดูได้'" @retry="m.load">
			<div class="m-tabrow"><div class="m-tabs" role="tablist" aria-label="ชนิดเอกสาร"><button v-for="t in m.tabs" :key="t.value" type="button" role="tab" class="ss-tab-jump" :aria-selected="m.tab === t.value" :class="{ 'is-active': m.tab === t.value }" @click="m.tab = t.value">{{ t.label }}<span v-if="t.count">{{ t.count }}</span></button></div></div>
			<div class="m-list">
				<div v-if="!m.active" class="m-rows"><a v-for="r in links" :key="r.label" class="m-row m-todo" :href="r.href"><Icon :name="r.icon" :size="21" /><span><b>{{ r.label }}</b><small>{{ r.note }}</small></span><Icon name="external" :size="17" /></a></div>
				<template v-else>
					<FindBox v-if="m.rows?.length > 8 || m.txt" :model-value="m.txt" label="เลขที่ หรือเรื่อง" @update:model-value="m.txt = $event" />
					<ListState class="st-gap" :loading="m.rows === null && !m.rows_failed" :ready="m.rows !== null" :failed="m.rows_failed" :empty="!m.shown_rows.length" :icon="m.txt ? 'search' : m.active.icon" :title="m.txt ? 'ไม่พบรายการ' : `ยังไม่มี${m.active.label}`" @retry="m.load_rows">
						<div class="m-rows st-gap"><button v-for="r in m.shown_rows" :key="r.name" type="button" class="m-row m-todo" @click="m.open_row(r)"><span><b>{{ r.title || m.long_date(r.date) || r.name }}</b><small>{{ [r.name !== r.title && r.name, m.active.sub?.(r)].filter(Boolean).join(" · ") }}</small><small>{{ m.active.chips(r).map((c) => c.text).filter(Boolean).join(" · ") }}</small></span><em v-if="r.status_label" class="m-status" :class="`is-${r.status_tone}`">{{ r.status_label }}</em></button></div>
						<a v-if="m.item?.count > m.rows.length" class="m-more" :href="m.list_url(m.item)">แสดง {{ m.rows.length }} จาก {{ m.item.count }} ดูทั้งหมดในระบบเต็ม</a>
					</ListState>
				</template>
			</div>
		</ListState>
		<CreateFab v-if="m.can_create" :key="m.tab" :label="`สร้าง${m.active.label}`" :options="[{ key: 'new', onclick: m.create }]" />
	</div>
</template>

<script setup>
import { computed } from "vue";
import Icon from "../../shared/components/Icon.vue";
import CreateFab from "../../shared/mobile/CreateFab.vue";
import FindBox from "./FindBox.vue";
import ListState from "./ListState.vue";

const props = defineProps({ m: { type: Object, required: true } });
const links = computed(() => [
	...props.m.plan_items.map((i) => ({ label: i.label, note: i.count ? "เปิดดูแผน (ระบบเต็ม)" : "ยังไม่ได้สร้าง", icon: i.doctype === "Construction Resource Plan" ? "users" : "cart", href: props.m.plan_url(i) })),
	...(props.m.data.reports || []).map((r) => ({ label: r.label, note: r.description, icon: "trending", href: `/app/query-report/${encodeURIComponent(r.name)}?construction_management=${encodeURIComponent(props.m.data.construction_management)}` })),
]);
</script>
