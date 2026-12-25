<!-- ลงเวลา (แอพพนักงาน): กล้องสดในวงกลม + ตำแหน่ง กดปุ่มเดียว = ถ่ายรูปและลงเวลา (กติกาเดิม: server ตรวจพื้นที่/ความแม่นยำซ้ำ)
     นอกพื้นที่หรือ GPS คลาด = ต้องใส่เหตุผล หัวหน้ายืนยัน ขอบวงกลม เขียว = ลงได้เลย เหลือง = ต้องยืนยัน -->
<template>
	<div class="ss-has-bar">
		<TopBar :title="done ? '' : title" back_to="checkin" no_project />
		<div class="m-page m-body sf-page">
			<Skeleton v-if="!data" :rows="4" />
			<div v-else-if="done" class="m-empty sf-done">
				<i><Icon name="check" :size="30" /></i><b>{{ done.log_type === "IN" ? "เข้างานแล้ว" : "ออกงานแล้ว" }}</b><strong>{{ time_of(done.time) }}</strong>
				<p>{{ done.pending ? "ส่งให้หัวหน้ายืนยันแล้ว" : done.log_type === "OUT" && today_summary.hours !== "—" ? `อยู่ที่ทำงานวันนี้ ${today_summary.hours} ชม.` : "บันทึกเรียบร้อย" }}</p>
				<button type="button" class="ss-btn ss-btn--primary" @click="back('checkin')">กลับหน้าแรก</button>
			</div>
			<div v-else-if="!data.location" class="m-alert is-rose sf-flat"><Icon name="pin" :size="22" /><span><b>ยังลงเวลาไม่ได้</b><small>{{ data.location_issue }}</small></span></div>
			<template v-else>
				<div class="sf-cam" :class="{ 'is-warn': problem, 'is-ok': draft?.position && !problem }">
					<video v-show="ready" ref="video" autoplay playsinline muted></video>
					<div v-if="!ready"><span v-if="!error" class="ss-spinner"></span><Icon v-else name="camera" :size="34" /></div>
				</div>
				<p v-if="error" class="sf-error" role="alert">{{ error }}<button type="button" class="ss-btn ss-btn--soft" @click="open_camera">เปิดกล้องอีกครั้ง</button></p>
				<div class="sf-time"><b>{{ clock_text }}</b><small>{{ long_date(clock) }}</small></div>
				<div class="m-alert sf-flat" :class="where.tone" role="status"><Icon name="pin" :size="22" /><span><b>{{ where.title }}</b><small>{{ where.note }}</small></span><button v-if="draft?.gps_error" type="button" @click="locate">ลองใหม่</button></div>
				<label v-if="problem" class="ss-field"><span class="ss-field-label">เหตุผล<em>*</em></span><input v-model="draft.reason" class="ss-input" placeholder="เช่น ไปรับของที่ร้านวัสดุก่อนเข้าไซต์" enterkeyhint="done" /></label>
			</template>
		</div>
		<Teleport v-if="data?.location && !done" to="#ss-layer">
			<div class="ss-bottom-bar ss-form-bar ap-bar">
				<button type="button" class="ss-btn ss-btn--primary ss-btn--lg ss-grow" :disabled="!can_send" @click="send"><span v-if="busy" class="ss-spinner"></span><Icon v-else name="camera" :size="20" /><span>ถ่ายรูปและลงเวลา{{ is_out ? "ออก" : "เข้า" }}</span></button>
			</div>
		</Teleport>
	</div>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
import Icon from "../../shared/components/Icon.vue";
import Skeleton from "../../shared/components/Skeleton.vue";
import TopBar from "../../shared/components/TopBar.vue";
import { use_camera } from "../../shared/camera.js";
import { back, num } from "../../shared/api.js";
import { long_date, SELFIE_MAX, SELFIE_QUALITY, time_of, use_attendance } from "../attendance.js";

const a = use_attendance({ light: true });
const { data, busy, clock, clock_text, draft, load, locate, problem, start, submit, today_summary } = a;
const { video, ready, error, start: open_camera, stop, capture } = use_camera({ max: SELFIE_MAX, quality: SELFIE_QUALITY });
const done = ref(null);
const is_out = computed(() => (draft.value?.log_type || data.value?.next_log_type) === "OUT");
const title = computed(() => (is_out.value ? "ลงเวลาออกงาน" : "ลงเวลาเข้างาน"));

onMounted(async () => {
	// เข้า/ออก ต้องมาจากข้อมูลล่าสุดของ server เสมอ (อาจลงเวลาจากเครื่องอื่นไปแล้ว)
	await load();
	if (!data.value?.location) return;
	start();
	open_camera();
});

const place = computed(() => data.value.location.location_name || data.value.location.name);
const where = computed(() => {
	const d = draft.value;
	if (d?.gps_error) return { tone: "is-rose", title: "หาตำแหน่งไม่ได้", note: d.gps_error };
	if (!d?.position) return { tone: "is-gray", title: "กำลังหาตำแหน่ง…", note: place.value };
	if (!problem.value) return { tone: "is-green", title: `อยู่ในพื้นที่ ห่าง ${num(Math.round(d.distance))} เมตร`, note: place.value };
	return { tone: "", title: problem.value, note: `ลงเวลาได้ แต่ต้องให้${data.value.approver_name ? ` ${data.value.approver_name} ` : "หัวหน้า"}ยืนยัน` };
});
const can_send = computed(() => ready.value && !busy.value && !!draft.value?.position && (!problem.value || !!draft.value.reason?.trim()));

async function send() {
	const photo = capture();
	if (!photo) return;
	const log_type = draft.value.log_type;
	draft.value.photo = photo;
	const result = await submit();
	if (!result) return;
	stop();
	done.value = { log_type, time: result.time, pending: result.pending };
	window.scrollTo({ top: 0 });
}
</script>
