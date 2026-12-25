<!-- แก้แผนงานในแอป: หน้าเต็มจอของแอปเอง (ไม่ใช้ desk) โครง = แถบบน / แถบเครื่องมือแบ่งแท็บ / ตาราง + Gantt / แผงงาน / แถบสถานะ
     state + การคำนวณ = planner/planner.js (schedule.js ชุดเดียวกับหน้า Gantt ของระบบเต็ม, API เดิม get_schedule_data / save_tasks)
     ตาราง + Gantt = planner/PlanSheet.vue, รายละเอียดงาน = planner/PlanInspector.vue (จอ ≥1100 แผงขวา, เล็กกว่า = Sheet)
     ออกจากหน้า: บันทึกงานค้างก่อน (planner.flush) บันทึกไม่ได้ถามก่อนทิ้ง
     readonly = หน้า "แผนงาน" (Plan.vue) ใช้หน้าจอชุดนี้แบบดูอย่างเดียว: ไม่มีลากแถบ/แก้ค่า/บันทึก (p.can_write = false) -->
<template>
	<div class="ss-planner" :class="{ 'has-side': side_task }">
		<TopBar
			:title="readonly ? 'แผนงาน' : 'แก้ไขแผนงาน'"
			:subtitle="p.data?.project_name || state.project?.project_name"
			:back_to="readonly ? undefined : 'plan'"
			:no_project="!readonly"
		>
			<template #actions>
				<template v-if="readonly">
					<slot name="actions" />
					<!-- มีแถวแท็บ = ปุ่มอยู่ขวาของแท็บ ไม่มีแผนงาน (ไม่มีแถวแท็บ) ยังต้องโหลดใหม่ได้ -->
					<button
						v-if="error"
						type="button"
						class="ss-icon-btn"
						:class="{ 'is-spinning': p.loading }"
						aria-label="โหลดใหม่"
						@click="reload"
					>
						<Icon name="refresh" :size="20" />
					</button>
				</template>
				<template v-else>
					<span
						v-if="p.data"
						class="ss-tag pl-save-state"
						:class="`tone-${p.save_status.tone}`"
						:title="p.save_status.label"
						>{{ p.save_status.label }}</span
					>
					<button
						type="button"
						class="ss-icon-btn"
						aria-label="ย้อนกลับการแก้ไข"
						title="ย้อนกลับ (Ctrl+Z)"
						:disabled="!p.history.past.length"
						@click="p.undo()"
					>
						<Icon name="undo" :size="20" />
					</button>
					<button
						type="button"
						class="ss-icon-btn"
						aria-label="ทำซ้ำ"
						title="ทำซ้ำ (Ctrl+Y)"
						:disabled="!p.history.future.length"
						@click="p.redo()"
					>
						<Icon name="redo" :size="20" />
					</button>
					<button
						v-if="p.can_write"
						type="button"
						class="ss-btn ss-btn--primary pl-save"
						aria-label="บันทึก"
						:disabled="!p.dirty || p.saving"
						@click="p.save()"
					>
						<Icon name="save" :size="14" /> <span>บันทึก</span>
					</button>
				</template>
			</template>
		</TopBar>

		<template v-if="error">
			<div class="ss-content ss-content--full">
				<Empty icon="layers" :title="error" :text="readonly ? 'สร้างแผนงานก่อสร้างของโครงการในระบบเต็มก่อน' : 'แก้แผนงานได้เฉพาะผู้ที่มีสิทธิ์แก้ไขแผนงานก่อสร้าง'" />
			</div>
		</template>

		<template v-else>
			<div class="pl-ribbon">
				<div class="pl-tabs-row">
					<div class="pl-tabs" role="tablist">
						<button
							v-for="tab in TABS"
							:key="tab.value"
							type="button"
							role="tab"
							:aria-selected="settings.tab === tab.value"
							:class="{ 'is-active': settings.tab === tab.value }"
							@click="settings.tab = tab.value"
							@dblclick="tab.value !== 'print' && toggle_ribbon()"
						>
							{{ tab.label }}
						</button>
					</div>
					<div class="pl-tabs-actions">
						<button
							v-if="settings.tab !== 'print'"
							type="button"
							class="ss-icon-btn"
							:title="ribbon_toggle_label"
							:aria-label="ribbon_toggle_label"
							:aria-expanded="!ribbon_collapsed"
							aria-controls="pl-tools"
							@click="toggle_ribbon"
						>
							<Icon :name="ribbon_collapsed ? 'chevron-down' : 'chevron-up'" :size="17" />
						</button>
						<button
							v-if="readonly"
							type="button"
							class="ss-icon-btn"
							:class="{ 'is-spinning': p.loading }"
							aria-label="โหลดใหม่"
							title="โหลดใหม่"
							@click="reload"
						>
							<Icon name="refresh" :size="17" />
						</button>
						<button
							v-if="p.name"
							type="button"
							class="ss-icon-btn"
							aria-label="ตัวเลือกแผนงานเพิ่มเติม"
							title="ตัวเลือกแผนงานเพิ่มเติม"
							aria-haspopup="menu"
							:aria-expanded="Boolean(menu?.anchor)"
							@click="toggle_plan_menu"
						>
							<Icon name="more" :size="18" />
						</button>
						<!-- ปุ่มหลักของหน้า: ขวาสุดของแถวแท็บ สีเข้ม -->
						<button
							v-if="readonly && p.data?.can_write"
							type="button"
							class="ss-btn ss-btn--primary ss-plan-edit-btn"
							aria-label="แก้ไขแผนงาน"
							title="แก้ไขแผนงาน"
							@click="go('plan-edit', { cm: p.name })"
						>
							<Icon name="pen" :size="15" /> <span>แก้ไขแผนงาน</span>
						</button>
					</div>
				</div>

				<div
					v-if="settings.tab !== 'print'"
					id="pl-tools"
					ref="tools_row"
					class="pl-tools"
					:class="{ 'is-collapsed': ribbon_collapsed }"
					@scroll="columns_open = false"
				>
					<div class="pl-group" role="group" aria-label="มุมมองหลัก">
						<button
							v-for="option in BOARD_OPTIONS"
							:key="option.value"
							type="button"
							class="pl-tool"
							:class="{ 'is-on': settings.board === option.value }"
							:aria-pressed="settings.board === option.value"
							:aria-label="option.label"
							:title="option.label"
							@click="settings.board = option.value"
						>
							<Icon :name="option.icon" :size="18" />
							<span class="pl-tool-label">{{ option.label }}</span>
						</button>
					</div>
					<template v-if="settings.tab === 'plan'">
						<div v-if="settings.board === 'tasks'" class="pl-group">
							<div :title="filter_label">
								<SelectBox v-model="filter" :options="filter_options" variant="tool" :label="filter_label">
									<template #prefix><Icon name="sliders" :size="18" /></template>
								</SelectBox>
							</div>
						</div>
						<div v-if="!readonly" class="pl-group">
							<span
								class="pl-tool pl-plan-state"
								:class="{ 'is-confirmed': plan_confirmed }"
								role="img"
								:aria-label="plan_confirmed ? 'ยืนยันแล้ว' : 'กำลังวางแผน'"
								:title="plan_confirmed ? 'ยืนยันแล้ว · มีแผนสัญญาแล้ว โครงสร้างงานล็อก งานเพิ่ม-ลดใช้ Variation Order' : 'กำลังวางแผน · แก้โครงสร้างงานได้จนกว่าจะบันทึกแผนสัญญาชุดแรก'"
							>
								<Icon :name="plan_confirmed ? 'check' : 'clipboard'" :size="18" />
								<span class="pl-tool-label">{{ plan_confirmed ? "ยืนยันแล้ว" : "กำลังวางแผน" }}</span>
							</span>
						</div>
						<div v-if="p.can_write && !readonly && plan_confirmed && p.data?.can_unconfirm" class="pl-group">
							<button type="button" class="pl-tool" title="ลบแผนสัญญาทุกชุด แล้วกลับไปแก้โครงสร้างงาน" aria-label="ยกเลิกการยืนยัน" :disabled="p.saving" @click="open_structure('unconfirm')">
								<Icon name="undo" :size="18" /><span class="pl-tool-label">ยกเลิกการยืนยัน</span>
							</button>
						</div>
						<div v-if="p.can_write && !readonly && !plan_confirmed" class="pl-group">
							<button type="button" class="pl-tool" title="เพิ่มงาน" aria-label="เพิ่มงาน" :disabled="p.saving" @click="open_structure('add')">
								<Icon name="plus" :size="18" /><span class="pl-tool-label">เพิ่มงาน</span>
							</button>
							<button type="button" class="pl-tool" title="เพิ่มงานย่อยใต้งานที่เลือก" aria-label="เพิ่มงานย่อย" :disabled="p.saving || targets.length !== 1" @click="open_structure('add_child')">
								<Icon name="corner-down-right" :size="18" /><span class="pl-tool-label">เพิ่มงานย่อย</span>
							</button>
							<button type="button" class="pl-tool" title="Indent (เลือกหลายงานด้วย Shift)" aria-label="Indent" :disabled="p.saving || !targets.length" @click="run_structure('indent')">
								<Icon name="indent" :size="18" /><span class="pl-tool-label">Indent</span>
							</button>
							<button type="button" class="pl-tool" title="Outdent (เลือกหลายงานด้วย Shift)" aria-label="Outdent" :disabled="p.saving || !targets.length" @click="run_structure('outdent')">
								<Icon name="outdent" :size="18" /><span class="pl-tool-label">Outdent</span>
							</button>
							<button type="button" class="pl-tool" title="ลบงานที่เลือก" aria-label="ลบงาน" :disabled="p.saving || !targets.length" @click="open_structure('delete')">
								<Icon name="trash" :size="18" /><span class="pl-tool-label">ลบงาน</span>
							</button>
						</div>
						<div class="pl-group" role="group" aria-label="Cut-off">
							<div class="pl-date" :title="cutoff_label">
								<DateInput v-model="p.cutoff" variant="cell" :label="cutoff_label" />
								<span class="pl-tool-label" aria-hidden="true">Cut-off</span>
							</div>
							<button type="button" class="pl-tool" title="ตั้งวัน Cut-off เป็นวันนี้" aria-label="ตั้งวัน Cut-off เป็นวันนี้" @click="cutoff_today">
								<Icon name="calendar" :size="18" /><span class="pl-tool-label">วันนี้</span>
							</button>
							<button
								type="button"
								class="pl-tool"
								title="เลื่อนไปวัน Cut-off"
								aria-label="เลื่อนไปวัน Cut-off"
								:disabled="!timeline"
								@click="timeline?.scroll_to_day(p.cutoff_day)"
							>
								<Icon name="crosshair" :size="18" /><span class="pl-tool-label">เลื่อนไป</span>
							</button>
						</div>
						<div class="pl-group">
							<button
								type="button"
								class="pl-tool"
								:class="{ 'is-on': inspector_open }"
								title="รายละเอียดงาน"
								aria-label="รายละเอียดงาน"
								:aria-pressed="inspector_open"
								:disabled="!selected_task"
								@click="toggle_inspector"
							>
								<Icon name="panel-right" :size="18" /><span class="pl-tool-label">รายละเอียดงาน</span>
							</button>
						</div>
						<div v-if="p.can_write && !readonly" class="pl-group pl-group--autosave">
							<button
								type="button"
								role="switch"
								class="pl-tool pl-autosave"
								:class="{ 'is-on': p.auto_save }"
								:aria-checked="p.auto_save"
								aria-label="บันทึกอัตโนมัติ"
								title="บันทึกอัตโนมัติ"
								@click="p.auto_save = !p.auto_save"
							>
								<span class="pl-switch-track" aria-hidden="true"><i></i></span>
								<span class="pl-tool-label">บันทึกอัตโนมัติ</span>
							</button>
						</div>
					</template>

					<template v-else-if="settings.tab === 'view'">
						<div class="pl-group">
							<button
								ref="columns_btn"
								type="button"
								class="pl-tool"
								title="คอลัมน์"
								aria-label="คอลัมน์"
								aria-haspopup="menu"
								:aria-expanded="columns_open"
								@click="toggle_columns"
							>
								<span class="pl-tool-icon"><Icon name="panel" :size="18" /><Icon name="chevron-down" :size="12" /></span>
								<span class="pl-tool-label">คอลัมน์</span>
							</button>
							<div :title="level_label">
								<SelectBox
									v-model="settings.level"
									:options="level_options"
									variant="tool"
									:label="level_label"
									@update:model-value="(v) => sheet?.set_level(v)"
								>
									<template #prefix><Icon name="list-ordered" :size="18" /></template>
								</SelectBox>
							</div>
						</div>
						<div class="pl-group" role="group" aria-label="แกนเวลา">
							<div :title="scale_label">
								<SelectBox v-model="settings.scale" :options="SCALE_OPTIONS" variant="tool" :label="scale_label">
									<template #prefix><Icon name="calendar" :size="18" /></template>
								</SelectBox>
							</div>
							<div class="pl-zoom" role="group" aria-label="ซูม">
								<button type="button" class="pl-tool" title="ย่อ" aria-label="ย่อ" @click="zoom(-1)">
									<Icon name="minus" :size="14" /><span class="pl-tool-label">ย่อ</span>
								</button>
								<span>{{ Math.round(settings.zoom * 100) }}%</span>
								<button type="button" class="pl-tool" title="ขยาย" aria-label="ขยาย" @click="zoom(1)">
									<Icon name="plus" :size="14" /><span class="pl-tool-label">ขยาย</span>
								</button>
							</div>
						</div>
						<div class="pl-group">
							<SplitButton
								label="S-Curve"
								action_label="S-Curve"
								menu_label="เลือกเส้น S-Curve"
								icon="trending"
								:pressed="curve_visible"
								:items="curve_items"
								@toggle="settings.show.curve = !curve_visible"
							/>
							<SplitButton
								label="ตาราง %"
								action_label="ตาราง %"
								menu_label="เลือกแถวตาราง %"
								icon="grid"
								:pressed="summary_visible"
								:items="summary_items"
								@toggle="settings.show.summary = !summary_visible"
							/>
						</div>
						<div class="pl-group" role="group" aria-label="แสดงบนแถบ">
							<template v-for="toggle in toggles" :key="toggle.key">
								<SplitButton
									v-if="toggle.key === 'baseline'"
									:label="toggle.label"
									:detail="baseline_title"
									:action_label="toggle.label"
									menu_label="เลือกชุดแผนสัญญา"
									:icon="toggle.icon"
									:pressed="settings.show.baseline"
									:items="baseline_options"
									@toggle="settings.show.baseline = !settings.show.baseline"
								/>
								<button
									v-else
									type="button"
									class="pl-tool"
									:class="{ 'is-on': settings.show[toggle.key] }"
									:title="`แสดงหรือซ่อน${toggle.label}`"
									:aria-label="toggle.label"
									:aria-pressed="settings.show[toggle.key]"
									@click="settings.show[toggle.key] = !settings.show[toggle.key]"
								>
									<Icon :name="toggle.icon" :size="18" /><span class="pl-tool-label">{{ toggle.label }}</span>
								</button>
							</template>
						</div>
					</template>
				</div>
			</div>

			<div class="pl-main">
				<div class="pl-canvas">
					<div v-if="!p.data" class="pl-loading"><Skeleton :rows="8" /></div>
					<ResourceBoard
						v-else-if="settings.board === 'resources'"
						ref="board"
						:p="p"
						:settings="settings"
						@open="open_from_board"
					/>
					<ResourceMonthly v-else-if="settings.board === 'monthly'" :p="p" />
					<PlanSheet
						v-else
						ref="sheet"
						:p="p"
						:settings="settings"
						:selected="selected"
						:multi="multi"
						:context="menu?.task"
						:filter="filter"
						@select="select"
						@details="open_task"
						@context="open_menu"
						@resources="(task) => open_task(task, 'resources')"
					/>
				</div>
				<!-- ทับตาราง ย่อ-หุบของงานพิมพ์แยกจากตาราง ตัวกรองใช้ร่วมกัน -->
				<PlanPrint v-if="settings.tab === 'print' && p.data" :p="p" :settings="settings" :kept="sheet?.filtered_names ?? null" :is_table_collapsed="sheet?.is_collapsed" />
				<Transition name="pl-side">
					<aside v-if="side_task" class="pl-side">
						<PlanInspector v-model:tab="inspector_tab" :p="p" :task="side_task" @close="close_inspector" />
					</aside>
				</Transition>
			</div>

			<!-- มือถือ: เลือกงานแล้วแถบล่างบอกงานนั้น พร้อมปุ่มเปิดรายละเอียด -->
			<footer v-if="picked" class="pl-statusbar pl-picked">
				<span><b>{{ picked.item_name }}</b><small>{{ picked.wbs }} · จริง {{ pct_of(picked, "actual_pct") }}% แผน {{ pct_of(picked, "plan_pct") }}%</small></span>
				<button type="button" class="ss-btn ss-btn--primary" @click="open_task(picked)">รายละเอียด</button>
				<button type="button" class="ss-icon-btn" aria-label="เลิกเลือกงาน" @click="selected = null"><Icon name="x" :size="18" /></button>
			</footer>
			<footer v-else-if="p.data" class="pl-statusbar">
				<span><b>{{ s.tasks }}</b> งาน</span>
				<span v-if="settings.show.critical" class="is-rose"><b>{{ s.critical }}</b> วิกฤต</span>
				<span :class="{ 'is-amber': s.late }"><b>{{ s.late }}</b> ช้ากว่าแผน</span>
				<span class="pl-sb-hide-sm">จบ <b>{{ s.finish ? thai_date(s.finish, { year: true }) : "-" }}</b></span>
				<span class="pl-sb-sep"></span>
				<span class="pl-sb-pct is-plan">แผน <b>{{ s.plan.toFixed(3) }}%</b></span>
				<span class="pl-sb-pct is-actual">จริง <b>{{ s.actual.toFixed(3) }}%</b></span>
				<span v-if="s.baseline !== null" class="pl-sb-pct is-base pl-sb-hide-sm"
					>แผนสัญญา <b>{{ s.baseline.toFixed(3) }}%</b></span
				>
				<span class="pl-sb-hide-sm" :class="s.actual - s.plan < -0.005 ? 'is-rose' : 'is-green'">
					<b>{{ s.actual - s.plan >= 0 ? "+" : "" }}{{ (s.actual - s.plan).toFixed(3) }}</b>
				</span>
				<span class="pl-sb-grow"></span>
				<span v-if="p.data.can_view_value" class="pl-sb-hide-sm">มูลค่า <b>{{ money(s.amount) }}</b></span>
			</footer>
		</template>

		<Teleport to="#ss-layer">
			<Transition name="ss-pop-menu">
				<ul v-if="columns_open" ref="columns_menu" class="ss-select-menu pl-columns-menu" :style="columns_pos">
					<li
						v-for="(col, i) in settings.column_order"
						:key="col"
						:class="{
							'is-dragging': drag_column === i,
							'is-drop-before': drag_column !== null && drop_column === i && drag_column > i,
							'is-drop-after': drag_column !== null && drop_column === i && drag_column < i,
						}"
					>
						<button
							type="button"
							class="pl-column-move"
							:aria-label="`ย้าย ${COLUMNS[col].label} (ลูกศรขึ้น/ลง)`"
							title="ลากเพื่อย้ายตำแหน่ง"
							@pointerdown="column_drag_start($event, i)"
							@pointermove="column_drag_move"
							@pointerup="column_drag_end"
							@pointercancel="column_drag_cancel"
							@keydown.up.prevent="move_column(i, i - 1)"
							@keydown.down.prevent="move_column(i, i + 1)"
						>
							<Icon name="grip" :size="14" :stroke="2.6" />
						</button>
						<label>
							<input type="checkbox" :checked="settings.columns.includes(col)" @change="toggle_column(col)" />
							<span>{{ COLUMNS[col].label }}</span>
						</label>
					</li>
				</ul>
			</Transition>
		</Teleport>

		<Sheet :open="!!structure_mode" :title="structure_title" @close="structure_mode = null">
			<p v-if="structure_mode === 'delete'" class="ss-muted">
				ลบ {{ targets.length }} งานที่เลือก ลบแล้วย้อนกลับไม่ได้ และลบได้เฉพาะงานที่เพิ่มในแผนและยังไม่ถูกใช้
			</p>
			<p v-else-if="structure_mode === 'unconfirm'" class="ss-muted">
				ลบแผนสัญญาทั้ง {{ p.baselines.length }} ชุด แล้วกลับไปแก้โครงสร้างงานได้ ลบแล้วย้อนกลับไม่ได้ ต้องบันทึกแผนสัญญาใหม่ที่หน้า Gantt ของระบบเต็ม
			</p>
			<div v-else class="ss-form">
				<label class="ss-field">
					<span class="ss-field-label">ชื่องาน</span>
					<input ref="structure_input" v-model="structure_name" class="ss-input" @keydown.enter="confirm_structure" />
				</label>
				<p class="ss-muted">งานที่เพิ่มในแผนมีมูลค่า 0 ไม่มีผลต่อ % ความคืบหน้ารวม บันทึกทันทีและย้อนกลับด้วย Undo ไม่ได้</p>
			</div>
			<template #footer>
				<button
					type="button"
					class="ss-btn ss-btn--block ss-btn--lg"
					:class="structure_needs_name ? 'ss-btn--primary' : 'ss-btn--danger'"
					:disabled="p.saving || (structure_needs_name && !structure_name.trim())"
					@click="confirm_structure"
				>
					{{ structure_mode === "unconfirm" ? "ยกเลิกการยืนยัน" : structure_mode === "delete" ? "ลบงาน" : "เพิ่มงาน" }}
				</button>
			</template>
		</Sheet>

		<Sheet v-if="!wide" inline :open="!!inspector_task" :title="inspector_task?.item_name" @close="close_inspector">
			<PlanInspector v-if="inspector_task" v-model:tab="inspector_tab" :p="p" :task="inspector_task" :closable="false" />
		</Sheet>

		<PlanMenu :menu="menu" @close="menu = null" />
	</div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from "vue";
import Icon from "../../../shared/components/Icon.vue";
import TopBar from "../../../shared/components/TopBar.vue";
import Skeleton from "../../../shared/components/Skeleton.vue";
import Empty from "../../../shared/components/Empty.vue";
import Sheet from "../../../shared/components/Sheet.vue";
import SelectBox from "../../../shared/components/SelectBox.vue";
import SplitButton from "../../../shared/components/SplitButton.vue";
import DateInput from "../../../shared/components/DateInput.vue";
import PlanSheet from "./planner/PlanSheet.vue";
import PlanInspector from "./planner/PlanInspector.vue";
import PlanMenu from "./planner/PlanMenu.vue";
import PlanPrint from "./planner/PlanPrint.vue";
import ResourceBoard from "./planner/ResourceBoard.vue";
import ResourceMonthly from "./planner/ResourceMonthly.vue";
import {
	COLUMNS,
	CURVE_ITEMS,
	DEFAULT_COLUMNS,
	SUMMARY_ROWS,
	TASK_FILTERS,
	create_planner,
	task_matches,
	view_curves,
	view_summary,
} from "./planner/planner.js";
import { ask, call, go, money, set_leave_guard, show_error, state, thai_date } from "../../../shared/api.js";
import { from_day, today } from "../../../construction_management/schedule.js";

const props = defineProps({
	params: { type: Object, default: () => ({}) },
	readonly: Boolean,
});

const STORAGE = "consbiz.planner.settings";
const REFRESH_INTERVAL = 30000;
const TABS = [
	{ value: "plan", label: "แผนงาน" },
	{ value: "view", label: "มุมมอง" },
	{ value: "print", label: "พิมพ์" },
];
const SCALE_OPTIONS = [
	{ value: "day", label: "วัน" },
	{ value: "week", label: "สัปดาห์" },
	{ value: "month", label: "เดือน" },
];
const BOARD_OPTIONS = [
	{ value: "tasks", label: "งาน", icon: "list" },
	{ value: "resources", label: "ทรัพยากร", icon: "users" },
	{ value: "monthly", label: "สรุปรายเดือน", icon: "grid" },
];
const ZOOMS = [0.5, 0.67, 0.8, 1, 1.25, 1.5, 2];
const TOGGLES = [
	{ key: "links", label: "งานก่อนหน้า", icon: "link" },
	{ key: "critical", label: "สายงานวิกฤต", icon: "flag" },
	{ key: "baseline", label: "แถบแผนสัญญา", icon: "layers" },
	{ key: "labels", label: "ชื่อบนแถบ", icon: "list" },
	{ key: "split", label: "% แผนที่แบ่ง", icon: "hash" },
	{ key: "progress", label: "% แผน/จริงท้ายแถบ", icon: "pin" },
];
// มือถือมีคอลัมน์ชื่องานแล้ว ไม่มีชื่อบนแถบ
const toggles = computed(() => (sheet.value?.compact ? TOGGLES.filter((t) => t.key !== "labels") : TOGGLES));
const OPTIONAL_COLUMNS = ["boq_wbs", "start_date", "end_date", "duration", "predecessors", "plan_pct", "actual_pct", "diff", "status", "total_float"];

const filter = ref("all");
const tools_row = ref(null);
const sheet = ref(null);
const board = ref(null);
const timeline = computed(() => sheet.value || board.value);
const error = ref("");
const selected = ref(null);
const inspector_open = ref(false);
const inspector_tab = ref("main");
const menu = ref(null);

function saved_settings() {
	try {
		return JSON.parse(localStorage.getItem(STORAGE) || "{}");
	} catch {
		return {};
	}
}
const initial = saved_settings();
function saved_visibility(key, selections) {
	// ก่อนมี split button ค่ารายเส้น/แถวมีผลเหนือปุ่มเปิดปิดรุ่นแรก
	if (initial.visibility_version !== 2 && selections) return null;
	return initial.show?.[key] ?? null;
}
const settings = reactive({
	tab: "plan",
	// มือถือเห็นรายเดือนก่อน ช่องรายสัปดาห์กว้างจนเห็นได้แค่ 2 สัปดาห์
	scale: window.innerWidth < 768 ? "month" : "week",
	zoom: 1,
	level: null,
	columns: [...DEFAULT_COLUMNS],
	// board = มุมมองหลัก: tasks / resources (Gantt ทรัพยากร) / monthly (สรุปรายเดือน)
	board: "tasks",
	// widths = ความกว้างคอลัมน์ที่ลากเอง, pane_w = ความกว้างฝั่งตารางที่ลากตัวแบ่ง (null = พอดีคอลัมน์)
	widths: {},
	pane_w: null,
	...initial,
	baselines: initial.baselines ?? {},
	visibility_version: 2,
	curve_lines: initial.curve_lines ?? {},
	summary_rows: initial.summary_rows ?? {},
	// column_order = ลำดับคอลัมน์ทั้งหมดในเมนู (รวมที่ซ่อนอยู่ เปิดกลับแล้วอยู่ที่เดิม) wbs/ชื่องาน อยู่ต้นตารางเสมอ
	column_order: [
		...(initial.column_order || []).filter((key) => OPTIONAL_COLUMNS.includes(key)),
		...OPTIONAL_COLUMNS.filter((key) => !(initial.column_order || []).includes(key)),
	],
	show: {
		links: true, critical: true, baseline: true, labels: true, split: true, progress: true,
		...initial.show,
		curve: saved_visibility("curve", initial.curve_lines),
		summary: saved_visibility("summary", initial.summary_rows),
	},
});
watch(() => settings.tab, () => {
	if (tools_row.value) tools_row.value.scrollLeft = 0;
});
const p = create_planner({
	readonly: props.readonly,
	get_viewed_baseline: (cm) => settings.baselines[cm],
});
const s = computed(() => p.summary);
const compact_viewport = window.innerWidth < 768 || window.innerHeight < 800;
const ribbon_collapsed = computed(() => settings.ribbon_collapsed ?? compact_viewport);
const ribbon_toggle_label = computed(() => ribbon_collapsed.value ? "กางแถบเครื่องมือ" : "ย่อแถบเครื่องมือ");

function toggle_ribbon() {
	settings.ribbon_collapsed = !ribbon_collapsed.value;
	columns_open.value = false;
}
watch(
	settings,
	() => {
		try {
			localStorage.setItem(STORAGE, JSON.stringify(settings));
		} catch {
			// โหมดส่วนตัว: ไม่จำ
		}
	},
	{ deep: true }
);

// จอ ≥1100 = แผงขวา, เล็กกว่า = Sheet
const wide_query = window.matchMedia("(min-width: 1100px)");
const wide = ref(wide_query.matches);
const on_wide = () => (wide.value = wide_query.matches);

const selected_task = computed(() => (selected.value && p.by_name.get(selected.value)) || null);
const inspector_task = computed(() => (inspector_open.value && settings.tab !== "print" ? selected_task.value : null));
const picked = computed(() => (sheet.value?.compact && settings.tab !== "print" && !inspector_open.value ? selected_task.value : null));
const pct_of = (task, key) => (p.metrics.get(task.name)?.[key] || 0).toFixed(1);
const side_task = computed(() => (wide.value ? inspector_task.value : null));
watch(selected_task, (task) => {
	if (!task) close_inspector();
});
const desk_href = computed(() => `/app/construction-gantt/${encodeURIComponent(p.name || "")}`);
const baseline_title = computed(() => p.baselines.find((b) => b.name === p.viewed_baseline)?.title);
const baseline_options = computed(() =>
	p.baselines.map((b) => ({
		key: b.name,
		label: b.title,
		sub: b.name === p.data?.active_baseline ? "ใช้เทียบในรายงาน" : thai_date(b.baseline_date, { year: true }),
		choice: "radio",
		selected: b.name === p.viewed_baseline,
		onclick: () => select_baseline(b.name),
	}))
);
function select_baseline(name) {
	p.show_baseline(name);
	settings.baselines[p.name] = name;
}
const cutoff_label = computed(() => `วัน Cut-off · ${thai_date(p.cutoff, { year: true })}`);
function choice_label(label, options, value) {
	const choice = options.find((option) => option.value === value);
	return choice ? `${label} · ${choice.label}` : label;
}

const filter_options = computed(() => {
	const leaves = p.tasks.filter((t) => !t.is_group);
	return TASK_FILTERS.map((option) => ({
		...option,
		description: `${leaves.filter((t) => task_matches(p.metrics.get(t.name) || {}, option.value)).length} งาน`,
	}));
});
const level_options = computed(() => {
	const depth = Math.max(0, ...p.tasks.map((t) => t.indent || 0));
	return [
		{ value: null, label: "ทุกระดับ" },
		...Array.from({ length: depth }, (_, i) => ({ value: i + 1, label: `ระดับ ${i + 1}` })),
	];
});

const filter_label = computed(() => choice_label("ตัวกรองงาน", filter_options.value, filter.value));
const level_label = computed(() => choice_label("ระดับ WBS", level_options.value, settings.level));
const scale_label = computed(() => choice_label("มาตราส่วนเวลา", SCALE_OPTIONS, settings.scale));

function select(name, { shift = false } = {}) {
	if (shift && selected.value) {
		const order = p.tasks.map((task) => task.name);
		const [from, to] = [order.indexOf(selected.value), order.indexOf(name)].sort((a, b) => a - b);
		multi.value = order.slice(from, to + 1);
		return;
	}
	multi.value = [];
	selected.value = name;
}
// ---------- โครงสร้างงาน (เพิ่ม/ลบ/เลื่อนระดับ) ----------
const multi = ref([]);
const targets = computed(() => (multi.value.length ? multi.value : selected.value ? [selected.value] : []));
const structure_mode = ref(null);
const structure_name = ref("");
const structure_input = ref(null);
const structure_title = computed(
	() =>
		({ add: "เพิ่มงาน", add_child: "เพิ่มงานย่อย", delete: "ลบงาน", unconfirm: "ยกเลิกการยืนยันแผน" }[structure_mode.value] || "")
);
// บันทึก Baseline ชุดแรก = ยืนยันแผน ปิดการแก้โครงสร้างงาน (structure.py)
const plan_confirmed = computed(() => p.baselines.length > 0);
const structure_needs_name = computed(() => ["add", "add_child"].includes(structure_mode.value));
async function open_structure(mode) {
	structure_name.value = "";
	structure_mode.value = mode;
	await nextTick();
	structure_input.value?.focus();
}
async function run_structure(action, item_name = null) {
	const done = await p.change_structure(action, targets.value, item_name);
	if (done && action === "delete") {
		selected.value = null;
	}
	if (done) multi.value = multi.value.filter((name) => p.by_name.has(name));
	return done;
}
async function confirm_structure() {
	const mode = structure_mode.value;
	if (!mode || p.saving || (structure_needs_name.value && !structure_name.value.trim())) return;
	const done =
		mode === "unconfirm"
			? await p.unconfirm_plan()
			: await run_structure(mode, structure_needs_name.value ? structure_name.value.trim() : null);
	if (done) structure_mode.value = null;
}
function zoom(step) {
	const i = ZOOMS.findIndex((z) => z >= settings.zoom - 1e-6);
	settings.zoom = ZOOMS[Math.min(Math.max((i < 0 ? 3 : i) + step, 0), ZOOMS.length - 1)];
}
function apply_columns(visible) {
	settings.columns = ["wbs", "item_name", ...settings.column_order.filter((key) => visible.has(key))];
}
function toggle_column(key) {
	const visible = new Set(settings.columns);
	if (visible.has(key)) visible.delete(key);
	else visible.add(key);
	apply_columns(visible);
}
function move_column(from, to) {
	if (to < 0 || to >= settings.column_order.length || from === to) return;
	const order = [...settings.column_order];
	order.splice(to, 0, order.splice(from, 1)[0]);
	settings.column_order = order;
	apply_columns(new Set(settings.columns));
}
// ลากที่จับ: แสดงเส้นตำแหน่งระหว่างลาก ย้ายจริงตอนปล่อย (แถวไม่ขยับระหว่างลาก pointer capture จึงไม่หลุด)
const drag_column = ref(null);
const drop_column = ref(null);
function column_drag_start(event, index) {
	event.preventDefault();
	event.currentTarget.setPointerCapture(event.pointerId);
	drag_column.value = drop_column.value = index;
}
function column_drag_move(event) {
	if (drag_column.value === null) return;
	const rows = [...columns_menu.value.children];
	const index = rows.findIndex((row) => {
		const box = row.getBoundingClientRect();
		return event.clientY >= box.top && event.clientY < box.bottom;
	});
	if (index >= 0) drop_column.value = index;
	else drop_column.value = event.clientY < rows[0].getBoundingClientRect().top ? 0 : rows.length - 1;
}
function column_drag_end() {
	if (drag_column.value !== null) move_column(drag_column.value, drop_column.value);
	column_drag_cancel();
}
function column_drag_cancel() {
	drag_column.value = drop_column.value = null;
}
const columns_btn = ref(null);
const columns_menu = ref(null);
const columns_open = ref(false);
const columns_pos = ref({});
function toggle_columns() {
	if (columns_open.value) {
		columns_open.value = false;
		return;
	}
	const rect = columns_btn.value.getBoundingClientRect();
	columns_pos.value = {
		top: `${rect.bottom + 6}px`,
		left: `${Math.max(8, Math.min(rect.left, window.innerWidth - 228))}px`,
		width: "220px",
	};
	columns_open.value = true;
}
function close_columns(event) {
	if (!columns_open.value) return;
	if (columns_menu.value?.contains(event.target) || columns_btn.value?.contains(event.target)) return;
	columns_open.value = false;
}
// ---------- เมนู S-Curve / ตาราง % ----------
const curve_visible = computed(() => sheet.value?.curve_visible ?? settings.show.curve ?? true);
const summary_visible = computed(() => sheet.value?.summary_visible ?? settings.show.summary ?? true);

function visibility_items(items, selected, overrides) {
	return items.map((item) => ({
		...item,
		choice: "checkbox",
		selected: Boolean(selected[item.key]),
		onclick: () => (overrides[item.key] = !selected[item.key]),
	}));
}

const curve_items = computed(() =>
	visibility_items(
		CURVE_ITEMS.filter((item) => item.key !== "baseline" || p.curves.baseline),
		view_curves(settings, p),
		settings.curve_lines
	)
);
const summary_items = computed(() =>
	visibility_items(
		SUMMARY_ROWS.filter((row) => row.curve !== "baseline" || p.curves.baseline),
		view_summary(settings, p),
		settings.summary_rows
	)
);
// ---------- เมนูแผนงาน ----------
function toggle_plan_menu(event) {
	if (menu.value?.anchor) {
		menu.value = null;
		return;
	}
	const anchor = event.currentTarget;
	const rect = anchor.getBoundingClientRect();
	menu.value = {
		anchor,
		x: rect.right,
		y: rect.bottom + 4,
		items: [
			{
				label: "เปิดในระบบเต็ม (Excel · แผนสัญญา · แผนทรัพยากร)",
				icon: "external",
				href: desk_href.value,
			},
		],
	};
}

const SEP = { sep: true };
function open_task(task, tab = "main") {
	select(task.name);
	inspector_tab.value = tab;
	inspector_open.value = true;
}
function close_inspector() {
	inspector_open.value = false;
}
function toggle_inspector() {
	if (inspector_open.value) close_inspector();
	else if (selected_task.value) open_task(selected_task.value);
}
// คลิกแถวงานใน Gantt ทรัพยากร: กลับมุมมองงานแล้วเปิดแท็บทรัพยากรของงานนั้น
function open_from_board(task) {
	settings.board = "tasks";
	open_task(task, "resources");
	nextTick(() => sheet.value?.scroll_to_task(task.name));
}
function set_all_groups(level) {
	settings.level = level;
	sheet.value?.set_level(level);
}
function open_menu({ task, day, x, y }) {
	const cutoff_items =
		day === null
			? []
			: [
					{
						label: `ตั้ง Cut-off เป็น ${thai_date(from_day(day), { year: true })}`,
						icon: "calendar",
						action: () => (p.cutoff = from_day(day)),
					},
			  ];
	const history_items = !p.can_write ? [] : [
		SEP,
		{ label: "ย้อนกลับ", icon: "undo", hint: "Ctrl+Z", disabled: !p.history.past.length, action: () => p.undo() },
		{ label: "ทำซ้ำ", icon: "redo", hint: "Ctrl+Y", disabled: !p.history.future.length, action: () => p.redo() },
	];
	const items = task.is_group
		? [
				{
					label: sheet.value?.is_collapsed(task) ? "ขยายกลุ่มนี้" : "ย่อกลุ่มนี้",
					icon: sheet.value?.is_collapsed(task) ? "chevron-down" : "chevron-up",
					action: () => sheet.value?.toggle(task),
				},
				{ label: "ขยายทุกกลุ่ม", icon: "maximize", action: () => set_all_groups(null) },
				{ label: "ย่อทุกกลุ่ม", icon: "minus", action: () => set_all_groups(1) },
				SEP,
				{ label: "รายละเอียด", icon: "info", action: () => open_task(task, "main") },
				...cutoff_items,
				...history_items,
		  ]
		: [
				{ label: "รายละเอียดงาน", icon: "info", action: () => open_task(task, "main") },
				{ label: "กำหนด % แผน", icon: "hash", action: () => open_task(task, "plan") },
				{ label: "ทรัพยากร", icon: "users", action: () => open_task(task, "resources") },
				SEP,
				{ label: "เลื่อนไปที่แถบงาน", icon: "gantt", action: () => sheet.value?.scroll_to_task(task.name) },
				...cutoff_items,
				...(p.can_write
					? [
							SEP,
							{
								label: "ล้าง % แผนที่กำหนดเอง",
								icon: "x",
								danger: true,
								disabled: !task.plan_distribution,
								action: () => p.update_distribution(task, null),
							},
							{
								label: "ล้างงานก่อนหน้า",
								icon: "link",
								danger: true,
								disabled: !task.predecessors,
								action: () => p.update_links(task, []),
							},
					  ]
					: []),
				...history_items,
		  ];
	menu.value = { task: task.name, x, y, items };
}

function cutoff_today() {
	p.cutoff = from_day(today());
	timeline.value?.scroll_to_day(p.cutoff_day);
}

// ---------- คีย์ลัด ----------
function on_key(event) {
	if (event.defaultPrevented) return;
	if (event.key === "Escape" && inspector_task.value && !menu.value && !columns_open.value &&
		!event.target.closest?.(".ss-select-menu, .ss-sheet:not(.ss-sheet--inline)")) {
		close_inspector();
		return;
	}
	if (props.readonly) return;
	if (!(event.ctrlKey || event.metaKey) || event.altKey) return;
	const key = event.key.toLowerCase();
	if (key === "s") {
		event.preventDefault();
		p.save();
		return;
	}
	const is_undo = key === "z" && !event.shiftKey;
	const is_redo = key === "y" || (key === "z" && event.shiftKey);
	if (!is_undo && !is_redo) return;
	if (event.target.closest?.("input, textarea, [contenteditable='true']")) return;
	event.preventDefault();
	if (is_undo) p.undo();
	else p.redo();
}

// ---------- ออกจากหน้า ----------
async function guard() {
	if (await p.flush()) return true;
	return ask("แผนงานมีการแก้ไขที่ยังไม่ได้บันทึก ออกจากหน้านี้แล้วการแก้ไขจะหาย", {
		title: "ยังไม่ได้บันทึก",
		ok: "ทิ้งการแก้ไข",
		cancel: "อยู่ต่อ",
		danger: true,
	});
}
function on_beforeunload(event) {
	if (p.dirty) {
		event.preventDefault();
		event.returnValue = "";
	}
}
const on_visibility = () => !document.hidden && p.check_remote();

async function reload() {
	try {
		await p.load();
	} catch (e) {
		show_error(e);
	}
}

let timer = null;
async function start() {
	let cm = props.params.cm;
	try {
		if (!cm) {
			const plan = await call("consbiz.site_app.get_plan", { project: state.project?.name });
			if (!plan) {
				error.value = "โครงการนี้ยังไม่มีแผนงาน";
				return;
			}
			cm = plan.construction_management;
		}
		await p.load(cm);
		if (!props.readonly && !p.can_write) error.value = "ไม่มีสิทธิ์แก้แผนงาน";
	} catch (e) {
		show_error(e);
		error.value = "โหลดแผนงานไม่สำเร็จ";
		return;
	}
	if (settings.level) setTimeout(() => sheet.value?.set_level(settings.level));
	else if (props.readonly) setTimeout(() => sheet.value?.collapse_done());
	timer = setInterval(() => p.check_remote(), REFRESH_INTERVAL);
}

onMounted(() => {
	if (!props.readonly) set_leave_guard(guard);
	wide_query.addEventListener("change", on_wide);
	window.addEventListener("beforeunload", on_beforeunload);
	document.addEventListener("keydown", on_key);
	document.addEventListener("pointerdown", close_columns, true);
	document.addEventListener("visibilitychange", on_visibility);
	start();
});
onBeforeUnmount(() => {
	set_leave_guard(null);
	clearInterval(timer);
	wide_query.removeEventListener("change", on_wide);
	window.removeEventListener("beforeunload", on_beforeunload);
	document.removeEventListener("keydown", on_key);
	document.removeEventListener("pointerdown", close_columns, true);
	document.removeEventListener("visibilitychange", on_visibility);
});
</script>
