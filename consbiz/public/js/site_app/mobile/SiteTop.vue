<!-- แถบบนของหน้างานบนมือถือแบบใหม่: หน้าเมนูหลัก = ชื่อหน้า + โครงการ (แตะเพื่อเปลี่ยน) หน้าย่อย = ชื่อ + บรรทัดรอง -->
<template>
	<TopBar :title="title" :subtitle="sub" :back_to="back_to" :back_params="back_params" no_project>
		<template #title>
			<button v-if="!back_to" type="button" class="m-home-title" :aria-label="`${title} โครงการ ${project || 'ยังไม่เลือก'} แตะเพื่อเปลี่ยน`" @click="pick()"><b>{{ title }}</b><small><span>{{ project || "เลือกโครงการ" }}</span><Icon name="chevron-down" :size="13" /></small></button>
			<div v-else class="m-home-title"><b class="st-one">{{ title }}</b><small v-if="sub"><span>{{ sub }}</span></small></div>
		</template>
		<template #actions><slot /></template>
	</TopBar>
</template>

<script setup>
import { computed, inject } from "vue";
import Icon from "../../shared/components/Icon.vue";
import TopBar from "../../shared/components/TopBar.vue";
import { state } from "../../shared/api.js";

defineProps({ title: { type: String, default: "" }, sub: { type: String, default: "" }, back_to: { type: [String, Boolean], default: "" }, back_params: { type: Object, default: () => ({}) } });
const pick = inject("open_project_picker");
const project = computed(() => state.project?.project_name || state.project?.name || "");
</script>
