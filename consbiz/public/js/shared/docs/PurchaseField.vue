<template>
	<div class="ss-po-field">
		<dt>{{ label }}</dt>
		<dd :class="{ 'is-empty': !display }">
			<InlineEdit
				v-if="editable"
				:model-value="value"
				:label="label"
				:fieldtype="fieldtype"
				:display="display"
				add_label=""
				editable
				:save="save"
			/>
			<slot v-else><Icon v-if="icon && display" :name="icon" :size="15" />{{ display || "—" }}</slot>
		</dd>
	</div>
</template>

<script setup>
import { computed } from "vue";
import { thai_date } from "../api.js";
import InlineEdit from "../components/InlineEdit.vue";
import Icon from "../components/Icon.vue";

const props = defineProps({
	label: String,
	value: [String, Number],
	fieldtype: String,
	icon: String,
	editable: Boolean,
	save: Function,
});
const display = computed(() => props.fieldtype === "Date" ? thai_date(props.value, { year: 'full' }) : String(props.value ?? ""));
</script>
