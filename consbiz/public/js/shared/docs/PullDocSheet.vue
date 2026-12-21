<!-- ดึงรายการจากเอกสาร (ปุ่มหัวฟอร์มก่อนบันทึก แบบ Get Items From ของระบบเต็ม, ตกลง 2026-12-11)
     site_docs.pull_sources / pull_items: กรองเลขที่ + วันที่ต้องการ, เลือกหลายใบ หรือเลือกทีละรายการ ต่อท้ายตาราง -->
<template>
	<Sheet :open="open" :title="`ดึงรายการจาก${pull_label}`" :subtitle="pull_scope" full @close="emit('close')">
		<div class="ss-pull">
			<Segmented v-if="pull_options.length > 1" v-model="pull_source" :options="pull_options" />
			<div class="ss-pull-filters">
				<div class="ss-search">
					<Icon name="search" :size="18" />
					<input
						v-model="pull_txt"
						type="search"
						:placeholder="pull_source === 'mr' ? 'ค้นหาเลขที่ใบขอซื้อ' : 'ค้นหาเลขที่หรือชื่อผู้ขาย'"
						@input="load_pull_sources"
					/>
				</div>
				<DateInput
					v-if="pull_source === 'mr'"
					v-model="pull_required_by"
					placeholder="ต้องการภายในวันที่"
					label="ต้องการภายในวันที่"
					clearable
					@update:model-value="load_pull_sources"
				/>
				<button
					type="button"
					role="switch"
					class="ss-switch"
					:aria-checked="pull_by_item"
					@click="pull_by_item = !pull_by_item"
				>
					<span class="ss-switch-track" aria-hidden="true"><i></i></span>
					เลือกทีละรายการ
				</button>
			</div>
			<div class="ss-pull-list" :aria-busy="pull_loading">
				<div class="ss-pull-row ss-pull-head" aria-hidden="true">
					<span></span>
					<span>เลขที่</span>
					<span>{{ pull_source === "mr" ? "วันที่ต้องการ" : "วันที่" }}</span>
					<span>{{ pull_source === "mr" ? "โครงการ · ผู้ขอ" : "ผู้ขาย" }}</span>
					<span class="is-num">{{ pull_source === "mr" ? "สั่งแล้ว" : "ยอดรวม (บาท)" }}</span>
				</div>
				<template v-for="d in pull_rows" :key="d.name">
					<button
						type="button"
						class="ss-pull-row"
						:class="{ 'is-active': doc_state(d.name) !== 'none' }"
						:aria-pressed="doc_state(d.name) === 'all'"
						@click="toggle_pull(d.name)"
					>
						<span class="ss-check-box" :class="{ 'is-partial': doc_state(d.name) === 'some' }">
							<Icon v-if="doc_state(d.name) === 'all'" name="check" :size="14" :stroke="3" />
							<i v-else-if="doc_state(d.name) === 'some'"></i>
						</span>
						<span class="ss-pull-no">{{ d.name }}<small>{{ d.items }} รายการ</small></span>
						<span>{{ short_date(pull_source === "mr" ? d.schedule_date : d.transaction_date) }}</span>
						<span class="ss-pull-who">{{
							pull_source === "mr" ? [d.project, d.owner_name].filter(Boolean).join(" · ") : d.supplier_name
						}}</span>
						<span class="is-num">{{
							pull_source === "mr" ? `${Math.round(d.per_ordered || 0)}%` : money(d.grand_total)
						}}</span>
					</button>
					<div v-if="pull_by_item && pull_open.has(d.name)" class="ss-pull-items">
						<div v-if="!pull_cache[d.name]" class="ss-options-note">กำลังโหลดรายการ…</div>
						<div v-else-if="!pull_cache[d.name].length" class="ss-options-note">ไม่มีรายการค้าง</div>
						<button
							v-for="r in pull_cache[d.name] || []"
							:key="r.id"
							type="button"
							class="ss-pull-item"
							:class="{ 'is-active': pull_items_picked.has(r.id), 'is-used': have_rows.has(r.id) }"
							:disabled="have_rows.has(r.id)"
							@click="toggle_pull_item(d.name, r.id)"
						>
							<span class="ss-check-box"
								><Icon v-if="pull_items_picked.has(r.id)" name="check" :size="14" :stroke="3"
							/></span>
							<span class="ss-pull-no">{{ r.item_name }}<small>{{ r.item_code }}{{ have_rows.has(r.id) ? " · อยู่ในใบนี้แล้ว" : "" }}</small></span>
							<span class="is-num">{{ r.qty }} {{ r.uom }}</span>
							<span class="is-num">{{ money(r.rate) }}</span>
						</button>
					</div>
				</template>
				<template v-if="pull_loading && !pull_rows.length">
					<div v-for="i in 4" :key="i" class="ss-pull-row"><span class="ss-sk ss-sk-line" style="grid-column: 1 / -1"></span></div>
				</template>
				<div v-else-if="!pull_rows.length" class="ss-options-note">
					{{ pull_source === "mr" ? "ไม่มีใบขอซื้อที่ยังสั่งไม่ครบ" : "ไม่มีใบเสนอราคาที่ใช้ได้" }}
					<button v-if="pull_txt || pull_required_by" type="button" class="ss-link" @click="clear_pull_filters">ล้างตัวกรอง</button>
				</div>
			</div>
		</div>
		<template #footer>
			<div class="ss-pull-foot">
				<span class="ss-muted">{{ pull_count_text }}</span>
				<button type="button" class="ss-btn ss-btn--ghost" @click="emit('close')">ยกเลิก</button>
				<button type="button" class="ss-btn ss-btn--primary" :disabled="!pull_ready || pulling" @click="pull_selected">
					<span v-if="pulling" class="ss-spinner ss-spinner--sm"></span>
					ดึงรายการ
				</button>
			</div>
		</template>
	</Sheet>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import Icon from "../components/Icon.vue";
import Sheet from "../components/Sheet.vue";
import Segmented from "../components/Segmented.vue";
import DateInput from "../components/DateInput.vue";
import { call, money, post, show_error, toast } from "../api.js";

const props = defineProps({
	open: Boolean,
	kind: { type: String, required: true },
	company: String,
	project: String,
	supplier: String,
	party_label: String,
	existing_items: { type: Array, default: () => [] },
});
const emit = defineEmits(["close", "pulled"]);

const PULL = { po: [{ value: "mr", label: "ใบขอซื้อ" }, { value: "sq", label: "ใบเสนอราคาผู้ขาย" }] };
const PULL_ROW = { mr: "material_request_item", sq: "supplier_quotation_item" };
const pull_options = computed(() => PULL[props.kind] || []);
const pull_source = ref(pull_options.value[0]?.value);
const pull_txt = ref("");
const pull_required_by = ref(null);
const pull_by_item = ref(false);
const pull_rows = ref([]);
const pull_loading = ref(false);
const pull_picked = ref(new Set());
const pull_open = ref(new Set());
const pull_items_picked = ref(new Set());
const pull_cache = ref({});
const pulling = ref(false);
let pull_timer = null;

const short_date = (d) =>
	d ? new Date(d).toLocaleDateString("th-TH", { day: "numeric", month: "short", year: "2-digit" }) : "";
const pull_label = computed(() => pull_options.value.find((o) => o.value === pull_source.value)?.label || "เอกสาร");
const pull_scope = computed(() => {
	const parts = [];
	if (props.company) parts.push(props.company);
	if (pull_source.value === "mr" && props.project) parts.push(`โครงการ ${props.project}`);
	if (pull_source.value === "sq" && props.supplier) parts.push(props.party_label || props.supplier);
	return parts.join(" · ");
});
const have_rows = computed(
	() => new Set(props.existing_items.map((r) => r.links?.[PULL_ROW[pull_source.value]]).filter(Boolean))
);
const pull_ready = computed(() => (pull_by_item.value ? pull_items_picked.value.size : pull_picked.value.size) > 0);
const pull_count_text = computed(() => {
	if (pull_by_item.value) {
		const docs = Object.keys(pull_cache.value).filter((n) =>
			(pull_cache.value[n] || []).some((r) => pull_items_picked.value.has(r.id))
		).length;
		return pull_items_picked.value.size ? `เลือก ${pull_items_picked.value.size} รายการ จาก ${docs} ใบ` : "ยังไม่ได้เลือก";
	}
	return pull_picked.value.size ? `เลือก ${pull_picked.value.size} ใบ` : "ยังไม่ได้เลือก";
});

function reset_pull_pick() {
	pull_picked.value = new Set();
	pull_open.value = new Set();
	pull_items_picked.value = new Set();
}
function clear_pull_filters() {
	pull_txt.value = "";
	pull_required_by.value = null;
	load_pull_sources();
}
function load_pull_sources() {
	clearTimeout(pull_timer);
	pull_timer = setTimeout(async () => {
		pull_loading.value = true;
		try {
			pull_rows.value = await call("consbiz.site_docs.pull_sources", {
				kind: props.kind,
				source: pull_source.value,
				company: props.company || null,
				supplier: props.supplier || null,
				project: props.project || null,
				txt: pull_txt.value || null,
				required_by: pull_source.value === "mr" ? pull_required_by.value || null : null,
			});
		} catch (error) {
			pull_rows.value = [];
			show_error(error);
		} finally {
			pull_loading.value = false;
		}
	}, 200);
}

watch(
	() => props.open,
	(is_open) => {
		if (!is_open) return;
		if (!pull_source.value) pull_source.value = pull_options.value[0]?.value;
		pull_txt.value = "";
		pull_required_by.value = null;
		pull_cache.value = {};
		reset_pull_pick();
		load_pull_sources();
	}
);
watch(pull_source, () => {
	reset_pull_pick();
	pull_cache.value = {};
	if (props.open) load_pull_sources();
});
watch(pull_by_item, async (by_item) => {
	if (by_item) {
		const names = [...pull_picked.value];
		pull_open.value = new Set(names);
		for (const name of names) {
			await load_pull_rows(name);
			pick_doc_items(name, true);
		}
	} else {
		pull_picked.value = new Set(
			Object.keys(pull_cache.value).filter((n) =>
				(pull_cache.value[n] || []).some((r) => pull_items_picked.value.has(r.id))
			)
		);
	}
});

async function load_pull_rows(name) {
	if (pull_cache.value[name]) return;
	try {
		const result = await post("consbiz.site_docs.pull_items", {
			kind: props.kind,
			source: pull_source.value,
			names: [name],
			company: props.company || null,
		});
		const field = PULL_ROW[pull_source.value];
		pull_cache.value = {
			...pull_cache.value,
			[name]: result.rows.map((r) => ({ ...r, id: r.links[field] })),
		};
	} catch (error) {
		pull_cache.value = { ...pull_cache.value, [name]: [] };
		show_error(error);
	}
}
function pick_doc_items(name, on) {
	const next = new Set(pull_items_picked.value);
	for (const r of pull_cache.value[name] || []) {
		if (have_rows.value.has(r.id)) continue;
		on ? next.add(r.id) : next.delete(r.id);
	}
	pull_items_picked.value = next;
}
function doc_state(name) {
	if (!pull_by_item.value) return pull_picked.value.has(name) ? "all" : "none";
	const rows = (pull_cache.value[name] || []).filter((r) => !have_rows.value.has(r.id));
	const n = rows.filter((r) => pull_items_picked.value.has(r.id)).length;
	return !n ? "none" : n === rows.length ? "all" : "some";
}
async function toggle_pull(name) {
	if (!pull_by_item.value) {
		const next = new Set(pull_picked.value);
		next.has(name) ? next.delete(name) : next.add(name);
		pull_picked.value = next;
		return;
	}
	const open = new Set(pull_open.value);
	open.add(name);
	pull_open.value = open;
	await load_pull_rows(name);
	pick_doc_items(name, doc_state(name) !== "all");
}
function toggle_pull_item(name, id) {
	const next = new Set(pull_items_picked.value);
	next.has(id) ? next.delete(id) : next.add(id);
	pull_items_picked.value = next;
}

async function pull_selected() {
	pulling.value = true;
	try {
		const by_item = pull_by_item.value;
		const names = by_item
			? Object.keys(pull_cache.value).filter((n) =>
					(pull_cache.value[n] || []).some((r) => pull_items_picked.value.has(r.id))
			  )
			: [...pull_picked.value];
		const result = await post("consbiz.site_docs.pull_items", {
			kind: props.kind,
			source: pull_source.value,
			names,
			company: props.company || null,
			rows: by_item ? [...pull_items_picked.value] : null,
		});
		const field = PULL_ROW[pull_source.value];
		const rows = result.rows.filter((r) => !have_rows.value.has(r.links[field]));
		if (result.supplier && props.supplier && props.supplier !== result.supplier) {
			return toast(`ใบเสนอราคาเป็นของ ${result.supplier_label || result.supplier} ไม่ตรงกับผู้ขายของใบนี้`, "error");
		}
		emit("pulled", {
			rows,
			skipped: result.rows.length - rows.length,
			supplier: result.supplier,
			supplier_label: result.supplier_label,
			project: result.project,
		});
		emit("close");
	} catch (error) {
		show_error(error);
	} finally {
		pulling.value = false;
	}
}
</script>
