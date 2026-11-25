<template>
	<section v-if="always || links.length" class="ss-act-block">
		<h3>เอกสารที่เกี่ยวข้อง</h3>
		<div v-if="links.length" class="ss-flow">
			<button
				v-for="l in links"
				:key="l.doctype + l.name"
				type="button"
				class="ss-flow-item"
				@click="$emit('open', l)"
			>
				<Icon
					:name="l.dir === 'before' ? 'chevron-left' : 'chevron-right'"
					:size="16"
				/>
				<span class="ss-flow-main">
					<small>{{ label(l.doctype) }}</small>
					<b>{{ l.name }}</b>
				</span>
				<span class="ss-tag" :class="`tone-${l.status_tone}`">{{
					l.status_label
				}}</span>
			</button>
		</div>
		<p v-else class="ss-act-muted">ยังไม่มีเอกสารที่เกี่ยวข้อง</p>
	</section>
</template>

<script setup>
import Icon from "../components/Icon.vue";

defineProps({ links: Array, label: Function, always: Boolean });
defineEmits(["open"]);
</script>
