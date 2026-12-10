<!-- ปุ่มแจ้งเตือนบนแถบบน: จำนวนที่ยังไม่อ่าน + รายการล่าสุด (shared/notifications.js)
     กดรายการ = อ่านแล้วเปิดเอกสาร (open_document: มีหน้าในแอปเปิดในแอป ที่เหลือเปิดระบบเต็ม) -->
<template>
	<button
		ref="button"
		type="button"
		class="ss-icon-btn ss-bell"
		:class="{ 'is-on': open }"
		aria-label="การแจ้งเตือน"
		title="การแจ้งเตือน"
		aria-haspopup="dialog"
		:aria-expanded="open"
		@click="toggle"
	>
		<Icon name="bell" :size="18" />
		<!-- ยังไม่อ่าน = จุด (จำนวนอยู่ในหัวแผง) ตัวเลขล้นปุ่มเมื่อหลายหลัก -->
		<span v-if="unread" class="ss-bell-count is-dot"></span>
	</button>
	<Teleport to="body">
		<Transition name="ss-pop-menu">
			<div v-if="open" ref="panel" class="ss-bell-pop" role="dialog" aria-label="การแจ้งเตือน" tabindex="-1" :style="position">
				<div class="ss-bell-head">
					<b>การแจ้งเตือน<small v-if="unread" class="ss-bell-unread">ยังไม่อ่าน {{ unread }}</small></b>
					<button v-if="unread" type="button" @click="mark_all_read">อ่านทั้งหมด</button>
				</div>
				<ul v-if="notifications.items.length" class="ss-bell-list">
					<li v-for="item in notifications.items" :key="item.name">
						<button type="button" class="ss-bell-item" :class="{ 'is-unread': !item.read }" @click="open_item(item)">
							<span class="ss-bell-dot"></span>
							<span class="ss-bell-text">
								<span>{{ strip_html(item.subject) }}</span>
								<small>{{ time_ago(item.creation) }}</small>
							</span>
						</button>
					</li>
				</ul>
				<div v-else class="ss-bell-empty" aria-live="polite">{{ notifications.loaded ? "ไม่มีการแจ้งเตือน" : "กำลังโหลด…" }}</div>
				<!-- แจ้งเตือนขึ้นเครื่องนี้ (Web Push, shared/push.js) -->
				<div v-if="push.status !== 'loading' && push.status !== 'unsupported'" class="ss-bell-push">
					<Icon name="bell" :size="15" />
					<span class="ss-bell-push-text">
						<b>แจ้งเตือนบนเครื่องนี้</b>
						<small>{{ PUSH_NOTE[push.status] }}</small>
					</span>
					<template v-if="push.status === 'off'">
						<button type="button" class="ss-btn ss-btn--primary ss-btn--sm" :disabled="push.busy" @click="turn_on">เปิด</button>
					</template>
					<template v-else-if="push.status === 'on'">
						<button type="button" class="ss-btn ss-btn--soft ss-btn--sm" :disabled="push.busy" @click="send_test">ทดสอบ</button>
						<button type="button" class="ss-btn ss-btn--soft ss-btn--sm" :disabled="push.busy" @click="turn_off">ปิด</button>
					</template>
				</div>
			</div>
		</Transition>
	</Teleport>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from "vue";
import Icon from "./Icon.vue";
import { show_error, strip_html, time_ago, toast } from "../api.js";
import { disable_push, enable_push, init_push, push, test_push } from "../push.js";
import {
	mark_all_read,
	mark_read,
	notifications,
	open_document,
	refresh_notifications,
	start_notifications,
} from "../notifications.js";

const button = ref(null);
const panel = ref(null);
const open = ref(false);
const position = ref({});
const unread = computed(() => notifications.items.filter((item) => !item.read).length);

async function toggle() {
	if (open.value) {
		open.value = false;
		return;
	}
	const rect = button.value.getBoundingClientRect();
	// กว้างตาม .ss-bell-pop: ชิดขวาตามปุ่ม แต่ไม่ล้นจอด้านซ้าย (มีปุ่มของหน้าอยู่ขวาของกระดิ่ง)
	const width = Math.min(340, window.innerWidth - 16);
	const right = Math.min(window.innerWidth - rect.right, window.innerWidth - width - 8);
	position.value = { top: `${rect.bottom + 8}px`, right: `${Math.max(8, right)}px` };
	open.value = true;
	refresh_notifications();
	await nextTick();
	panel.value?.focus({ preventScroll: true });
}

function open_item(item) {
	mark_read(item);
	open.value = false;
	if (item.link) {
		window.open(item.link, "_blank", "noopener");
		return;
	}
	if (item.document_type && item.document_name) open_document(item.document_type, item.document_name);
}

const PUSH_NOTE = {
	off: "รับแจ้งเตือนแม้ไม่ได้เปิดแอป",
	on: "เปิดอยู่ แจ้งเตือนใหม่จะเด้งขึ้นเครื่องนี้",
	denied: "เครื่องนี้บล็อกการแจ้งเตือนของ ConsERP ไว้ เปิดได้ที่การตั้งค่าของเบราว์เซอร์",
	install: "iPhone/iPad: กดแชร์ > เพิ่มไปยังหน้าจอโฮม แล้วเปิด ConsERP จากไอคอนนั้น (iOS 16.4 ขึ้นไป)",
};
// วิธีปลดบล็อกบน Android (Chrome / Samsung Internet ตั้งต่อเว็บไซต์)
const BLOCKED_HELP =
	"เปิดอนุญาตที่ การตั้งค่าของเบราว์เซอร์ > เว็บไซต์ (ไซต์และการดาวน์โหลด) > การแจ้งเตือน > " + location.hostname;
async function turn_on() {
	try {
		if (await enable_push()) toast("เปิดการแจ้งเตือนบนเครื่องนี้แล้ว", "success");
		else if (push.status === "denied") toast(BLOCKED_HELP, "error");
		else toast("เบราว์เซอร์ไม่ได้ถามอนุญาตการแจ้งเตือน ลองเปิดหน้านี้ในเบราว์เซอร์ (ไม่ใช่ไอคอนแอป) แล้วกดเปิดอีกครั้ง หรือ " + BLOCKED_HELP, "error");
	} catch (error) {
		show_error(error);
	}
}
async function turn_off() {
	try {
		await disable_push();
		toast("ปิดการแจ้งเตือนบนเครื่องนี้แล้ว", "success");
	} catch (error) {
		show_error(error);
	}
}
async function send_test() {
	try {
		await test_push();
		toast("ส่งแล้ว รอสักครู่การแจ้งเตือนจะขึ้น", "success");
	} catch (error) {
		show_error(error);
	}
}

function on_outside(event) {
	if (!open.value || panel.value?.contains(event.target) || button.value?.contains(event.target)) return;
	open.value = false;
}
function on_key(event) {
	if (!open.value || event.key !== "Escape") return;
	open.value = false;
	button.value?.focus({ preventScroll: true });
}

onMounted(() => {
	start_notifications();
	init_push((data) => {
		if (data?.test)
			toast(
				data.shown
					? "เครื่องได้รับแจ้งเตือนทดสอบแล้ว ถ้าไม่เห็นเด้งขึ้น ให้เปิดการแจ้งเตือนของเบราว์เซอร์ในการตั้งค่าของเครื่อง"
					: "เครื่องได้รับแล้ว แต่เบราว์เซอร์ไม่ยอมแสดงแจ้งเตือน ตรวจสิทธิ์การแจ้งเตือนของเว็บนี้",
				data.shown ? "success" : "error"
			);
		else refresh_notifications();
	});
	document.addEventListener("pointerdown", on_outside, true);
	document.addEventListener("keydown", on_key);
});
onBeforeUnmount(() => {
	document.removeEventListener("pointerdown", on_outside, true);
	document.removeEventListener("keydown", on_key);
});
</script>
