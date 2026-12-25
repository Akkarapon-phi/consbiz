<!-- เงินเดือน (แอพพนักงาน): เงินเดือนปัจจุบัน (ซ่อนตัวเลขไว้ก่อน แตะรูปตาเพื่อดู) → ที่จะปรับ → สลิป → สะสมของปี -->
<template>
	<div>
		<TopBar title="เงินเดือน" back_to="self-me" no_project />
		<div class="m-page m-body sf-page">
			<Skeleton v-if="!data" :rows="5" />
			<template v-else>
				<section class="m-hero sf-pay">
					<span class="m-hero-label">เงินเดือนปัจจุบัน (บาท)</span>
					<strong class="m-hero-value ss-pay-amount">{{ data.current ? amount(data.current.base) : "–" }}</strong>
					<p class="sf-hero-note">{{ data.current ? `ตั้งแต่ ${thai_date(data.current.from_date, { year: true })}` : "ยังไม่มีข้อมูลค่าจ้าง ติดต่อฝ่ายบุคคล" }}<template v-if="data.current && data.previous && !hidden"><br />ปรับจาก {{ money(data.previous.base) }} {{ change_text(data.current.base - data.previous.base) }}</template></p>
					<button type="button" class="m-btn is-light" :aria-pressed="!hidden" @click="toggle_hidden"><Icon :name="hidden ? 'eye' : 'ban'" :size="20" />{{ hidden ? "แสดงตัวเลข" : "ซ่อนตัวเลข" }}</button>
				</section>
				<div v-for="u in data.upcoming" :key="u.from_date" class="m-alert is-green sf-flat"><Icon name="trending" :size="22" /><span><b>จะปรับเป็น {{ amount(u.base) }}</b><small>มีผล {{ thai_date(u.from_date, { year: true }) }}<template v-if="!hidden"> · {{ change_text(u.change) }}</template></small></span></div>
				<section>
					<h2 class="m-home-h">สลิปเงินเดือน</h2>
					<div v-if="data.slips.length" class="m-rows">
						<button v-for="r in data.slips" :key="r.name" type="button" class="m-row m-todo" @click="open(r)"><Icon name="file" :size="21" /><span><b>{{ period(r) }}</b><small>จ่าย {{ thai_date(r.posting_date, { year: true }) }}</small></span><b class="sf-num">{{ amount(r.rounded_total || r.net_pay) }}</b></button>
					</div>
					<div v-else class="m-empty"><i><Icon name="file" :size="26" /></i><b>ยังไม่มีสลิป</b><span>จะขึ้นที่นี่เมื่อฝ่ายบุคคลออกสลิปแล้ว</span></div>
				</section>
				<section>
					<h2 class="m-home-h">รวมทั้งปี {{ data.year + 543 }}</h2>
					<div class="m-card sf-facts"><dl class="m-pairs"><div v-for="f in year" :key="f[0]"><dt>{{ f[0] }}</dt><dd>{{ f[1] }}</dd></div></dl></div>
				</section>
			</template>
		</div>
		<SlipSheet :slip="slip" :period="period" @close="slip = null" />
	</div>
</template>

<script setup>
import { computed } from "vue";
import Icon from "../../shared/components/Icon.vue";
import Skeleton from "../../shared/components/Skeleton.vue";
import TopBar from "../../shared/components/TopBar.vue";
import SlipSheet from "../views/SlipSheet.vue";
import { money, thai_date } from "../../shared/api.js";
import { use_pay } from "../pay.js";

const { data, hidden, toggle_hidden, amount, change_text, slip, period, open } = use_pay();
const year = computed(() => {
	const d = data.value;
	const rows = [
		[`เงินได้ ${d.ytd.slips || 0} งวด`, amount(d.ytd.gross)],
		["รับสุทธิ", amount(d.ytd.net)],
		["ประกันสังคมที่หัก", amount(d.ytd.sso)],
		["ประกันสังคมสะสมทั้งหมด", amount(d.sso_total)],
	];
	if (d.last_year.slips) rows.push([`เงินได้ปี ${d.year + 542}`, amount(d.last_year.gross)]);
	return rows;
});
</script>
