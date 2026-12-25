// กล้องสด (getUserMedia) ใช้ร่วมกัน: LiveCamera.vue (เต็มจอ) และหน้าลงเวลาของแอพพนักงาน (StaffClock.vue ในวงกลม)
// ต้องเป็น HTTPS หรือ localhost ปิดหน้าหรือเรียก stop() = หยุดกล้องทันที (ไฟกล้องดับ)
import { nextTick, onBeforeUnmount, ref } from "vue";

// is_open() = ยังต้องการกล้องอยู่ไหม (ผู้ใช้ปิดระหว่างรออนุญาต) capture() คืน data URL JPEG ย่อเหลือด้านยาว max px
export function use_camera({ is_open = () => true, facing_mode = "user", max = 480, quality = 0.6 } = {}) {
	const video = ref(null);
	const ready = ref(false);
	const error = ref("");
	const facing = ref(facing_mode);
	const can_switch = ref(false);
	let stream = null;

	function stop() {
		stream?.getTracks().forEach((track) => track.stop());
		stream = null;
		ready.value = false;
	}

	async function start() {
		stop();
		error.value = "";
		if (!navigator.mediaDevices?.getUserMedia) {
			error.value = window.isSecureContext
				? "เบราว์เซอร์นี้เปิดกล้องไม่ได้"
				: "เปิดกล้องได้เฉพาะเว็บที่เป็น HTTPS";
			return;
		}
		try {
			stream = await navigator.mediaDevices.getUserMedia({
				video: { facingMode: facing.value, width: { ideal: 960 }, height: { ideal: 960 } },
				audio: false,
			});
			if (!is_open()) return stop();
			await nextTick();
			if (!video.value) return stop();
			video.value.srcObject = stream;
			await video.value.play().catch(() => {});
			ready.value = true;
			const devices = await navigator.mediaDevices.enumerateDevices().catch(() => []);
			can_switch.value = devices.filter((d) => d.kind === "videoinput").length > 1;
		} catch (e) {
			stop();
			error.value =
				e?.name === "NotAllowedError"
					? "ไม่ได้รับอนุญาตให้ใช้กล้อง เปิดสิทธิ์กล้องของเบราว์เซอร์แล้วลองใหม่"
					: e?.name === "NotFoundError" || e?.name === "OverconstrainedError"
					? "ไม่พบกล้องในอุปกรณ์นี้"
					: e?.name === "NotReadableError"
					? "กล้องถูกใช้งานโดยแอปอื่นอยู่"
					: "เปิดกล้องไม่ได้";
		}
	}

	function switch_camera() {
		facing.value = facing.value === "user" ? "environment" : "user";
		start();
	}

	function capture() {
		const el = video.value;
		if (!el?.videoWidth) return null;
		const scale = Math.min(1, max / Math.max(el.videoWidth, el.videoHeight));
		const canvas = document.createElement("canvas");
		canvas.width = Math.round(el.videoWidth * scale);
		canvas.height = Math.round(el.videoHeight * scale);
		canvas.getContext("2d").drawImage(el, 0, 0, canvas.width, canvas.height);
		return canvas.toDataURL("image/jpeg", quality);
	}

	onBeforeUnmount(stop);
	return { video, ready, error, facing, can_switch, start, stop, switch_camera, capture };
}
