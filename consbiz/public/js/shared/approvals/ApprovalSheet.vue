<!-- แผงรายละเอียด + อนุมัติ/ไม่อนุมัติของเอกสารที่รออนุมัติ (ชนิดใน KINDS ของ kinds.js) ใช้ร่วมกันทุกที่:
     โมดูลอนุมัติ (ApproveInbox.vue รวมทุกโมดูล) และหน้าของแต่ละโมดูล (เช่น หมวดบุคคล) item = to_item(kind, row ของ get_inbox)
     history = ดูอย่างเดียว / review = false ถ้าผู้ใช้ไม่มีสิทธิ์อนุมัติเอกสารนั้น emit done หลังอนุมัติ/ไม่อนุมัติ -->
<template>
<Sheet
	:open="!!item"
	:title="item?.row.employee_name"
	:subtitle="item && `${item.title} · ${item.row.name}`"
	@close="close"
>
	<template v-if="item">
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
				<SelectBox v-model="installments" :options="INSTALLMENT_OPTIONS" />
				<small>หักงวดละ {{ money(item.row.advance_amount / installments) }} บาท</small>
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

		<EmployeeContext
			v-if="item.row.employee"
			:employee="item.row.employee"
			:kind="item.kind"
			:from_date="context_dates(item)[0]"
			:to_date="context_dates(item)[1]"
		/>

		<label v-if="!history && can_review" class="ss-field">
			<span class="ss-field-label">{{ over_limit ? "เหตุผล (ต้องระบุ: ไม่อนุมัติ หรืออนุมัติเกินวงเงิน)" : "เหตุผล (ต้องระบุถ้าไม่อนุมัติ)" }}</span>
			<textarea
				ref="reason_box"
				v-model="reason"
				class="ss-input"
				:class="{ 'is-invalid': reason_error }"
				rows="2"
				:aria-invalid="reason_error"
				@input="reason_error = false"
			></textarea>
			<span v-if="reason_error" class="ss-field-error" role="alert">
				{{ over_limit ? "กรุณาระบุเหตุผลก่อนดำเนินการ" : "กรุณาระบุเหตุผลที่ไม่อนุมัติ" }}
			</span>
		</label>
	</template>
	<template v-if="item && !history" #footer>
		<div class="ss-review-actions">
			<button
				type="button"
				class="ss-btn ss-btn--danger ss-btn--lg"
				:disabled="busy"
				@click="review(false)"
			>
				<Icon name="x" :size="18" />
				<span>ไม่อนุมัติ</span>
			</button>
			<button type="button" class="ss-btn ss-btn--primary ss-btn--lg" :disabled="busy" @click="review(true)">
				<span v-if="busy" class="ss-spinner"></span>
				<Icon v-else name="check" :size="18" />
				<span>{{ item.row.needs_executive ? "อนุมัติ ส่งผู้บริหาร" : "อนุมัติ" }}</span>
			</button>
		</div>
	</template>
</Sheet>
<ImageViewer
	:open="photo.open"
	:images="photo.images"
	v-model:index="photo.index"
	@close="photo.open = false"
/>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import Icon from "../components/Icon.vue";
import ImageViewer from "../components/ImageViewer.vue";
import Skeleton from "../components/Skeleton.vue";
import Sheet from "../components/Sheet.vue";
import SelectBox from "../components/SelectBox.vue";
import EmployeeContext from "../components/EmployeeContext.vue";
import LimitBreakdown from "./LimitBreakdown.vue";
import { call, money, num, post, show_error, thai_date, toast } from "../api.js";
import { context_dates, days, KINDS, leave_range, REQUEST_REASON, time_of } from "./kinds.js";

const props = defineProps({
	item: { type: Object, default: null },
	history: Boolean,
	// false = ดูอย่างเดียว (ผู้ใช้ไม่มีสิทธิ์อนุมัติเอกสารนี้)
	review_allowed: { type: Boolean, default: true },
});
const emit = defineEmits(["close", "done"]);
const photo = ref({ open: false, images: [], index: 0 });
const is_image = (val) => /\.(png|jpe?g|gif|webp|heic)(\?|$)/i.test(val || "");
function open_attachment(event, f) {
	if (!is_image(f.url || f.file_name)) return;
	event.preventDefault();
	const imgs = (props.item?.row?.attachments || [])
		.filter((a) => is_image(a.url || a.file_name))
		.map((a) => ({ image: a.url, caption: a.file_name, label: "เอกสารแนบ" }));
	const idx = imgs.findIndex((a) => a.image === f.url);
	photo.value = { open: true, images: imgs, index: Math.max(0, idx) };
}
function open_receipt(r) {
	photo.value = {
		open: true,
		images: [{ image: r.receipt, caption: r.description || r.expense_type || "รูปใบเสร็จ", label: "รูปใบเสร็จ" }],
		index: 0,
	};
}

// หักคืนเงินเดือนล่วงหน้าได้สูงสุด (ตรงกับ MAX_INSTALLMENTS ใน consbiz/self_advance.py)
const MAX_INSTALLMENTS = 6;
const INSTALLMENT_OPTIONS = Array.from({ length: MAX_INSTALLMENTS }, (_, i) => ({
	value: i + 1,
	label: i ? `ผ่อน ${i + 1} งวด (เดือน)` : "หักครั้งเดียวงวดถัดไป",
}));

const busy = ref(false);
const reason = ref("");
const reason_box = ref(null);
const reason_error = ref(false);
// เบิกคนงานเกินวงเงิน: อนุมัติได้แต่ต้องมีเหตุผล (labour.review_advance ตรวจซ้ำ)
const over_limit = computed(() => {
	const row = props.item?.row;
	return props.item?.kind === "labour_advance" && row?.limit && Number(row.amount) > Number(row.limit.limit);
});
const installments = ref(1);
const detail = ref(null);
const can_review = computed(() => props.review_allowed);
const selfie_url = (name) => `/api/method/consbiz.self_service.selfie?name=${encodeURIComponent(name)}`;

watch(
	() => props.item?.key,
	async () => {
		reason.value = "";
		reason_error.value = false;
		detail.value = null;
		installments.value = Number(props.item?.row?.installments) || 1;
		if (props.item?.kind !== "claim") return;
		const key = props.item.key;
		try {
			const result = await call("consbiz.self_advance.get_claim", { name: props.item.row.name });
			if (props.item?.key === key) detail.value = result;
		} catch (error) {
			show_error(error);
		}
	},
	{ immediate: true }
);

function close() {
	if (!busy.value) emit("close");
}

async function review(approve) {
	const { kind, row } = props.item;
	const config = KINDS[kind];
	// ไม่อนุมัติ (หรืออนุมัติเกินวงเงิน) ต้องมีเหตุผล: ปุ่มกดได้เสมอ ถ้ายังว่างให้เลื่อนไปที่ช่องเหตุผลและแสดงข้อความ
	if ((!approve || over_limit.value) && !reason.value.trim()) {
		reason_error.value = true;
		reason_box.value?.scrollIntoView({ block: "center", behavior: "smooth" });
		reason_box.value?.focus({ preventScroll: true });
		return;
	}
	busy.value = true;
	try {
		const args = { name: row.name, approve: approve ? 1 : 0, [config.reason]: reason.value };
		if (kind === "advance" && row.advance_type === "Salary Advance") args.installments = installments.value;
		const result = await post(config.method, args);
		toast(
			result === "Pending Executive" ? "อนุมัติแล้ว ส่งต่อผู้บริหาร" : approve ? "อนุมัติแล้ว" : "บันทึกไม่อนุมัติแล้ว",
			"success"
		);
		emit("done", { kind, name: row.name, approve });
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}
</script>
