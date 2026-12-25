<!-- หน้าอนุมัติ (ตกลง 2026-12-25) รวมเอกสารที่รอผู้ใช้อนุมัติจากทุกหมวด เลือกหน้าตาตามจอ ข้อมูลชุดเดียวกัน (inbox.js):
     จอคอม = รายการเป็นกองซ้าย เอกสารเต็มขวา / มือถือแบบใหม่ = กองตามเรื่อง แล้วไล่ทีละใบ (approve-pile) / มือถือแบบเดิม = รายการเดียว
     ไม่มีแท็บชนิดเอกสารและเมนูย่อยรายหมวด (ผู้ใช้บอกว่าเยอะไป) params.name = เปิดใบนั้นทันที (จากการแจ้งเตือน) kind = เปิดกองนั้น -->
<template>
	<component :is="page" :kind="params.kind" :name="params.name" :done="view === 'approve-done'" />
</template>

<script setup>
import { computed, inject, onMounted } from "vue";
import ApproveFlow from "../mobile/ApproveFlow.vue";
import ApproveMobile from "../mobile/ApproveMobile.vue";
import ApproveList from "./ApproveList.vue";
import ApproveWide from "./ApproveWide.vue";
import { lab_on } from "../mobile/lab.js";
import { state } from "../api.js";
import { use_wide } from "../table.js";
import { load } from "./inbox.js";

const reload_summary = inject("reload_summary");
const { view, params } = state.route;
const wide = use_wide();
const page = computed(() => (wide.value ? ApproveWide : !lab_on.value ? ApproveList : view === "approve-pile" ? ApproveFlow : ApproveMobile));
onMounted(() => {
	load(view === "approve-done" ? "done" : "pending");
	// กลับมาจากหน้าเอกสารที่เพิ่งอนุมัติ: ตัวเลขบนเมนูต้องตรงกับรายการ (เปิดแอปครั้งแรก AppShell โหลดให้แล้ว)
	if (state.summaries.approve) reload_summary("approve");
});
</script>
