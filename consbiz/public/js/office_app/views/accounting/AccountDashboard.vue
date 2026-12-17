<template>
	<div>
		<TopBar title="ภาพรวมบัญชี" />
		<div class="ss-content">
			<ListHead @refresh="load"><template #lead><h2 class="ss-section-title">ภาพรวมบัญชี</h2></template><template #tools><ProjectFilter /></template></ListHead>
			<LoadError v-if="failed" title="โหลดภาพรวมไม่สำเร็จ" @retry="load" />
			<Skeleton v-else-if="!data" />
			<template v-for="s in data" :key="s.currency">
				<!-- การ์ดตัวเลขชุดเดียวกับ Dashboard โครงการ (KpiCard) -->
				<div class="ss-kcards summary-grid">
					<KpiCard
						v-for="c in cards(s)"
						:key="c.view + c.label"
						:label="c.label"
						:value="c.value"
						:unit="c.unit"
						:note="c.note"
						:icon="c.icon"
						:tone="c.tone"
						:meter="c.meter"
						:zero="c.zero"
						:alert="c.alert"
						clickable
						@click="go(c.view, c.params)"
					/>
				</div>
				<Empty v-if="!cards(s).length" icon="file" title="ไม่มีข้อมูลบัญชีที่เปิดดูได้" />
				<section v-if="s.si || s.pi" class="ss-card">
					<h2 class="ss-section-title">อายุหนี้ <small>หน่วย: {{ unit_of(s) }}</small></h2>
					<p v-if="!Number(s.si?.amount) && !Number(s.pi?.amount)" class="ss-muted aging-empty">ไม่มีลูกหนี้/เจ้าหนี้คงค้าง</p>
					<table v-else class="ss-table aging"><thead><tr><th>ระยะเวลา</th><th v-if="s.si" class="is-num">ลูกหนี้</th><th v-if="s.pi" class="is-num">เจ้าหนี้</th></tr></thead>
						<tbody><tr v-for="(label,i) in buckets" :key="label"><td>{{ label }}</td><td v-if="s.si" class="is-num" :class="{ 'is-zero': !Number(s.si.buckets[i]) }">{{ money(s.si.buckets[i]) }}</td><td v-if="s.pi" class="is-num" :class="{ 'is-zero': !Number(s.pi.buckets[i]) }">{{ money(s.pi.buckets[i]) }}</td></tr></tbody>
						<tfoot><tr><th>รวม</th><th v-if="s.si" class="is-num">{{ money(s.si.amount) }}</th><th v-if="s.pi" class="is-num">{{ money(s.pi.amount) }}</th></tr></tfoot>
					</table>
				</section>
				<div v-if="s.receipts" class="recent-grid">
					<section v-for="(label,key) in {receipts:'รับชำระล่าสุด',payments:'จ่ายชำระล่าสุด'}" :key="key" class="ss-card">
						<h2 class="ss-section-title">{{ label }}</h2>
						<table v-if="s[key].length" class="ss-table ss-table--list"><thead><tr><th>เอกสาร / คู่ค้า</th><th class="is-num">ยอด</th><th class="col-modified"></th></tr></thead>
							<tbody><tr v-for="r in s[key]" :key="r.name" tabindex="0" @click="payment(key,r)" @keydown.enter="payment(key,r)">
								<td><b>{{ r.name }}</b><small>{{ r.party_name || r.party }}</small></td>
								<td class="is-num">{{ money(r.amount) }}<small>{{ thai_date(r.posting_date,{year:true}) }}</small></td>
								<ModifiedCell :value="r.modified" :row="r" />
							</tr></tbody>
						</table>
						<Empty v-else icon="list" title="ไม่มีรายการ" />
					</section>
				</div>
			</template>
		</div>
	</div>
</template>

<script setup>
import { currency_unit, go, money, thai_date } from "../../../shared/api.js";
import KpiCard from "../../../shared/components/KpiCard.vue";
import ListHead from "../../../shared/components/ListHead.vue";
import TopBar from "../../../shared/components/TopBar.vue";
import Empty from "../../../shared/components/Empty.vue";
import LoadError from "../../../shared/components/LoadError.vue";
import Skeleton from "../../../shared/components/Skeleton.vue";
import ModifiedCell from "../../../shared/components/ModifiedCell.vue";
import ProjectFilter from "../../../shared/docs/ProjectFilter.vue";
import { report_scope, use_report } from "./report_data.js";
const { data, failed, load } = use_report("consbiz.account_dashboard.dashboard", report_scope);
const buckets = ["ยังไม่ถึงกำหนด", "1–30 วัน", "31–60 วัน", "61–90 วัน", "เกิน 90 วัน"];
const unit_of = (s) => currency_unit(s.currency);
function card(label, view, amount, extra = {}) {
	return { label, view, value: money(amount), zero: !Number(amount), alert: Number(amount) < 0, ...extra };
}
function cards(s) {
	const unit = unit_of(s);
	const rows = [];
	for (const [key, label, icon] of [["si", "ลูกหนี้คงค้าง", "receive"], ["pi", "เจ้าหนี้คงค้าง", "issue"]]) {
		const n = s[key];
		if (!n) continue;
		rows.push(
			card(label, "acc-" + key, n.amount, {
				icon,
				tone: n.overdue ? "rose" : "blue",
				unit: n.count ? `${unit} · ${n.count} ใบ` : unit,
				meter: n.count && n.overdue ? (100 * n.overdue) / n.count : null,
				note: !n.count ? "ไม่มีค้าง" : n.overdue ? `เกินกำหนด ${n.overdue} ใบ` : "ยังไม่ถึงกำหนดทั้งหมด",
				params: { filter: "todo" },
			})
		);
	}
	if ("bank" in s) rows.push(card("เงินในบัญชีธนาคาร", "acc-bank-accounts", s.bank, { icon: "building", tone: "teal", unit, note: "ทุกบัญชีของบริษัท" }));
	for (const [key, label, side] of [["receipts_waiting", "เช็ครับรอผ่าน", "in"], ["payments_waiting", "เช็คจ่ายรอผ่าน", "out"]]) {
		const n = s[key];
		if (n)
			rows.push(
				card(label, "acc-cheques-" + side, n.amount, {
					icon: "ticket",
					tone: "amber",
					unit: n.count ? `${unit} · ${n.count} ฉบับ` : unit,
					note: n.count ? "ยังไม่ผ่านธนาคาร" : "ไม่มีรอผ่าน",
					params: { tab: "waiting" },
				})
			);
	}
	for (const [side, label] of [["in", "เงินประกันค้างรับ"], ["out", "เงินประกันค้างจ่าย"]]) {
		const amount = s["retention_" + side];
		if ("retention_" + side in s)
			rows.push(card(label, "acc-retention-" + side, amount, { icon: "wallet", tone: "blue", unit, note: amount ? "ยังไม่คืน" : "ไม่มีค้าง", params: { tab: "all" } }));
	}
	if ("vat" in s)
		rows.push(
			card("ภาษีขาย − ภาษีซื้อ เดือนนี้", "acc-sales-tax", s.vat, {
				icon: "calculator",
				tone: "teal",
				unit,
				note: s.vat < 0 ? "ภาษีซื้อมากกว่า (ขอคืน/ยกไป)" : "ประมาณการภาษีที่ต้องชำระ",
				alert: false,
				params: { tab: "month" },
			})
		);
	if ("to_issue" in s)
		rows.push({
			label: "หัก ณ ที่จ่ายรอออกหนังสือ",
			icon: "file",
			tone: s.to_issue ? "amber" : "green",
			view: "acc-payments",
			value: s.to_issue,
			zero: !s.to_issue,
			unit: "ฉบับ",
			note: s.to_issue ? "จ่ายชำระที่ยังไม่ออก 50 ทวิ" : "ออกครบแล้ว",
			params: { tab: "wht" },
		});
	return rows;
}
const payment = (key,r) => go("acc-payment",{kind:"acc-"+key,name:r.name});
</script>
<style scoped>
.recent-grid{display:grid;gap:var(--ss-space-4);grid-template-columns:repeat(3,minmax(0,1fr))}
.summary-grid{margin-bottom:var(--ss-space-4)}
.recent-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
.ss-section-title small{font-size:var(--ss-fs-sm);font-weight:500;color:var(--ss-muted)}
.aging{width:100%}
.aging .is-zero{color:var(--ss-muted)}
.aging-empty{margin:0}
@media(max-width:767px){.recent-grid{grid-template-columns:1fr}}
</style>
