<!-- จองกะ (ตกลง 2026-11-17, เดิม "วันหยุด"): ข้อมูลเดิม Weekly Day Off หยุด 1 วันต่อสัปดาห์ หน้าจอให้เลือกวันเสาร์หรืออาทิตย์ที่ "มาทำงาน"
     อีกวันจึงเป็นวันหยุด (เลือกทำงานเสาร์ = book_day_off Sunday) ที่ว่างของวันทำงาน = โควตาวันหยุดของอีกวัน ใครจองก่อนได้ก่อน มีผลทันที
     tab ของฉัน = 8 สัปดาห์ (สัปดาห์นี้ก่อน) แตะวันเพื่อเลือก/เปลี่ยน ได้ถึงวันหยุดนั้น
     tab ทีม = ใครหยุดวันไหนในสัปดาห์ที่เลือก (พนักงานในโครงการเดียวกัน) API self_service.get_day_off / book_day_off / get_team_day_off -->
<template>
	<div>
		<TopBar title="จองกะ" no_project>
			<template #actions>
				<button
					v-if="!wide"
					type="button"
					class="ss-icon-btn"
					:class="{ 'is-spinning': loading }"
					aria-label="โหลดใหม่"
					@click="reload"
				>
					<Icon name="refresh" :size="20" />
				</button>
			</template>
		</TopBar>

		<div class="ss-content">
			<ListHead
				v-if="wide"
				v-model="tab"
				:tabs="TABS"
				:loading="loading"
				@refresh="reload"
			/>
			<div v-else class="ss-tabs">
				<button
					v-for="t in TABS"
					:key="t.value"
					type="button"
					class="ss-tab"
					:class="{ 'is-active': tab === t.value }"
					@click="tab = t.value"
				>
					{{ t.label }}
				</button>
			</div>

			<!-- ของฉัน -->
			<template v-if="tab === 'mine'">
				<Skeleton v-if="mine === null" :rows="3" />
				<template v-else>
					<p class="ss-note">
						จันทร์–ศุกร์ทำงานปกติ เลือกว่าจะมาทำงานวันเสาร์หรืออาทิตย์ อีกวันเป็นวันหยุด ใครจองก่อนได้ก่อน
						เปลี่ยนได้จนถึงวันหยุดนั้น
						<template v-if="mine.project">
							· {{ mine.project.project_name || mine.project.name }} ทีม {{ mine.team_size }} คน (ทำงานเสาร์
							{{ mine.capacity.Sunday }} / ทำงานอาทิตย์ {{ mine.capacity.Saturday }} คน)
						</template>
					</p>
					<div class="ss-dayoff-weeks">
						<section
							v-for="(w, i) in mine.weeks"
							:key="w.week_start"
							class="ss-card ss-dayoff-week"
							:style="{ '--i': i }"
						>
							<div class="ss-dayoff-head">
								<b>{{ week_label(w.week_start) }}</b>
								<span v-if="i === 0" class="ss-tag tone-green">สัปดาห์นี้</span>
								<span v-if="!w.mine && !w.locked && any_open(w)" class="ss-tag tone-amber">ยังไม่ได้จอง</span>
							</div>
							<div class="ss-dayoff-days">
								<button
									v-for="day in DAYS"
									:key="day"
									type="button"
									class="ss-dayoff-day"
									:class="{
										'is-mine': w.mine === OFF[day],
										'is-full': w.days[OFF[day]].full && w.mine !== OFF[day],
									}"
									:disabled="
										busy === w.week_start ||
										w.locked ||
										!w.days[OFF[day]].open ||
										(w.days[OFF[day]].full && w.mine !== OFF[day])
									"
									@click="pick(w, OFF[day])"
								>
									<span class="ss-dayoff-name">
										<Icon v-if="w.mine === OFF[day]" name="check" :size="16" :stroke="2.6" />
										ทำงาน{{ LABEL[day] }} {{ thai_date(w.days[day].date) }}
									</span>
									<small>{{ slot_text(w, day) }}</small>
								</button>
							</div>
							<button
								v-if="w.mine && !w.locked && w.days[w.mine].open"
								type="button"
								class="ss-link ss-dayoff-clear"
								:disabled="busy === w.week_start"
								@click="pick(w, null)"
							>
								ยกเลิกการจอง
							</button>
						</section>
					</div>
				</template>
			</template>

			<!-- ทีม -->
			<template v-else>
				<div class="ss-card ss-dayoff-nav">
					<button type="button" class="ss-icon-btn" aria-label="สัปดาห์ก่อน" @click="move(-1)">
						<Icon name="chevron-left" :size="20" />
					</button>
					<b>{{ week_label(team_week) }}</b>
					<button type="button" class="ss-icon-btn" aria-label="สัปดาห์ถัดไป" @click="move(1)">
						<Icon name="chevron-right" :size="20" />
					</button>
				</div>
				<Skeleton v-if="team === null" :rows="3" />
				<Empty
					v-else-if="!team.project"
					icon="users"
					title="ยังไม่ได้ประจำโครงการ"
					text="ตารางทีมแสดงเมื่อฝ่ายบุคคลตั้งโครงการที่ประจำให้แล้ว"
				/>
				<div v-else class="ss-dayoff-team">
					<section v-for="group in team_groups" :key="group.key" class="ss-card ss-dayoff-group">
						<div class="ss-dayoff-head">
							<b>{{ group.label }}</b>
							<span class="ss-tag" :class="`tone-${group.tone}`">{{ group.count }}</span>
						</div>
						<div v-if="!group.people.length" class="ss-dayoff-empty">—</div>
						<div v-for="p in group.people" :key="p.name" class="ss-dayoff-person" :class="{ 'is-me': p.me }">
							<span class="ss-avatar" :class="`tone-${tone(p.name)}`">
								<img v-if="p.image" :src="p.image" alt="" />
								<template v-else>{{ initials(p.employee_name) }}</template>
							</span>
							<span class="ss-card-main">
								<span class="ss-card-title">{{ p.employee_name }}<template v-if="p.me"> (ฉัน)</template></span>
								<span v-if="p.designation" class="ss-card-meta">{{ p.designation }}</span>
							</span>
						</div>
					</section>
				</div>
			</template>
		</div>
	</div>
</template>

<script setup>
import Icon from "../../shared/components/Icon.vue";
import TopBar from "../../shared/components/TopBar.vue";
import Skeleton from "../../shared/components/Skeleton.vue";
import Empty from "../../shared/components/Empty.vue";
import ListHead from "../../shared/components/ListHead.vue";
import { use_wide } from "../../shared/table.js";
import { initials, thai_date, tone } from "../../shared/api.js";
import { DAYS, LABEL, OFF, TABS, use_day_off } from "../dayoff.js";

const wide = use_wide();
const { tab, mine, team, loading, busy, week_label, any_open, slot_text, pick, team_week, move, team_groups, reload } = use_day_off();
</script>
