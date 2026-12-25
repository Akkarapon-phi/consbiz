<!-- หน้าหลักของหมวดจัดซื้อ / ขาย (ชุดเดียวกัน ข้อมูลจาก site_docs.get_summary)
     หมวดของออฟฟิศ (purchase/sales) ใช้ชุดเอกสารตาม sections[].docs -->
<template>
	<PurchaseDashboard v-if="lab_on && family === 'buy'" />
	<SalesDashboard v-else-if="lab_on" />
	<div v-else>
		<Hero />

		<div class="ss-content">
			<!-- ตัวเลขพร้อมบริบท (DESIGN.md กฎข้อ 6): ป้าย → ตัวเลข → แถบจากข้อมูลจริง (ถ้ามีตัวหาร) → บริบท
			     ค่า 0 = ตัวจาง ใช้ KpiCard ชุดเดียวกับ Dashboard โครงการ ไม่มีกล่องเอกสารซ้ำกับเมนู -->
			<LoadError v-if="failed" title="โหลดตัวเลขสรุปไม่สำเร็จ" @retry="retry" />
			<div v-else class="ss-kcards">
				<KpiCard
					v-for="s in stats"
					:key="s.key"
					:label="s.label"
					:value="loading ? '…' : s.value"
					:unit="!loading && !s.zero ? s.unit : ''"
					:note="loading ? '' : s.meta"
					:icon="s.icon"
					:tone="s.alert ? 'rose' : s.zero ? 'gray' : s.tone"
					:meter="!loading && s.meter != null ? Math.min(100, Math.max(0, s.meter)) : undefined"
					:meter_tone="s.meter_tone || 'brand'"
					:zero="!loading && s.zero"
					:alert="!loading && s.alert"
					clickable
					@click="go(s.view, { filter: s.filter || 'todo' })"
				/>
			</div>

			<p v-if="drafts.count" class="ss-home-note">
				<Icon name="pen" :size="14" :stroke="2" />
				ร่าง {{ drafts.count }} ฉบับ ยังไม่ได้ส่ง
				<button type="button" class="ss-link" @click="go(drafts.kind, { filter: 'draft' })">ดูร่าง</button>
			</p>

			<template v-for="block in lists" :key="block.title">
				<template v-if="block.rows?.length">
					<h2 class="ss-section-title">
						{{ block.title }}
						<button type="button" class="ss-link" @click="go(block.view, { filter: 'todo' })">
							ดูทั้งหมด
						</button>
					</h2>
					<div class="ss-list">
						<DocCard
							v-for="(row, i) in block.rows"
							:key="row.name"
							:row="row"
							:kind="row.kind"
							:i="i"
						/>
					</div>
				</template>
			</template>
		</div>
	</div>
</template>

<script setup>
import { computed, inject, onMounted, watch } from "vue";
import Icon from "../components/Icon.vue";
import KpiCard from "../components/KpiCard.vue";
import Hero from "../components/Hero.vue";
import LoadError from "../components/LoadError.vue";
import DocCard from "./DocCard.vue";
import PurchaseDashboard from "../mobile/PurchaseDashboard.vue";
import SalesDashboard from "../mobile/SalesDashboard.vue";
import { lab_on } from "../mobile/lab.js";
import { app } from "../app.js";
import { DOC_KINDS, can_doc, in_app } from "./kinds.js";
import { go, money, scope_key, state } from "../api.js";

const props = defineProps({ section: String });
defineEmits(["pick-project"]);
const reload_summary = inject("reload_summary");

const section = props.section || state.section;
// ชุดเอกสารของหมวด (ออฟฟิศ: purchase → buy, sales → sell)
const family = app.sections[section]?.docs || section;
const summary = computed(() => state.summaries[section]);
const loading = computed(() => !summary.value);
// โหลดครั้งแรกไม่สำเร็จ = ปุ่มลองใหม่ (มีตัวเลขเดิมของขอบเขตเดียวกันอยู่แล้ว = คงไว้)
const failed = computed(() => !summary.value && state.summary_failed[section]);
function retry() {
	delete state.summary_failed[section];
	reload_summary(section);
}
// เฉพาะชนิดที่แอปนี้ดูแล (หน้างาน = ใบขอซื้อ, ออฟฟิศ = ทุกชนิด)
const kinds = Object.entries(DOC_KINDS)
	.filter(([key, k]) => k.section === family && in_app(key) && can_doc(key))
	.map(([key, k]) => ({ key, ...k }));

// ร่างของชนิดที่แอปนี้ดูแล กดแล้วไปรายการร่างของชนิดแรกที่มีร่าง
const drafts = computed(() => {
	const by_kind = summary.value?.drafts_by_kind || {};
	const own = kinds.filter((k) => by_kind[k.key]);
	return { count: own.reduce((sum, k) => sum + by_kind[k.key], 0), kind: own[0]?.key };
});

const stats = computed(() => all_stats().filter((stat) => in_app(stat.view) && can_doc(stat.view)));

// จำนวนวันนับจากวันที่ (เอกสารเก่าสุดที่ค้าง)
function days_since(date) {
	if (!date) return 0;
	const [y, m, d] = date.split("-").map(Number);
	const now = new Date();
	return Math.max(0, Math.round((new Date(now.getFullYear(), now.getMonth(), now.getDate()) - new Date(y, m - 1, d)) / 86400000));
}
// รอทำ: นับใบ + เก่าสุดกี่วัน
function waiting(key, label, set, view) {
	const count = set?.count ?? 0;
	return {
		key,
		label,
		value: count,
		zero: !count,
		icon: "list",
		tone: "amber",
		unit: "ใบ",
		meta: count ? `เก่าสุด ${days_since(set.oldest)} วัน` : "ไม่มีค้าง",
		view,
	};
}
// ยอดค้างที่มีความคืบหน้า (% รับของ / ส่งมอบ ถ่วงด้วยยอด)
function in_progress(key, label, set, done_label, view) {
	const count = set?.count ?? 0;
	return {
		key,
		label,
		value: money(set?.amount, { short: true }),
		money: true,
		zero: !count,
		icon: "package",
		tone: "blue",
		unit: `บาท · ${count} ใบ`,
		meter: count ? set.progress || 0 : null,
		meta: count ? `${done_label}แล้ว ${Math.round(set.progress || 0)}%` : "ไม่มีค้าง",
		view,
	};
}
// ค้างจ่าย/ค้างรับ: บริบท = ยอดที่ยังไม่ถึงกำหนด
function unpaid(key, label, set, late, view) {
	const count = set?.count ?? 0;
	return {
		key,
		label,
		value: money(set?.amount, { short: true }),
		money: true,
		zero: !count,
		icon: "wallet",
		tone: "teal",
		unit: `บาท · ${count} ใบ`,
		meta: count
			? `ยังไม่ถึงกำหนด ${money((set.amount || 0) - (late?.amount || 0), { short: true })}`
			: "ไม่มีค้าง",
		view,
	};
}
function overdue(key, label, set, total, view) {
	const count = set?.count ?? 0;
	const share = total?.amount ? (100 * (set?.amount || 0)) / total.amount : 0;
	return {
		key,
		label,
		value: money(set?.amount, { short: true }),
		money: true,
		zero: !count,
		alert: !!count,
		icon: "alert",
		unit: `บาท · ${count} ใบ`,
		meter: count ? share : null,
		meter_tone: "rose",
		meta: count ? `${Math.round(share)}% ของยอดค้าง` : "ไม่มีเกินกำหนด",
		view,
	};
}
function all_stats() {
	const s = summary.value || {};
	if (family === "buy") {
		return [
			waiting("mr", "ขอซื้อ รอสั่งซื้อ", s.mr_todo, "mr"),
			in_progress("po", "สั่งซื้อ รอรับของ", s.po_receive, "รับของ", "po"),
			unpaid("pi", "ค้างจ่าย", s.pi_unpaid, s.pi_overdue, "pi"),
			overdue("overdue", "เกินกำหนดจ่าย", s.pi_overdue, s.pi_unpaid, "pi"),
		];
	}
	return [
		{ ...waiting("qtn", "เสนอราคา รอตอบรับ", s.qtn_open, "qtn"), icon: "file", tone: "blue", value: money(s.qtn_open?.amount, { short: true }), money: true, unit: `${s.qtn_open?.count ?? 0} ใบ` },
		in_progress("so", "สั่งขาย รอส่งมอบ/วางบิล", s.so_todo, "ส่งมอบ", "so"),
		unpaid("si", "ค้างรับ", s.si_unpaid, s.si_overdue, "si"),
		overdue("overdue", "เกินกำหนดรับ", s.si_overdue, s.si_unpaid, "si"),
	];
}

const lists = computed(() => all_lists().filter((block) => in_app(block.view)));
function all_lists() {
	const s = summary.value || {};
	return family === "buy"
		? [
				// PO ที่แก้ตามใบงานเพิ่ม ผรม. รอส่งฉบับใหม่ให้ผู้รับเหมา (ใครในฝ่ายจัดซื้อก็ส่งได้)
				{ title: "PO แก้ไขแล้ว รอส่งผู้รับเหมา", rows: s.po_resend, view: "po" },
				{ title: "ถึงกำหนดรับของ (7 วัน)", rows: s.due_soon, view: "po" },
				{ title: "ถึงกำหนดจ่าย (7 วัน)", rows: s.to_pay, view: "pi" },
		  ]
		: [
				{ title: "ใบเสนอราคาใกล้หมดอายุ", rows: s.expiring, view: "qtn" },
				{ title: "ถึงกำหนดรับเงิน (7 วัน)", rows: s.to_collect, view: "si" },
		  ];
}

// เปลี่ยนขอบเขต โครงการนี้/ทุกโครงการ: โหลดตัวเลขใหม่
watch(scope_key, () => {
	state.summaries[section] = null;
	reload_summary(section);
});
onMounted(() => {
	if (state.project || app.project_filter) reload_summary(section);
});
</script>
