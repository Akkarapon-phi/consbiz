<!-- ฉัน (แอพพนักงาน): เงินเดือน จองกะ + บัญชีของฉัน (รายการเดียวกับเมนูผู้ใช้ของ AppShell: user_items) -->
<template>
	<div>
		<TopBar title="ฉัน" no_project>
			<template #title><div class="m-home-title"><b>ฉัน</b></div></template>
		</TopBar>
		<div class="m-page m-body sf-page">
			<section class="m-card sf-who">
				<span class="ss-avatar" :class="`tone-${tone(boot.user || '')}`"><img v-if="photo" :src="photo" alt="" width="56" height="56" /><template v-else>{{ initials(name) }}</template></span>
				<span><b>{{ name }}</b><small>{{ [employee.designation, employee.name].filter(Boolean).join(" · ") }}</small></span>
			</section>
			<section class="m-rows">
				<button v-for="r in ROWS" :key="r.label" type="button" class="m-row m-todo" @click="go(r.view)"><Icon :name="r.icon" :size="21" /><span><b>{{ r.label }}</b><small>{{ r.note }}</small></span><Icon name="chevron-right" :size="18" /></button>
			</section>
			<section>
				<h2 class="m-home-h">บัญชี</h2>
				<div class="m-rows">
					<component :is="i.href ? 'a' : 'button'" v-for="i in items" :key="i.key" :type="i.href ? undefined : 'button'" :href="i.href" class="m-row m-todo" @click="i.onclick?.()"><Icon :name="i.icon" :size="21" /><span><b>{{ LABELS[i.key] || i.label }}</b></span></component>
				</div>
			</section>
		</div>
	</div>
</template>

<script setup>
import { computed, inject } from "vue";
import Icon from "../../shared/components/Icon.vue";
import TopBar from "../../shared/components/TopBar.vue";
import { boot, go, initials, tone } from "../../shared/api.js";

const user_items = inject("user_items");
const items = computed(() => user_items.value.filter((i) => i.key !== "profile"));
const LABELS = { settings: "บัญชีและการแสดงผล" };
const employee = boot.employee || {};
const name = employee.employee_name || boot.full_name;
const photo = boot.user_image || employee.image;
const ROWS = [
	{ view: "pay", label: "เงินเดือนและสลิป", note: "ตัวเลขซ่อนไว้ แตะรูปตาเพื่อดู", icon: "wallet" },
	{ view: "dayoff", label: "จองกะ", note: "เลือกเสาร์หรืออาทิตย์ที่มาทำงาน", icon: "sun" },
];
</script>
