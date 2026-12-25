<!-- ทรัพยากรบนมือถือ (วัสดุที่ต้องสั่ง / ยอดวัสดุ / คนและเครื่องจักร): ตัวกรอง + แถว แทนตารางกว้าง
     rows = [{ key, title, sub, lines: [], tag, tone, value, unit, checked?, late? }] checked มีค่า = ติ๊กเลือกได้ -->
<template>
	<div class="m-page st-stuff">
		<div v-if="filters.length" ref="strip" class="m-tabs" role="tablist" aria-label="กรองรายการ"><button v-for="f in filters" :key="f.value" type="button" role="tab" :aria-selected="modelValue === f.value" :class="{ 'is-active': modelValue === f.value }" @click="$emit('update:modelValue', f.value)">{{ f.label }}<span>{{ f.count }}</span></button></div>
		<div v-if="!rows.length" class="m-empty"><i><Icon name="check" :size="26" /></i><b>ไม่มีรายการในตัวกรองนี้</b></div>
		<div v-else class="m-rows">
			<component :is="r.checked === undefined ? 'div' : 'button'" v-for="r in rows" :key="r.key" :type="r.checked === undefined ? undefined : 'button'" class="m-row m-todo" :role="r.checked === undefined ? undefined : 'checkbox'" :aria-checked="r.checked" @click="r.checked !== undefined && $emit('toggle', r)">
				<i v-if="r.checked !== undefined" class="st-tick" :class="{ 'is-on': r.checked }"><Icon v-if="r.checked" name="check" :size="15" :stroke="3" /></i>
				<span><b>{{ r.title }}</b><small v-if="r.sub">{{ r.sub }}</small><small v-for="l in r.lines" :key="l">{{ l }}</small></span>
				<span class="st-end st-big"><b :class="{ 'is-late': r.late }">{{ r.value }}</b><small>{{ r.unit }}</small><em v-if="r.tag" class="m-status" :class="`is-${r.tone}`">{{ r.tag }}</em></span>
			</component>
		</div>
	</div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import Icon from "../../shared/components/Icon.vue";

defineProps({ modelValue: { type: String, default: "" }, filters: { type: Array, default: () => [] }, rows: { type: Array, required: true } });
defineEmits(["update:modelValue", "toggle"]);
// แท็บที่เปิดไว้ต้องเห็นตั้งแต่แรก
const strip = ref(null);
onMounted(() => strip.value?.scrollTo({ left: strip.value.querySelector(".is-active")?.offsetLeft - 72 || 0 }));
</script>
