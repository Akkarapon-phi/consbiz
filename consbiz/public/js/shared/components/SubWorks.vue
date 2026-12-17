<script setup>
// งานย่อยของงาน 1 รายการ (เช่น งานมัดเหล็ก / งานเกร้าท์): ชื่อ, หมายเหตุ (ช่วง STA ตำแหน่ง ฯลฯ), ปริมาณ+หน่วย (ไม่บังคับ) และรูปของงานย่อยนั้น
// details = ตารางงานย่อยทั้งรายงาน ({ wbs, key, detail, remarks, qty, uom }) photos = ตารางรูป (null = เอกสารที่ไม่มีรูป เช่น Daily Request)
// ปริมาณงานย่อยเป็นข้อมูลบันทึก ไม่รวมเข้าความคืบหน้าของงาน (หน่วยต่างกัน)
import { computed } from "vue";
import PhotoStrip from "./PhotoStrip.vue";
import Icon from "./Icon.vue";

const props = defineProps({
	details: { type: Array, required: true },
	photos: { type: Array, default: null },
	wbs: { type: String, required: true },
	suggestions: { type: Array, default: () => [] },
});

const mine = computed(() => props.details.filter((d) => d.wbs === props.wbs));
const loose = computed(() => (props.photos || []).filter((p) => p.wbs === props.wbs && !p.detail_key));
const key = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
const add = () => props.details.push({ wbs: props.wbs, key: key(), detail: "", remarks: "", qty: 0, uom: "" });
// ลบงานย่อย = ลบรูปของงานย่อยนั้นด้วย (ปุ่มลบเปิดเฉพาะงานย่อยที่ยังไม่มีรูป)
const has_photos = (d) => (props.photos || []).some((p) => p.detail_key === d.key);
const remove = (d) => props.details.splice(props.details.indexOf(d), 1);
const list_id = `sw-names-${props.wbs}`;
</script>

<template>
	<div class="ss-subworks">
		<datalist :id="list_id">
			<option v-for="name in suggestions" :key="name" :value="name" />
		</datalist>
		<div v-for="d in mine" :key="d.key" class="ss-subwork">
			<div class="ss-subwork-fields">
				<input v-model="d.detail" class="ss-input ss-input--sm ss-subwork-name" :list="list_id" aria-label="งานย่อย" placeholder="งานย่อย เช่น งานเกร้าท์" maxlength="140" />
				<input v-model="d.remarks" class="ss-input ss-input--sm ss-subwork-note" aria-label="หมายเหตุ" placeholder="หมายเหตุ" maxlength="140" />
				<input v-model.number="d.qty" class="ss-input ss-input--sm ss-subwork-qty" type="number" inputmode="decimal" min="0" step="any" aria-label="ปริมาณ" placeholder="ปริมาณ" />
				<input v-model="d.uom" class="ss-input ss-input--sm ss-subwork-uom" aria-label="หน่วย" placeholder="หน่วย" maxlength="20" />
				<button v-if="!has_photos(d)" type="button" class="ss-icon-btn" aria-label="ลบงานย่อย" title="ลบงานย่อย" @click="remove(d)">
					<Icon name="x" :size="16" />
				</button>
			</div>
			<PhotoStrip v-if="photos" :photos="photos" :wbs="wbs" :detail="d.key" label="เพิ่มรูปของงานย่อยนี้" />
		</div>
		<PhotoStrip
			v-if="photos && (!mine.length || loose.length)"
			:photos="photos"
			:wbs="wbs"
			detail=""
			:label="mine.length ? 'รูปทั่วไปของงาน' : 'เพิ่มรูปของงานนี้'"
		/>
		<button type="button" class="ss-photogroup-add" @click="add">
			<Icon name="plus" :size="14" :stroke="2.6" /> เพิ่มงานย่อย
		</button>
	</div>
</template>
