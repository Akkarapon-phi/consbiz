<!-- หน้าเต็มของพนักงาน (hr-employee/<รหัส>, API consbiz.hr_people.get_employee) ข้อมูลชุดเดียวกับแผงตัวอย่าง (EmployeePanel.vue) -->
<template>
	<div>
		<TopBar :title="data?.info.employee_name || 'พนักงาน'" back_to="hr-employees" />
		<div class="ss-content">
			<LoadError v-if="failed" @retry="load" />
			<section v-else class="ss-work-card hr-emp-page">
				<EmployeePanel :data="data" />
			</section>
		</div>
	</div>
</template>

<script setup>
import { ref, watch } from "vue";
import TopBar from "../../../shared/components/TopBar.vue";
import LoadError from "../../../shared/components/LoadError.vue";
import EmployeePanel from "./EmployeePanel.vue";
import { call, show_error, state } from "../../../shared/api.js";

const data = ref(null);
const failed = ref(false);
async function load() {
	failed.value = false;
	data.value = null;
	try {
		data.value = await call("consbiz.hr_people.get_employee", { name: state.route.params.name });
	} catch (error) {
		show_error(error);
		failed.value = true;
	}
}
watch(() => state.route.params.name, load, { immediate: true });
</script>

