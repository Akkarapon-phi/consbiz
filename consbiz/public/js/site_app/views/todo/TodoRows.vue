<!-- แถวงาน: วงกลม = ขั้นของงาน (กด = ทำเสร็จ ส่งตรวจ เมื่อเป็นงานที่ทำได้) ชื่อ แล้วป้าย โครงการ / กำหนด / % / คน -->
<template>
	<div class="td-rows">
		<div v-for="r in rows" :key="r.name" class="td-row" :class="{ 'is-done': r.status === 'Done' }">
			<component :is="can_finish(r) ? 'button' : 'span'" :type="can_finish(r) ? 'button' : undefined" class="td-tap" :aria-label="can_finish(r) ? `ทำเสร็จแล้ว: ${r.title}` : undefined" :title="can_finish(r) ? 'ทำเสร็จแล้ว' : undefined" @click="can_finish(r) && $emit('done', r)">
				<i class="td-dot" :class="`is-${r.status.replace(' ', '-').toLowerCase()}`"><Icon name="check" :size="13" :stroke="3" /></i>
			</component>
			<button type="button" class="td-main" @click="go('todo-item', { name: r.name })">
				<b>{{ r.title }}</b>
				<span class="td-tags">
					<em v-if="!hide_project">{{ r.project_name }}</em>
					<em v-if="tag(r)" class="td-pill" :class="`is-${tag(r).tone}`">{{ tag(r).label }}</em>
					<em v-if="r.items_total" class="td-pct"><span class="td-track"><BarFill tag="i" :value="r.progress" /></span>{{ Math.round(r.progress) }}%</em>
					<em v-if="!r.by_me">จาก {{ users[r.assigned_by] }}</em>
				</span>
			</button>
			<span v-if="people" class="td-who" :title="r.assignees.map((u) => users[u]).join(', ')"><span class="ss-avatar" :class="`tone-${tone(r.assignees[0] || '')}`">{{ initials(users[r.assignees[0]] || "?") }}</span><small v-if="r.assignees.length > 1">+{{ r.assignees.length - 1 }}</small></span>
		</div>
	</div>
</template>

<script setup>
import BarFill from "../../../shared/components/BarFill.vue";
import Icon from "../../../shared/components/Icon.vue";
import { go, initials, tone } from "../../../shared/api.js";
import { can_finish, pill } from "./todo.js";

const props = defineProps({ rows: Array, users: Object, today: String, hide_project: Boolean, people: Boolean });
defineEmits(["done"]);
const tag = (r) => pill(r, props.today);
</script>
