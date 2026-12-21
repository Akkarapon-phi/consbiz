<!-- ปุ่มเรียงของรายการ: ปุ่มทิศทาง + ช่องเลือกฟิลด์ (ใช้บนจอที่ไม่มีหัวตารางให้กดเรียง)
     emit sort(key): key เดิม = กลับทิศ, key ใหม่ = เรียงตามฟิลด์นั้น -->
<template>
	<span class="ss-sort-btn">
		<button
			type="button"
			class="ss-sort-btn-order"
			:aria-label="order === 'asc' ? 'เรียงน้อยไปมาก กดเพื่อกลับทิศ' : 'เรียงมากไปน้อย กดเพื่อกลับทิศ'"
			@click="$emit('sort', sort)"
		>
			<Icon :name="order === 'asc' ? 'sort-asc' : 'sort-desc'" :size="16" :stroke="2.2" />
		</button>
		<SelectBox
			:model-value="sort"
			:options="options"
			variant="tool"
			label="เรียงตาม"
			@change="(key) => $emit('sort', key)"
		/>
	</span>
</template>

<script setup>
import Icon from "./Icon.vue";
import SelectBox from "./SelectBox.vue";

defineProps({ options: Array, sort: String, order: String });
defineEmits(["sort"]);
</script>
