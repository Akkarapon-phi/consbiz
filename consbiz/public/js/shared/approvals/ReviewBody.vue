<!-- รายละเอียดของเอกสารที่รออนุมัติ 1 ใบ (ไม่มีปุ่ม: ReviewBar.vue) ใช้ในหน้าอนุมัติทุกแบบจอ และ ApprovalSheet.vue
     item = to_item() review = use_review() history = ดูอย่างเดียว split = แบ่ง 2 คอลัมน์ (จอคอม: เอกสาร | ข้อมูลช่วยตัดสินใจ) -->
<template>
	<div class="ap-body" :class="{ 'is-split': split }">
		<div class="ap-main">
			<!-- ใบลา -->
			<template v-if="item.kind === 'leave'">
				<div class="ss-facts">
					<div class="ss-fact"><span>ประเภท</span><b>{{ item.row.leave_type }}</b></div>
					<div class="ss-fact"><span>วันที่</span><b>{{ leave_range(item.row) }}</b></div>
					<div class="ss-fact"><span>จำนวน</span><b>{{ days(item.row.total_leave_days) }} วัน</b></div>
					<div v-if="item.row.balance != null" class="ss-fact">
						<span>คงเหลือก่อนลา</span><b>{{ days(item.row.balance) }} วัน</b>
					</div>
					<div v-if="item.row.description" class="ss-fact"><span>เหตุผล</span><b>{{ item.row.description }}</b></div>
					<div class="ss-fact"><span>ส่งเมื่อ</span><b>{{ thai_date(item.row.posting_date, { year: true }) }}</b></div>
				</div>
				<div v-if="item.row.attachments?.length" class="ss-photos">
					<a
						v-for="f in item.row.attachments"
						:key="f.name"
						:href="f.url"
						:target="is_image(f.url || f.file_name) ? undefined : '_blank'"
						:rel="is_image(f.url || f.file_name) ? undefined : 'noopener noreferrer'"
						class="ss-photo"
						@click="open_attachment($event, f)"
					>
						<img :src="f.url" :alt="f.file_name" />
					</a>
				</div>
			</template>

			<DayOffReview v-else-if="item.kind === 'dayoff'" :row="item.row" :picks="review.picks" :history="history || !can_review" />

			<!-- ลงเวลา -->
			<template v-else-if="item.kind === 'checkin'">
				<div v-if="!item.row.manual" class="ss-selfie">
					<img v-if="item.row.has_selfie" :src="selfie_url(item.row.name)" alt="รูปเซลฟี่" />
					<div v-else class="ss-selfie-empty"><Icon name="camera" :size="28" /><span>ไม่มีรูปเซลฟี่</span></div>
				</div>
				<div class="ss-facts">
					<div class="ss-fact">
						<span>{{ item.row.log_type === "IN" ? "เข้างาน" : "ออกงาน" }}</span>
						<b>{{ thai_date(item.row.time, { year: true }) }} {{ time_of(item.row.time) }} น.</b>
					</div>
					<div class="ss-fact"><span>เหตุผล</span><b>{{ item.row.reason }}</b></div>
					<template v-if="!item.row.manual">
						<div v-if="item.row.distance != null" class="ss-fact">
							<span>ระยะจากจุดลงเวลา</span><b>{{ num(item.row.distance) }} ม.</b>
						</div>
						<div v-if="item.row.accuracy" class="ss-fact">
							<span>ความแม่นยำ GPS</span><b>±{{ num(item.row.accuracy) }} ม.</b>
						</div>
					</template>
					<div v-else class="ss-fact"><span>ประเภท</span><b>แจ้งลืมลงเวลาออก (ไม่มี GPS/รูป)</b></div>
					<div v-if="item.row.project" class="ss-fact"><span>โครงการ</span><b>{{ item.row.project }}</b></div>
					<div v-if="item.row.review_note" class="ss-fact"><span>หมายเหตุผู้ยืนยัน</span><b>{{ item.row.review_note }}</b></div>
				</div>
			</template>

			<!-- แจ้งมาทำงาน (Attendance Request) -->
			<template v-else-if="item.kind === 'attendance'">
				<div class="ss-facts">
					<div class="ss-fact"><span>ประเภท</span><b>{{ REQUEST_REASON[item.row.reason] || item.row.reason }}</b></div>
					<div class="ss-fact"><span>วันที่</span><b>{{ leave_range(item.row) }}</b></div>
					<div class="ss-fact"><span>รายละเอียด</span><b>{{ item.row.explanation }}</b></div>
					<div class="ss-fact"><span>ส่งเมื่อ</span><b>{{ thai_date(item.row.creation, { year: true }) }}</b></div>
					<div v-if="item.row.review_note" class="ss-fact"><span>เหตุผลของผู้พิจารณา</span><b>{{ item.row.review_note }}</b></div>
				</div>
				<p v-if="!history" class="ss-note">อนุมัติแล้วระบบบันทึกการเข้างาน (Attendance) ของวันที่แจ้งทันที</p>
			</template>

			<!-- ใบเบิก -->
			<template v-else-if="item.kind === 'advance'">
				<div class="ss-facts">
					<div class="ss-fact"><span>จำนวนเงิน</span><b>{{ money(item.row.advance_amount) }} บาท</b></div>
					<div class="ss-fact"><span>วัตถุประสงค์</span><b>{{ item.row.purpose }}</b></div>
					<div v-if="item.row.required_date" class="ss-fact">
						<span>ต้องการรับเงิน</span><b>{{ thai_date(item.row.required_date, { year: true }) }}</b>
					</div>
					<template v-if="item.row.advance_type === 'Salary Advance'">
						<div v-if="item.row.base_salary != null" class="ss-fact"><span>เงินเดือน</span><b>{{ money(item.row.base_salary) }}</b></div>
						<div v-if="item.row.limit_amount != null" class="ss-fact"><span>วงเงิน</span><b>{{ money(item.row.limit_amount) }}</b></div>
						<div v-if="history || !can_review" class="ss-fact"><span>หักคืน</span><b>{{ item.row.installments || 1 }} งวด</b></div>
					</template>
					<div v-if="item.row.approved_by" class="ss-fact"><span>ผู้อนุมัติ</span><b>{{ item.row.approved_by }}</b></div>
					<div v-if="item.row.executive_approved_by" class="ss-fact">
						<span>ผู้บริหารอนุมัติ</span><b>{{ item.row.executive_approved_by }}</b>
					</div>
					<div v-if="item.row.reject_reason" class="ss-fact"><span>เหตุผลที่ไม่อนุมัติ</span><b>{{ item.row.reject_reason }}</b></div>
				</div>
				<!-- จำนวนงวดหักคืน: ผู้อนุมัติกำหนด (ผู้ขอไม่เลือกเอง ตกลง 2026-11-17) -->
				<div v-if="!history && can_review && item.row.advance_type === 'Salary Advance'" class="ss-field ss-review-installments">
					<span class="ss-field-label">หักคืนจากเงินเดือน<em>*</em></span>
					<SelectBox v-model="review.installments" :options="INSTALLMENT_OPTIONS" />
					<small>หักงวดละ {{ money(item.row.advance_amount / review.installments) }} บาท</small>
				</div>
				<p v-if="!history && item.row.needs_executive" class="ss-note ss-note--warn">
					เกินวงเงิน: อนุมัติแล้วส่งต่อให้ผู้บริหารอนุมัติอีกขั้น
				</p>
			</template>

			<!-- เบิกล่วงหน้าคนงานรายวัน (consbiz/labour.py) อนุมัติ = ส่งให้บัญชีจ่าย -->
			<template v-else-if="item.kind === 'labour_advance'">
				<div class="ss-facts">
					<div class="ss-fact"><span>ยอดขอเบิก</span><b>{{ money(item.row.amount) }} บาท</b></div>
					<div class="ss-fact"><span>โครงการ</span><b>{{ item.row.project_name }}</b></div>
					<div class="ss-fact"><span>ต้องการรับเงิน</span><b>{{ thai_date(item.row.needed_date, { year: true }) }}</b></div>
					<div class="ss-fact"><span>เหตุผล</span><b>{{ item.row.reason }}</b></div>
					<div class="ss-fact"><span>ผู้ส่งคำขอ</span><b>{{ item.row.requested_by_name || item.row.requested_by }}</b></div>
					<div v-if="item.row.attachment" class="ss-fact">
						<span>หลักฐาน</span><b><a :href="item.row.attachment" target="_blank" rel="noopener">เปิดไฟล์</a></b>
					</div>
					<div v-if="item.row.review_note" class="ss-fact"><span>ความเห็น</span><b>{{ item.row.review_note }}</b></div>
				</div>
				<LimitBreakdown v-if="item.row.limit" :limit="item.row.limit" :amount="item.row.amount" mode="review" />
				<p v-if="!history" class="ss-note">อนุมัติแล้วจะส่งให้ฝ่ายบัญชีจ่าย ยังไม่ได้จ่ายเงินให้คนงาน</p>
			</template>

			<!-- เอกสารจัดซื้อ ใบเบิกงวด ใบงานเพิ่ม หนังสือเข้า (consbiz/approval_detail.py) -->
			<template v-else-if="KINDS[item.kind].open">
				<Skeleton v-if="!detail" :rows="4" />
				<LoadError v-else-if="detail.failed" title="โหลดรายละเอียดไม่สำเร็จ" @retry="load_detail(item)" />
				<template v-else>
					<p v-if="detail.warning" class="ap-warn"><Icon name="alert" :size="18" />{{ detail.warning }}</p>
					<section v-if="detail.items.length" class="ap-card">
						<h3>รายการ <small>{{ detail.items.length + detail.more_items }}</small></h3>
						<ul class="ap-items">
							<li v-for="(r, i) in detail.items" :key="i"><b>{{ r.title }}</b><b>{{ money(r.amount) }}</b><small>{{ r.note }}</small></li>
						</ul>
						<p v-if="detail.more_items" class="ss-note">อีก {{ detail.more_items }} รายการ ดูได้ในเอกสารเต็ม</p>
						<dl class="ap-sum">
							<div v-for="t in detail.totals" :key="t.label"><dt>{{ t.label }}</dt><dd>{{ money(t.amount) }}</dd></div>
							<div class="is-total"><dt>{{ detail.total_label || "รวมทั้งสิ้น" }}</dt><dd>{{ money(detail.total) }}</dd></div>
						</dl>
					</section>
					<section v-if="detail.files.length" class="ap-card">
						<h3>รูปและไฟล์ <small>{{ detail.files.length }}</small></h3>
						<div class="ap-files">
							<a v-for="f in detail.files" :key="f.name" :href="f.file_url" target="_blank" rel="noopener noreferrer" :title="f.file_name" @click="open_file($event, f)">
								<img v-if="is_image(f.file_url)" :src="f.file_url" alt="" loading="lazy" /><Icon v-else name="file" :size="24" /><small>{{ f.file_name }}</small>
							</a>
						</div>
					</section>
				</template>
			</template>

			<!-- ใบเคลียร์ / เบิกคืน -->
			<template v-else>
				<Skeleton v-if="!detail" :rows="2" />
				<template v-else>
					<div class="ss-list">
						<div v-for="(r, i) in detail.expenses" :key="i" class="ss-card ss-card--row">
							<a
								v-if="r.receipt"
								:href="r.receipt"
								class="ss-thumb"
								@click.prevent="open_receipt(r)"
							><img :src="r.receipt" alt="" loading="lazy" /></a>
							<span v-else class="ss-thumb"><Icon name="file" :size="20" /></span>
							<span class="ss-card-main">
								<span class="ss-card-title">{{ r.expense_type }}</span>
								<span class="ss-card-meta">{{ thai_date(r.expense_date, { year: true }) }} · {{ r.description }}</span>
							</span>
							<b class="ss-money">{{ money(r.amount) }}</b>
						</div>
					</div>
					<div class="ss-facts">
						<div class="ss-fact"><span>รวม</span><b>{{ money(detail.total_claimed_amount) }} บาท</b></div>
						<div v-for="a in detail.advances" :key="a.employee_advance" class="ss-fact">
							<span>ตัดเงินทดรองจ่าย {{ a.employee_advance }}</span><b>{{ money(a.allocated_amount) }}</b>
						</div>
						<div v-if="detail.remark" class="ss-fact"><span>หมายเหตุ</span><b>{{ detail.remark }}</b></div>
						<div v-if="detail.reject_reason" class="ss-fact">
							<span>เหตุผลที่ไม่อนุมัติ</span><b>{{ detail.reject_reason }}</b>
						</div>
					</div>
				</template>
			</template>
			<slot />
		</div>
		<div v-if="has_side" class="ap-side">
			<section v-for="g in groups" :key="g.label" class="ap-card">
				<h3>{{ g.label }}</h3>
				<dl class="ap-facts"><div v-for="f in g.rows" :key="f.label"><dt>{{ f.label }}</dt><dd>{{ f.date ? thai_date(f.value, { year: true }) : f.value }}</dd></div></dl>
			</section>
			<EmployeeContext
				v-if="!KINDS[item.kind].open"
				:employee="item.row.employee"
				:kind="item.kind"
				:from_date="context_dates(item)[0]"
				:to_date="context_dates(item)[1]"
			/>
		</div>
		<ImageViewer v-model:index="photo.index" :open="photo.open" :images="photo.images" @close="photo.open = false" />
	</div>
</template>

<script setup>
import { computed, ref } from "vue";
import EmployeeContext from "../components/EmployeeContext.vue";
import Icon from "../components/Icon.vue";
import ImageViewer from "../components/ImageViewer.vue";
import LoadError from "../components/LoadError.vue";
import SelectBox from "../components/SelectBox.vue";
import Skeleton from "../components/Skeleton.vue";
import DayOffReview from "./DayOffReview.vue";
import LimitBreakdown from "./LimitBreakdown.vue";
import { money, num, thai_date } from "../api.js";
import { load_detail } from "./inbox.js";
import { context_dates, days, KINDS, leave_range, REQUEST_REASON, time_of } from "./kinds.js";

const props = defineProps({
	item: { type: Object, required: true },
	review: { type: Object, required: true },
	history: Boolean,
	can_review: { type: Boolean, default: true },
	split: Boolean,
});
const detail = computed(() => props.review.detail);
const has_side = computed(() => (KINDS[props.item.kind].open ? groups.value.length > 0 : !!props.item.row.employee));
const groups = computed(() =>
	[
		{ label: "ข้อมูลเอกสาร", rows: detail.value?.facts },
		{ label: "ข้อมูลช่วยตัดสินใจ", rows: detail.value?.help },
	].filter((g) => g.rows?.length)
);

const photo = ref({ open: false, images: [], index: 0 });
const is_image = (val) => /\.(png|jpe?g|gif|webp|heic)(\?|$)/i.test(val || "");
function show_photos(event, list, current) {
	if (!is_image(current.name) && !is_image(current.image)) return; // PDF และไฟล์อื่น: เปิดแท็บใหม่
	event?.preventDefault();
	const images = list.filter((a) => is_image(a.name) || is_image(a.image)).map((a) => ({ image: a.image, caption: a.name, label: a.label }));
	photo.value = { open: true, images, index: Math.max(0, images.findIndex((a) => a.image === current.image)) };
}
const attachment = (f) => ({ image: f.url || f.file_url, name: f.file_name, label: "เอกสารแนบ" });
const open_attachment = (event, f) => show_photos(event, (props.item.row.attachments || []).map(attachment), attachment(f));
const open_file = (event, f) => show_photos(event, detail.value.files.map(attachment), attachment(f));
function open_receipt(r) {
	photo.value = { open: true, images: [{ image: r.receipt, caption: r.description || r.expense_type || "รูปใบเสร็จ", label: "รูปใบเสร็จ" }], index: 0 };
}

// หักคืนเงินเดือนล่วงหน้าได้สูงสุด (ตรงกับ MAX_INSTALLMENTS ใน consbiz/self_advance.py)
const MAX_INSTALLMENTS = 6;
const INSTALLMENT_OPTIONS = Array.from({ length: MAX_INSTALLMENTS }, (_, i) => ({
	value: i + 1,
	label: i ? `ผ่อน ${i + 1} งวด (เดือน)` : "หักครั้งเดียวงวดถัดไป",
}));
const selfie_url = (name) => `/api/method/consbiz.self_service.selfie?name=${encodeURIComponent(name)}`;
</script>
