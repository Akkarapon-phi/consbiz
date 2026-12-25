<!-- สโตร์ ใบรับของที่บันทึกแล้ว -->
<template>
	<div>
		<SiteTop :title="d?.party || 'ใบรับของ'" :sub="params.name" back_to="receive" :back_params="{ tab: 'done' }"><a v-if="boot.desk" class="ss-icon-btn" :href="desk_url(params.doctype, params.name)" aria-label="เปิดในระบบ"><Icon name="external" :size="20" /></a></SiteTop>
		<div class="m-page m-body sf-page">
			<Skeleton v-if="!d" :rows="4" />
			<template v-else>
				<div class="m-alert is-green sf-flat"><Icon name="check" :size="22" /><span><b>รับเข้าคลังแล้ว</b><small>{{ thai_date(d.date, { year: true }) }} · {{ short_time(d.time) }} น. · {{ d.owner }}</small></span></div>
				<section>
					<h2 class="m-home-h">รายการ</h2>
					<div class="m-rows"><div v-for="(r, i) in d.items" :key="i" class="m-row m-todo"><span><b>{{ r.item_name }}</b><small v-if="r.rejected_qty" class="is-late">ตีกลับ {{ num(r.rejected_qty) }} {{ r.uom }}{{ r.reason ? ` · ${r.reason}` : "" }}</small></span><span class="st-end st-big"><b>{{ num(r.qty) }}</b><small>{{ r.uom }}</small></span></div></div>
				</section>
				<section>
					<h2 class="m-home-h">ข้อมูลการส่ง</h2>
					<div class="m-card sf-facts"><dl class="m-pairs"><div v-for="f in facts" :key="f[0]"><dt>{{ f[0] }}</dt><dd>{{ f[1] || "–" }}</dd></div></dl></div>
				</section>
				<section v-if="d.files.length">
					<h2 class="m-home-h">รูปถ่าย</h2>
					<div class="ss-gallery"><button v-for="(f, i) in d.files" :key="f.file_url" type="button" :aria-label="`ดูรูปที่ ${i + 1}`" @click="viewer = { open: true, index: i }"><img :src="f.file_url" alt="" loading="lazy" /></button></div>
				</section>
			</template>
		</div>
		<ImageViewer :open="viewer.open" :images="images" v-model:index="viewer.index" @close="viewer.open = false" />
	</div>
</template>

<script setup>
import { computed, ref } from "vue";
import Icon from "../../shared/components/Icon.vue";
import ImageViewer from "../../shared/components/ImageViewer.vue";
import Skeleton from "../../shared/components/Skeleton.vue";
import SiteTop from "./SiteTop.vue";
import { back, boot, call, desk_url, num, short_time, show_error, state, thai_date } from "../../shared/api.js";

const params = state.route.params;
const d = ref(null);
const viewer = ref({ open: false, index: 0 });
const images = computed(() => (d.value?.files || []).map((f) => ({ image: f.file_url, caption: f.file_name, label: "รูปถ่ายรับของ" })));
const facts = computed(() => [["อ้างอิง", d.value.source], ["ใบส่งของ", d.value.delivery_note], ["ผู้ส่ง", d.value.delivered_by], ["ทะเบียนรถ", d.value.vehicle_no], ["หมายเหตุ", d.value.remarks]]);
call("get_receipt", { doctype: params.doctype, name: params.name })
	.then((value) => (d.value = value))
	.catch((error) => {
		show_error(error);
		back("receive");
	});
</script>
