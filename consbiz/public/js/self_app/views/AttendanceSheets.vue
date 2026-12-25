<!-- แผ่นของการลงเวลา ใช้คู่กับ use_attendance() (attendance.js): รายละเอียดวัน / แจ้งมาทำงาน / ลงเวลา (จอใหญ่และแบบเดิม) / แจ้งเวลาออก / ดูการลงเวลา
     light = มือถือแบบใหม่: ลงเวลาในหน้า StaffClock.vue ไม่ใช้แผ่นนี้ -->
<template>
	<!-- รายละเอียดวัน -->
	<Sheet
		:open="!!day"
		:title="day ? thai_date(day.iso, { year: true }) : ''"
		:subtitle="day?.view.label"
		@close="day = null"
	>
		<template v-if="day">
			<div class="ss-facts">
				<div class="ss-fact">
					<span>สถานะ</span>
					<b><span class="ss-tag" :class="`tone-${TAG_TONE[day.view.tone] || 'gray'}`">{{ day.view.label }}</span></b>
				</div>
				<div v-if="day.cell?.note" class="ss-fact"><span>หมายเหตุ</span><b>{{ day.cell.note }}</b></div>
				<div v-if="day.cell?.in || day.cell?.out" class="ss-fact">
					<span>เข้า – ออก</span>
					<b>{{ day.cell.in || "—" }} – {{ day.cell.out || "—" }}<template v-if="day.cell.hours != null"> ({{ day.cell.hours }} ชม.)</template></b>
				</div>
				<div v-if="day.cell?.late" class="ss-fact"><span>มาสาย</span><b>{{ day.cell.late }} นาที</b></div>
				<div v-if="day.cell?.early" class="ss-fact"><span>กลับก่อน</span><b>{{ day.cell.early }} นาที</b></div>
			</div>
			<div v-if="day.logs.length" class="ss-list">
				<button
					v-for="(log, i) in day.logs"
					:key="log.name"
					type="button"
					class="ss-card ss-card--row"
					:style="{ '--i': i }"
					@click="viewing = log"
				>
					<span class="ss-avatar" :class="log.log_type === 'IN' ? 'tone-green' : 'tone-gray'">
						<Icon name="log-out" :size="18" :class="{ 'ss-flip': log.log_type === 'IN' }" />
					</span>
					<span class="ss-card-main">
						<span class="ss-card-title">
							{{ log.log_type === "IN" ? "เข้างาน" : "ออกงาน" }}
							<span v-if="APPROVAL[log.approval]" class="ss-tag" :class="`tone-${APPROVAL[log.approval].tone}`">{{
								APPROVAL[log.approval].label
							}}</span>
						</span>
						<span class="ss-card-meta">
							<template v-if="log.manual">แจ้งย้อนหลัง</template>
							<template v-else-if="log.distance != null">ห่าง {{ num(log.distance) }} ม.</template>
						</span>
					</span>
					<span class="ss-qty"><b>{{ time_of(log.time) }}</b><small>น.</small></span>
				</button>
			</div>
			<div v-for="r in day.requests" :key="r.name" class="ss-card ss-card--row">
				<span class="ss-avatar tone-blue"><Icon name="clipboard-check" :size="18" /></span>
				<span class="ss-card-main">
					<span class="ss-card-title">
						แจ้งมาทำงาน
						<span class="ss-tag" :class="`tone-${request_status(r).tone}`">{{ request_status(r).label }}</span>
					</span>
					<span class="ss-card-meta">{{ REQUEST_REASON[r.reason] }} · {{ leave_range(r) }}</span>
					<span v-if="r.review_note" class="ss-card-meta">เหตุผล: {{ r.review_note }}</span>
				</span>
				<button v-if="r.can_delete" type="button" class="ss-link" :disabled="busy" @click="withdraw_request(r)">ถอน</button>
			</div>
		</template>
		<template v-if="day && (day.cell?.can_request || day.missing)" #footer>
			<button
				v-if="day.missing"
				type="button"
				class="ss-btn ss-btn--soft ss-btn--block ss-btn--lg"
				@click="open_missing(day.missing)"
			>
				แจ้งเวลาออก
			</button>
			<button
				v-if="day.cell?.can_request"
				type="button"
				class="ss-btn ss-btn--primary ss-btn--block ss-btn--lg"
				@click="open_request(day.iso)"
			>
				แจ้งมาทำงานวันนี้
			</button>
		</template>
	</Sheet>

	<!-- แจ้งมาทำงาน (Attendance Request) -->
	<Sheet
		:open="!!request"
		title="แจ้งมาทำงาน"
		form
		:subtitle="`กรณีไม่ได้ลงเวลา ส่งให้${data?.approver_name ? ` ${data.approver_name} ` : 'หัวหน้า'}อนุมัติ`"
		@close="request = null"
	>
		<template v-if="request">
			<div class="ss-field">
				<span class="ss-field-label">ประเภท<em>*</em></span>
				<Segmented v-model="request.reason" :options="REASON_OPTIONS" />
			</div>
			<div class="ss-leave-dates">
				<div class="ss-field">
					<span class="ss-field-label">ตั้งแต่วันที่<em>*</em></span>
					<DateInput v-model="request.from_date" :min="request_min" :max="data.today" @change="on_request_from" />
				</div>
				<div class="ss-field">
					<span class="ss-field-label">ถึงวันที่<em>*</em></span>
					<DateInput v-model="request.to_date" :min="request.from_date" :max="data.today" />
				</div>
			</div>
			<label class="ss-toggle" :class="{ 'is-on': request.half_day }">
				<input v-model="request.half_day" type="checkbox" />
				<span class="ss-toggle-track"><span></span></span>
				<span>ทำงานครึ่งวัน</span>
			</label>
			<div v-if="request.half_day && request.from_date !== request.to_date" class="ss-field">
				<span class="ss-field-label">วันที่ทำงานครึ่งวัน</span>
				<DateInput v-model="request.half_day_date" :min="request.from_date" :max="request.to_date" />
			</div>
			<label class="ss-field">
				<span class="ss-field-label">รายละเอียด<em>*</em></span>
				<textarea
					v-model="request.explanation"
					class="ss-input"
					rows="3"
					placeholder="เช่น ไปตรวจงานที่ไซต์ลูกค้า มือถือแบตหมดจึงไม่ได้ลงเวลา"
				></textarea>
			</label>
			<p class="ss-note">แจ้งย้อนหลังได้ไม่เกิน {{ data.request_days }} วัน อนุมัติแล้วนับเป็นวันทำงาน</p>
		</template>
		<template #footer>
			<button
				type="button"
				class="ss-btn ss-btn--primary ss-btn--block ss-btn--lg"
				:disabled="busy || !can_send_request"
				@click="send_request"
			>
				<span v-if="busy" class="ss-spinner"></span>
				<span>ส่งให้หัวหน้าอนุมัติ</span>
			</button>
		</template>
	</Sheet>

	<Sheet
		:open="!!draft && !light"
		:title="draft?.log_type === 'OUT' ? 'ลงเวลาออกงาน' : 'ลงเวลาเข้างาน'"
		:subtitle="data?.location?.location_name || data?.location?.name"
		form
		@close="cancel"
	>
		<div v-if="draft" class="ss-selfie">
			<button v-if="draft.photo" type="button" class="ss-selfie-retake" @click="camera_open = true">
				<img :src="draft.photo" alt="รูปเซลฟี่" />
				<span><Icon name="camera" :size="14" /> ถ่ายใหม่</span>
			</button>
			<button v-else type="button" class="ss-selfie-empty" @click="camera_open = true">
				<Icon name="camera" :size="28" />
				<span>แตะเพื่อถ่ายรูปเซลฟี่</span>
			</button>
		</div>
		<div v-if="draft" class="ss-facts">
			<div class="ss-fact">
				<span>ตำแหน่ง</span>
				<b v-if="draft.gps_error" class="ss-text-danger">{{ draft.gps_error }}</b>
				<b v-else-if="!draft.position"><span class="ss-spinner"></span> กำลังหาตำแหน่ง…</b>
				<b v-else :class="{ 'ss-text-danger': outside }">
					ห่างจุดลงเวลา {{ num(Math.round(draft.distance)) }} ม.
					<small>(ความแม่นยำ ±{{ num(Math.round(draft.position.accuracy)) }} ม.)</small>
				</b>
			</div>
		</div>
		<template v-if="problem">
			<p class="ss-note ss-note--warn">
				<span>{{ problem }} ลงเวลาได้ แต่ต้องให้{{ data.approver_name ? ` ${data.approver_name} ` : "หัวหน้า"
				}}ยืนยันก่อนจึงจะนับเป็นวันทำงาน</span>
			</p>
			<label class="ss-field">
				<span class="ss-field-label">เหตุผล<em>*</em></span>
				<textarea
					v-model="draft.reason"
					class="ss-input"
					rows="2"
					placeholder="เช่น ไปรับของที่ร้านวัสดุก่อนเข้าไซต์"
				></textarea>
			</label>
		</template>
		<template #footer>
			<button
				v-if="draft?.gps_error"
				type="button"
				class="ss-btn ss-btn--soft ss-btn--block ss-btn--lg"
				@click="locate"
			>
				หาตำแหน่งอีกครั้ง
			</button>
			<button
				v-else
				type="button"
				class="ss-btn ss-btn--primary ss-btn--block ss-btn--lg"
				:disabled="busy || !draft?.photo || !draft?.position || (!!problem && !draft.reason?.trim())"
				@click="submit"
			>
				<span v-if="busy" class="ss-spinner"></span>
				<span>{{ problem ? "ส่งให้หัวหน้ายืนยัน" : "ยืนยันลงเวลา" }}</span>
			</button>
		</template>
	</Sheet>

	<LiveCamera
		:open="camera_open"
		title="ถ่ายรูปเซลฟี่"
		:max="SELFIE_MAX"
		:quality="SELFIE_QUALITY"
		@capture="on_capture"
		@close="camera_open = false"
	/>

	<Sheet
		:open="!!missing"
		title="แจ้งเวลาออกงาน"
		form
		:subtitle="missing && `${thai_date(missing.date, { year: true })} · เข้างาน ${time_of(missing.check_in)} น.`"
		@close="missing = null"
	>
		<template v-if="missing">
			<div class="ss-field">
				<span class="ss-field-label">เวลาออกงาน<em>*</em></span>
				<TimeInput v-model="missing.time" label="เวลาออกงาน" />
			</div>
			<label class="ss-field">
				<span class="ss-field-label">เหตุผลที่ลืมลงเวลาออก<em>*</em></span>
				<textarea v-model="missing.reason" class="ss-input" rows="2" placeholder="เช่น แบตมือถือหมด"></textarea>
			</label>
			<p class="ss-note">
				ส่งให้{{ data.approver_name ? ` ${data.approver_name} ` : "หัวหน้า" }}ยืนยัน แจ้งย้อนหลังได้ไม่เกิน 7 วัน
			</p>
		</template>
		<template #footer>
			<button
				type="button"
				class="ss-btn ss-btn--primary ss-btn--block ss-btn--lg"
				:disabled="busy || !missing?.time || !missing?.reason?.trim()"
				@click="send_missing"
			>
				<span v-if="busy" class="ss-spinner"></span>
				<span>ส่งให้หัวหน้ายืนยัน</span>
			</button>
		</template>
	</Sheet>

	<Sheet
		:open="!!viewing"
		:title="viewing?.log_type === 'IN' ? 'เข้างาน' : 'ออกงาน'"
		:subtitle="viewing && `${thai_date(viewing.time, { year: true })} · ${time_of(viewing.time)} น.`"
		@close="viewing = null"
	>
		<div v-if="viewing && !viewing.manual" class="ss-selfie">
			<img v-if="viewing.has_selfie" :src="selfie_url(viewing.name)" alt="รูปเซลฟี่" />
			<div v-else class="ss-selfie-empty">
				<Icon name="camera" :size="28" />
				<span>{{ viewing.purged ? "รูปถูกลบตามระยะเวลาเก็บแล้ว" : "ไม่มีรูปเซลฟี่" }}</span>
			</div>
		</div>
		<div v-if="viewing" class="ss-facts">
			<div v-if="viewing.distance != null" class="ss-fact">
				<span>ระยะจากจุดลงเวลา</span><b>{{ num(viewing.distance) }} ม.</b>
			</div>
			<div v-if="APPROVAL[viewing.approval]" class="ss-fact">
				<span>การยืนยัน</span>
				<b><span class="ss-tag" :class="`tone-${APPROVAL[viewing.approval].tone}`">{{
					APPROVAL[viewing.approval].label
				}}</span></b>
			</div>
			<div v-if="viewing.reason" class="ss-fact"><span>เหตุผล</span><b>{{ viewing.reason }}</b></div>
			<div v-if="viewing.review_note" class="ss-fact">
				<span>หมายเหตุผู้ยืนยัน</span><b>{{ viewing.review_note }}</b>
			</div>
			<div v-if="viewing.shift" class="ss-fact"><span>กะ</span><b>{{ viewing.shift }}</b></div>
			<div class="ss-fact"><span>เลขที่</span><b>{{ viewing.name }}</b></div>
		</div>
	</Sheet>
</template>

<script setup>
import DateInput from "../../shared/components/DateInput.vue";
import Icon from "../../shared/components/Icon.vue";
import LiveCamera from "../../shared/components/LiveCamera.vue";
import Segmented from "../../shared/components/Segmented.vue";
import Sheet from "../../shared/components/Sheet.vue";
import TimeInput from "../../shared/components/TimeInput.vue";
import { num, thai_date } from "../../shared/api.js";
import { leave_range, REQUEST_REASON } from "../../shared/approvals/kinds.js";
import { REASON_OPTIONS, APPROVAL, TAG_TONE, SELFIE_MAX, SELFIE_QUALITY, time_of, selfie_url, request_status } from "../attendance.js";

const props = defineProps({ a: { type: Object, required: true }, light: Boolean });
const { data, busy, camera_open, draft, viewing, day, request, request_min, can_send_request, open_request, on_request_from, send_request, withdraw_request, problem, outside, locate, on_capture, cancel, submit, missing, open_missing, send_missing } = props.a;
</script>
