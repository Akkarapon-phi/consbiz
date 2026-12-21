<!-- เนื้อหาสัญญา (ตกลง 2026-12-19): แม่แบบของบริษัท (Subcontract Agreement Template) คัดลอกมาแก้เฉพาะฉบับ
     แก้บนกระดาษ (TermsEditor) / ตัวอย่างก่อนพิมพ์ = หน้าเดียวกับ PDF (ContractPreview) หลังอนุมัติแก้ไม่ได้ -->
<template>
	<section class="ss-card ss-form">
		<div class="ss-form--grid">
			<label class="ss-field is-half">
				<span class="ss-field-label">แม่แบบสัญญา</span>
				<SelectBox
					:model-value="doc.contract_template || ''"
					:options="template_options"
					label="แม่แบบสัญญา"
					placeholder="ไม่ใช้แม่แบบ"
					:disabled="!editable"
					@update:model-value="use_template"
				/>
			</label>
			<label class="ss-field is-half">
				<span class="ss-field-label">ชื่อเอกสาร</span>
				<input
					v-model="doc.heading"
					class="ss-input"
					:disabled="!editable"
					placeholder="สัญญาจ้างเหมาช่วงงานก่อสร้าง"
				/>
			</label>
			<label class="ss-field is-half">
				<span class="ss-field-label">ทำที่</span>
				<input
					v-model="doc.signed_at"
					class="ss-input"
					:disabled="!editable"
					placeholder="ว่าง = ชื่อบริษัทผู้ว่าจ้าง"
				/>
			</label>
			<label class="ss-field is-half">
				<span class="ss-field-label">ผู้ลงนามฝ่ายผู้ว่าจ้าง</span>
				<input
					v-model="doc.employer_signer"
					class="ss-input"
					:disabled="!editable"
					placeholder="ว่าง = เว้นให้เขียน"
				/>
			</label>
			<label class="ss-field is-half">
				<span class="ss-field-label">ผู้ลงนามฝ่ายผู้รับจ้าง</span>
				<input
					v-model="doc.contractor_signer"
					class="ss-input"
					:disabled="!editable"
					placeholder="ว่าง = เว้นให้เขียน"
				/>
			</label>
			<label
				class="ss-toggle is-wide"
				:class="{ 'is-on': doc.witnesses, 'is-readonly': !editable }"
			>
				<input
					v-model="doc.witnesses"
					type="checkbox"
					:true-value="1"
					:false-value="0"
					:disabled="!editable"
				/>
				<span class="ss-toggle-track"><span></span></span>
				<span><b>มีช่องพยาน 2 คน</b><small>หน้าสุดท้ายต่อจากช่องลงชื่อผู้ว่าจ้าง/ผู้รับจ้าง</small></span>
			</label>
		</div>
		<div class="ec-terms-head">
			<Segmented v-model="terms_mode" :options="TERMS_MODES" />
			<button
				v-if="editable && doc.contract_template && terms_changed"
				type="button"
				class="ss-link"
				@click="use_template(doc.contract_template, true)"
			>
				<Icon name="undo" :size="14" /> คืนเป็นเนื้อหาแม่แบบ
			</button>
		</div>
		<template v-if="terms_mode === 'edit'">
			<TermsEditor
				v-model="doc.terms"
				:variables="variables"
				:disabled="!editable"
				:layout="doc.layout"
				:values="terms_values"
				:preview="preview_data"
			/>
			<p class="ss-muted ec-terms-note">
				แก้เฉพาะสัญญาฉบับนี้ แม่แบบไม่เปลี่ยน ข้อมูลในป้ายสีฟ้า (ชื่อ เงิน % วันที่ ตาราง) มาจากแท็บสัญญาและรายการงานเสมอ
				ข้อมูลที่ว่าง = เส้นจุดให้เขียนด้วยมือ หลังอนุมัติแก้ไม่ได้
			</p>
		</template>
		<ContractPreview v-else :data="preview_data" class="ec-preview--page" />
	</section>
</template>

<script setup>
import { computed, onBeforeUnmount, ref, watch } from "vue";
import Icon from "../../../shared/components/Icon.vue";
import Segmented from "../../../shared/components/Segmented.vue";
import SelectBox from "../../../shared/components/SelectBox.vue";
import TermsEditor from "../../../shared/components/contract/TermsEditor.vue";
import ContractPreview from "../../../shared/components/contract/ContractPreview.vue";
import { ask, call, post, show_error } from "../../../shared/api.js";

const props = defineProps({
	doc: { type: Object, required: true },
	editable: Boolean,
	preview_data: { type: Object, required: true },
	values_key: { type: String, default: "" },
});

const TERMS_API = "consbiz.contract_terms";
const TERMS_MODES = [
	{ value: "edit", label: "แก้เนื้อหา" },
	{ value: "preview", label: "ตัวอย่างก่อนพิมพ์" },
];

const terms_mode = ref("edit");
const templates = ref([]);
const variables = ref([]);
const template_terms = ref("");
const terms_values = ref(null);
const template_options = computed(() => [
	{ value: "", label: "ไม่ใช้แม่แบบ" },
	...templates.value
		.filter((t) => !t.disabled || t.name === props.doc?.contract_template)
		.map((t) => ({ value: t.name, label: t.title + (t.company ? ` (${t.company})` : "") })),
]);
const terms_changed = computed(() => (props.doc?.terms || "") !== template_terms.value);

async function load_templates() {
	try {
		const res = await call(`${TERMS_API}.get_templates`, {
			kind: "subcontract",
			company: props.doc?.company,
		});
		templates.value = res.templates;
		variables.value = res.variables;
		template_terms.value = "";
		if (props.doc?.contract_template) {
			const t = await call(`${TERMS_API}.get_template`, {
				kind: "subcontract",
				name: props.doc.contract_template,
			});
			template_terms.value = t.terms || "";
		}
	} catch {
		templates.value = [];
	}
}

async function use_template(name, reset = false) {
	const d = props.doc;
	if (!name) {
		d.contract_template = null;
		return;
	}
	if (
		(reset || d.terms) &&
		terms_changed.value &&
		!(await ask("เนื้อหาที่แก้ไว้จะถูกแทนด้วยเนื้อหาแม่แบบ", {
			title: "ใช้แม่แบบ?",
			ok: "แทนเนื้อหา",
			danger: true,
		}))
	)
		return;
	try {
		const t = await call(`${TERMS_API}.get_template`, { kind: "subcontract", name });
		Object.assign(d, {
			contract_template: name,
			heading: t.heading,
			employer_signer: t.employer_signer,
			witnesses: t.witnesses,
			terms: t.terms,
			layout: t.layout,
		});
		template_terms.value = t.terms || "";
	} catch (e) {
		show_error(e);
	}
}

watch(
	() => [props.doc?.name, props.editable],
	([name, editable]) => {
		if (name && !editable) terms_mode.value = "preview";
	},
	{ immediate: true }
);
watch(
	() => [props.doc?.company, props.doc?.name],
	() => {
		load_templates();
	},
	{ immediate: true }
);

let values_timer = null;
watch(
	() => props.values_key,
	(value) => {
		if (!value) return;
		clearTimeout(values_timer);
		values_timer = setTimeout(async () => {
			try {
				const data = { ...props.preview_data, terms: null };
				terms_values.value = await post(`${TERMS_API}.preview_values`, { data: JSON.stringify(data) });
			} catch {
				terms_values.value = null;
			}
		}, 400);
	},
	{ immediate: true }
);
onBeforeUnmount(() => clearTimeout(values_timer));
</script>
