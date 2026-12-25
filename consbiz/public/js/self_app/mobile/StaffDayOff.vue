<!-- จองกะ (แอพพนักงาน): เลือกว่ามาทำงานเสาร์หรืออาทิตย์ อีกวันเป็นวันหยุด 1 การ์ด = 1 สัปดาห์ แท็บ ทีม = ใครมาวันไหน (กติกาอยู่ใน dayoff.js) -->
<template>
	<div>
		<TopBar title="จองกะ" back_to="self-me" no_project>
			<template #title><div class="m-home-title"><b>จองกะ</b><small v-if="mine?.project">{{ mine.project.project_name || mine.project.name }} · ทีม {{ mine.team_size }} คน</small></div></template>
		</TopBar>
		<div class="m-page m-body sf-page">
			<div class="sf-seg" role="tablist"><button v-for="t in TABS" :key="t.value" type="button" role="tab" :aria-selected="tab === t.value" @click="tab = t.value">{{ t.label }}</button></div>
			<template v-if="tab === 'mine'">
				<Skeleton v-if="!mine" :rows="4" />
				<template v-else>
					<p class="sf-hint">เลือกวันที่จะมาทำงาน อีกวันเป็นวันหยุด แล้วรอหัวหน้าอนุมัติ</p>
					<section v-for="(w, i) in mine.weeks" :key="w.week_start" class="m-card sf-shift">
						<h2>{{ week_label(w.week_start) }}<small v-if="i === 0">สัปดาห์นี้</small><em v-if="week_status(w)" class="m-status" :class="`is-${week_status(w).tone}`">{{ week_status(w).label }}</em><em v-else-if="!w.locked && any_open(w)" class="m-status">ยังไม่จอง</em></h2>
						<div role="radiogroup" :aria-label="`วันที่มาทำงาน ${week_label(w.week_start)}`">
							<button v-for="d in DAYS" :key="d" type="button" role="radio" :aria-checked="w.mine === OFF[d]" :disabled="blocked(w, d)" @click="pick(w, OFF[d])"><b><Icon v-if="w.mine === OFF[d]" name="check" :size="17" />{{ LABEL[d] }} {{ thai_date(w.days[d].date) }}</b><small>{{ slot_text(w, d) }}</small></button>
						</div>
						<p v-if="week_status(w)?.note" class="sf-hint sf-asked">{{ week_status(w).note }}</p>
						<button v-if="w.mine && w.pending && !w.locked && w.days[w.mine].open" type="button" class="sf-undo" :disabled="busy === w.week_start" @click="pick(w, null)">ยกเลิกคำขอ</button>
					</section>
				</template>
			</template>
			<template v-else>
				<div class="m-card sf-weeknav">
					<button type="button" class="ss-icon-btn" aria-label="สัปดาห์ก่อน" @click="move(-1)"><Icon name="chevron-left" :size="20" /></button><b>{{ week_label(team_week) }}</b><button type="button" class="ss-icon-btn" aria-label="สัปดาห์ถัดไป" @click="move(1)"><Icon name="chevron-right" :size="20" /></button>
				</div>
				<Skeleton v-if="!team" :rows="4" />
				<div v-else-if="!team.project" class="m-empty"><i><Icon name="users" :size="26" /></i><b>ยังไม่ได้ประจำโครงการ</b><span>เห็นตารางทีมเมื่อฝ่ายบุคคลตั้งโครงการที่ประจำให้แล้ว</span></div>
				<section v-for="g in team?.project ? team_groups : []" :key="g.key">
					<h2 class="m-home-h">{{ g.label }} <small>{{ g.count }}</small></h2>
					<div class="m-rows">
						<div v-for="p in g.people" :key="p.name" class="m-row m-todo sf-person"><span class="ss-avatar" :class="`tone-${tone(p.name)}`"><img v-if="p.image" :src="p.image" alt="" /><template v-else>{{ initials(p.employee_name) }}</template></span><span><b>{{ p.employee_name }}{{ p.me ? " (ฉัน)" : "" }}</b><small>{{ asked_text(p) }}</small></span></div>
						<p v-if="!g.people.length" class="m-row sf-hint">ไม่มี</p>
					</div>
				</section>
			</template>
		</div>
	</div>
</template>

<script setup>
import Icon from "../../shared/components/Icon.vue";
import Skeleton from "../../shared/components/Skeleton.vue";
import TopBar from "../../shared/components/TopBar.vue";
import { initials, thai_date, tone } from "../../shared/api.js";
import { asked_text, DAYS, LABEL, OFF, TABS, use_day_off } from "../dayoff.js";

const { tab, mine, team, busy, week_label, any_open, slot_text, week_status, pick, team_week, move, team_groups } = use_day_off();
const blocked = (w, d) => busy.value === w.week_start || w.locked || !w.days[OFF[d]].open;
</script>
