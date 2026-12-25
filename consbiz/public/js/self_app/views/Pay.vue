<!-- เงินเดือน (ตกลง 2026-11-17, เดิมหน้า สลิป): ค่าจ้างปัจจุบัน + ที่จะปรับ (Salary Structure Assignment ที่ยังไม่ถึงวัน)
     เงินได้สะสม / ประกันสังคมสะสมของปี (สลิปที่ยืนยันแล้ว) + รายการสลิป กดแล้วดูรายรับ/รายการหัก + PDF
     ปุ่มตา = ซ่อนตัวเลข (จำในเครื่อง) API consbiz.self_home.get_pay / self_service.get_slip -->
<template>
	<div>
		<TopBar title="เงินเดือน" no_project>
			<template #actions>
				<button type="button" class="ss-icon-btn" :aria-label="hidden ? 'แสดงตัวเลข' : 'ซ่อนตัวเลข'" @click="toggle_hidden">
					<Icon :name="hidden ? 'eye' : 'ban'" :size="20" />
				</button>
				<button
					type="button"
					class="ss-icon-btn"
					:class="{ 'is-spinning': loading }"
					aria-label="โหลดใหม่"
					@click="load"
				>
					<Icon name="refresh" :size="20" />
				</button>
			</template>
		</TopBar>

		<div class="ss-content">
			<Skeleton v-if="data === null" :rows="3" />
			<template v-else>
				<section class="ss-card ss-pay-hero">
					<span class="ss-pay-label">เงินเดือนปัจจุบัน</span>
					<b class="ss-pay-amount">{{ data.current ? amount(data.current.base) : "—" }}<small v-if="data.current"> บาท/เดือน</small></b>
					<span v-if="data.current" class="ss-pay-meta">
						ตั้งแต่ {{ thai_date(data.current.from_date, { year: true }) }}
						<template v-if="data.previous && !hidden">
							· ปรับจาก {{ money(data.previous.base) }} ({{ change_text(data.current.base - data.previous.base) }})
						</template>
					</span>
					<span v-else class="ss-pay-meta">ยังไม่มีข้อมูลค่าจ้าง ติดต่อฝ่ายบุคคล</span>
				</section>

				<div v-for="u in data.upcoming" :key="u.from_date" class="ss-card ss-card--row ss-pay-upcoming">
					<span class="ss-avatar tone-blue"><Icon name="trending" :size="18" /></span>
					<span class="ss-card-main">
						<span class="ss-card-title">ปรับเงินเดือนเป็น {{ amount(u.base) }} บาท</span>
						<span class="ss-card-meta">มีผล {{ thai_date(u.from_date, { year: true }) }}<template v-if="!hidden"> · {{ change_text(u.change) }}</template></span>
					</span>
				</div>

				<h2 class="ss-section-title">สะสมปี {{ data.year + 543 }}</h2>
				<div class="ss-kcards">
					<KpiCard
						label="เงินได้สะสม"
						:value="amount(data.ytd.gross, true)"
						icon="wallet"
						tone="green"
						:note="`${data.ytd.slips} งวด`"
						:zero="!data.ytd.gross"
					/>
					<KpiCard
						label="รับสุทธิสะสม"
						:value="amount(data.ytd.net, true)"
						icon="receive"
						tone="green"
						:zero="!data.ytd.net"
					/>
					<KpiCard
						label="ประกันสังคมสะสม"
						:value="amount(data.ytd.sso, true)"
						icon="shield"
						tone="teal"
						:zero="!data.ytd.sso"
					/>
				</div>
				<p class="ss-note">
					ประกันสังคมที่หักในระบบทั้งหมด {{ amount(data.sso_total) }} บาท
					<template v-if="data.last_year.slips"> · ปี {{ data.year + 542 }} เงินได้ {{ amount(data.last_year.gross) }} บาท</template>
					· นายจ้างสมทบอีกเท่ากัน
				</p>

				<h2 class="ss-section-title">สลิปเงินเดือน</h2>
				<Empty
					v-if="!data.slips.length"
					icon="file"
					title="ยังไม่มีสลิปเงินเดือน"
					text="สลิปจะแสดงเมื่อฝ่ายบุคคลออกสลิปของงวดนั้นแล้ว"
				/>
				<div v-else class="ss-list">
					<button
						v-for="(row, i) in data.slips"
						:key="row.name"
						type="button"
						class="ss-card ss-card--row"
						:style="{ '--i': i }"
						@click="open(row)"
					>
						<span class="ss-avatar tone-green"><Icon name="file" :size="18" /></span>
						<span class="ss-card-main">
							<span class="ss-card-title">{{ period(row) }}</span>
							<span class="ss-card-meta">จ่าย {{ thai_date(row.posting_date, { year: true }) }}</span>
						</span>
						<span class="ss-qty"><b>{{ amount(row.rounded_total || row.net_pay) }}</b><small>บาท</small></span>
					</button>
				</div>
			</template>
		</div>

		<SlipSheet :slip="slip" :period="period" @close="slip = null" />
	</div>
</template>

<script setup>
import Icon from "../../shared/components/Icon.vue";
import KpiCard from "../../shared/components/KpiCard.vue";
import TopBar from "../../shared/components/TopBar.vue";
import Skeleton from "../../shared/components/Skeleton.vue";
import Empty from "../../shared/components/Empty.vue";
import SlipSheet from "./SlipSheet.vue";
import { money, thai_date } from "../../shared/api.js";
import { use_pay } from "../pay.js";

const { data, hidden, toggle_hidden, amount, change_text, loading, slip, period, load, open } = use_pay();
</script>
