<template>
	<div>
		<TopBar title="รายงานบัญชี" />
		<div class="ss-content">
			<ListHead title="รายงานบัญชี" :count="total_count" />
			<div v-if="groups.length" class="ar-groups">
				<section v-for="group in groups" :key="group.title" class="ss-card ar-group">
					<h2 class="ss-section-title">{{ group.title }}</h2>
					<div class="ar-grid">
						<component
							:is="item.href ? 'a' : 'button'"
							v-for="item in group.items"
							:key="item.key"
							:href="item.href || undefined"
							:target="item.href ? '_blank' : undefined"
							:rel="item.href ? 'noopener noreferrer' : undefined"
							:type="item.href ? undefined : 'button'"
							class="ar-item"
							@click="item.href ? undefined : open_item(item)"
						>
							<span class="ar-icon"><Icon :name="item.icon" :size="18" /></span>
							<span class="ar-meta">
								<b>{{ item.label }}</b>
								<small>{{ item.desc }}</small>
								<small v-if="item.href && !wide" class="ss-card-meta">เปิดในระบบหลัก (แท็บใหม่)</small>
							</span>
							<Icon :name="item.href ? 'external' : 'chevron-right'" :size="15" class="ar-arrow" />
						</component>
					</div>
				</section>
			</div>
			<Empty v-else icon="list" title="ไม่มีรายงานที่เปิดได้" text="ติดต่อผู้ดูแลระบบเพื่อขอสิทธิ์ดูรายงาน" />
		</div>
	</div>
</template>

<script setup>
import { computed } from "vue";
import Empty from "../../../shared/components/Empty.vue";
import Icon from "../../../shared/components/Icon.vue";
import ListHead from "../../../shared/components/ListHead.vue";
import TopBar from "../../../shared/components/TopBar.vue";
import { boot, go } from "../../../shared/api.js";
import { use_wide } from "../../../shared/table.js";

const wide = use_wide();

const query_report_url = (name) => `/app/query-report/${encodeURIComponent(name)}`;

const TAX_ITEMS = {
	sales: { label: "รายงานภาษีขาย", desc: "สรุปใบกำกับภาษีขายรายเดือนและส่งออก Excel", icon: "file", view: "acc-sales-tax" },
	purchase: { label: "รายงานภาษีซื้อ", desc: "สรุปใบกำกับภาษีซื้อรายเดือนและส่งออก Excel", icon: "file", view: "acc-purchase-tax" },
	wht: { label: "รายงานภาษีหัก ณ ที่จ่าย", desc: "สรุป ภ.ง.ด.3 / ภ.ง.ด.53 รายเดือน", icon: "file", view: "acc-wht" },
};

const CONSTRUCTION_REPORTS = [
	{ key: "boq_actual", report: "BOQ vs Actual Cost", label: "BOQ เทียบต้นทุนจริง", desc: "เปรียบเทียบมูลค่า BOQ กับสั่งซื้อและจ่ายจริงรายโครงการ", icon: "calculator" },
	{ key: "subcontract", report: "Subcontract Summary", label: "สรุปสัญญาจ้างเหมาช่วง", desc: "มูลค่าสัญญา งานเพิ่ม เบิกงวด คงเหลือ และเงินประกัน", icon: "clipboard" },
	{ key: "retention_aging", report: "Retention Aging", label: "อายุเงินประกันผลงาน", desc: "แยกช่วงครบกำหนดและเกินกำหนดฝั่งรับ-จ่าย", icon: "shield" },
	{ key: "saraban_sla", report: "Saraban Response SLA", label: "ติดตามกำหนดตอบหนังสือเข้า", desc: "รายการหนังสือเข้าใกล้ครบกำหนดและเกินกำหนด", icon: "mail" },
	{ key: "evm", report: "Construction Earned Value", label: "มูลค่างานที่ทำได้ (EV)", desc: "เทียบแผนงาน ต้นทุน และความก้าวหน้า", icon: "trending" },
	{ key: "stock", report: "Project Stock Summary", label: "สรุปสต็อกรายโครงการ", desc: "ยอดวัสดุคงเหลือแยกตามคลังโครงการ", icon: "package" },
	{ key: "concrete", report: "Concrete Usage Summary", label: "สรุปการใช้คอนกรีต", desc: "เทียบแผนกับปริมาณเทจริงรายโครงการ", icon: "truck" },
	{ key: "borrow", report: "Borrowed Equipment Outstanding", label: "อุปกรณ์ยืมค้างคืน", desc: "รายการอุปกรณ์ที่ยังไม่ส่งคืน", icon: "wrench" },
];

const groups = computed(() => {
	const acc = boot.accounting || {};
	const allowed = new Set(acc.reports || []);
	const out = [];

	const tax = Object.entries(TAX_ITEMS)
		.filter(([key]) => allowed.has(key))
		.map(([key, item]) => ({ key, ...item }));
	if (tax.length) out.push({ title: "รายงานภาษีในแอป", items: tax });

	const ledger = [];
	if (acc["acc-general-ledger"]) {
		ledger.push({ key: "gl", label: "บัญชีแยกประเภท", desc: "ดูผังบัญชีและรายการเคลื่อนไหวรายบัญชี", icon: "layers", view: "acc-general-ledger" });
	}
	if (acc["acc-wht-received"]) {
		ledger.push({ key: "wht_in", label: "ภาษีถูกหัก ณ ที่จ่าย", desc: "ติดตามหนังสือรับรองที่ได้รับจากลูกค้า", icon: "file", view: "acc-wht-received" });
	}
	if (acc["acc-dashboard"] !== false) {
		ledger.push({ key: "dash", label: "ภาพรวมบัญชี", desc: "สรุปยอดรับ-จ่ายและรายการค้าง", icon: "home", view: "acc-dashboard" });
	}
	if (ledger.length) out.push({ title: "บัญชีและการเงิน", items: ledger });

	if (boot.desk) {
		out.push({
			title: "รายงานงานก่อสร้างและสารบรรณ (ระบบเต็ม)",
			items: CONSTRUCTION_REPORTS.map((r) => ({ ...r, href: query_report_url(r.report) })),
		});
	}
	return out;
});

const total_count = computed(() => groups.value.reduce((sum, g) => sum + g.items.length, 0));

function open_item(item) {
	if (item.view) go(item.view);
}
</script>
