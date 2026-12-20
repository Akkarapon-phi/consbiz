<!-- เบิกล่วงหน้าคนงานรายวัน (Labour Advance, API consbiz/labour.py) เฉพาะคนงานที่บริษัทจ่ายเอง
     ขั้นตอน (2026-12-19 แบบของ Codex): ผู้ดูแลไซต์ส่งคำขอแทนคนงาน → หัวหน้าโครงการอนุมัติ/ไม่อนุมัติ → บัญชีจ่าย (Journal Entry) → หักคืนในใบลงเวลา
     อนุมัติ = ให้จ่ายได้ ไม่ใช่จ่ายแล้ว วงเงิน (advance_limit) เป็นเกณฑ์เตือน: เกิน/วงเงิน 0 ส่งได้ อนุมัติเกินต้องมีเหตุผล
     ร่างเดิมก่อนระบบอนุมัติ = ส่งเข้าขั้นตอน (ฟอร์มขอเบิกเติมค่าเดิม แทนที่ร่าง) หรือลบ พิมพ์ = Print Format "Labour Advance" (DocPrint) ปุ่มแต่ละขั้นตามสิทธิ์จาก server (can_review / can_pay / can_withdraw / can_cancel) -->
<template>
	<div>
		<TopBar title="เบิกล่วงหน้า" :subtitle="state.project?.project_name">
			<template #actions>
				<button
					v-if="!wide"
					type="button"
					class="ss-icon-btn"
					:class="{ 'is-spinning': loading }"
					aria-label="โหลดใหม่"
					@click="load"
				>
					<Icon name="refresh" :size="20" />
				</button>
			</template>
		</TopBar>

		<div class="ss-content">
			<Skeleton v-if="data === null" />
			<LoadError v-else-if="failed && !data.rows.length" @retry="load" />
			<template v-else>
				<div class="ss-stats ss-stats--3">
					<div class="ss-stat lav-tone" style="--i: 0">
						<span class="ss-stat-icon"><Icon name="calculator" :size="20" /></span>
						<span class="ss-stat-value">{{ money(outstanding) }}</span>
						<span class="ss-stat-label">ค้างหักคืน · {{ owing }} คน</span>
					</div>
					<div class="ss-stat lav-tone" style="--i: 1">
						<span class="ss-stat-icon"><Icon name="clock" :size="20" /></span>
						<span class="ss-stat-value">{{ counts.pending }}</span>
						<span class="ss-stat-label">รออนุมัติ · {{ money(sum_of("pending")) }} บาท</span>
					</div>
					<div class="ss-stat lav-tone" style="--i: 2">
						<span class="ss-stat-icon"><Icon name="wallet" :size="20" /></span>
						<span class="ss-stat-value">{{ counts.approved }}</span>
						<span class="ss-stat-label">รอจ่าย · {{ money(sum_of("approved")) }} บาท</span>
					</div>
				</div>

				<ListHead
					v-if="wide"
					v-model="tab"
					:tabs="tabs"
					v-model:search="txt"
					search_placeholder="ค้นหาชื่อ ชื่อเล่น เลขใบ ผู้ขอ"
					:loading="loading"
					:create="data.can_create ? 'ขอเบิก' : ''"
					@refresh="load"
					@create="open_new"
				/>
				<StatusTabs v-else v-model="tab" :options="tabs" />

				<ListCard :on="wide">
					<Empty v-if="!shown.length" icon="inbox" :title="rows.length ? 'ไม่มีรายการ' : 'ยังไม่มีการเบิกล่วงหน้า'">
						<button v-if="txt" type="button" class="ss-btn ss-btn--soft" @click="txt = ''">ล้างคำค้น</button>
						<button v-else-if="!rows.length && data.can_create" type="button" class="ss-btn ss-btn--primary" @click="open_new">
							ขอเบิก
						</button>
					</Empty>
					<DataTable v-else-if="wide" :rows="shown" :columns="COLUMNS" @open="open">
						<template #worker_name="{ row }">
							<span class="ss-cell-main">{{ row.worker_name }}</span>
							<small>{{ row.name }}</small>
						</template>
						<template #requested_by_name="{ row }">
							<template v-if="row.requested_by">
								<span class="ss-cell-main">{{ row.requested_by_name || row.requested_by }}</span>
								<small>{{ thai_date(row.requested_on) }}</small>
							</template>
							<span v-else class="ss-muted">ก่อนเริ่มระบบอนุมัติ</span>
						</template>
						<template #needed_date="{ row }">{{ row.needed_date ? thai_date(row.needed_date) : "—" }}</template>
						<template #date="{ row }">{{ row.docstatus === 1 ? thai_date(row.date) : "—" }}</template>
						<template #amount="{ row }"><b>{{ money(row.amount) }}</b></template>
						<template #deducted_amount="{ row }">
							<span :class="{ 'ss-muted': !paid(row) }">{{ paid(row) ? money(row.deducted_amount) : "—" }}</span>
						</template>
						<template #outstanding_amount="{ row }">
							<span :class="{ 'ss-muted': !paid(row) }">{{ paid(row) ? money(row.outstanding_amount) : "—" }}</span>
						</template>
						<template #status_label="{ row }">
							<span class="ss-tag" :class="`tone-${row.status_tone}`">{{ row.status_label }}</span>
						</template>
					</DataTable>
					<div v-else class="ss-list">
						<button v-for="row in shown" :key="row.name" type="button" class="ss-card" @click="open(row)">
							<div class="ss-card-head">
								<span class="ss-card-main">
									<span class="ss-card-title">{{ row.worker_name }}</span>
									<span class="ss-card-meta">{{ row.name }} · {{ key_date(row) }}</span>
								</span>
								<span class="ss-qty"><b>{{ money(row.amount) }}</b><small>บาท</small></span>
							</div>
							<div class="ss-chips">
								<span class="ss-tag" :class="`tone-${row.status_tone}`">{{ row.status_label }}</span>
								<span v-if="paid(row) && row.outstanding_amount" class="ss-chip">ค้าง {{ money(row.outstanding_amount) }}</span>
							</div>
						</button>
					</div>
				</ListCard>
			</template>
		</div>

		<Teleport to="#ss-layer">
			<Transition name="ss-pop">
				<button v-if="!wide && data?.can_create" type="button" class="ss-fab" @click="open_new">
					<Icon name="plus" :size="26" :stroke="2.6" />
					<span>ขอเบิก</span>
				</button>
			</Transition>
		</Teleport>

		<!-- ขอเบิก (ส่งแทนคนงาน = รออนุมัติทันที ไม่ถามบัญชี ไม่จ่าย) -->
		<Sheet :open="creating" title="ขอเบิกล่วงหน้า" :subtitle="`${state.project?.project_name || ''} · ผู้ขอ ${me}`" form @close="close_new">
			<div class="lav-form">
				<p v-if="form.replace" class="ss-note">ส่งร่างเดิม {{ form.replace }} เข้าขั้นตอนอนุมัติ: ตรวจข้อมูลแล้วส่ง ร่างเดิมจะถูกแทนที่ด้วยคำขอนี้</p>
				<Picker
					v-model="form.worker"
					label="คนงาน"
					:options="worker_options"
					required
					empty_text="ไม่มีคนงานที่บริษัทจ่ายเอง (คนงานของ ผรม. ขอเบิกกับหัวหน้าชุด)"
					@update:model-value="load_limit"
				/>
				<Skeleton v-if="form.worker && limit_loading" :rows="2" />
				<div v-else-if="limit_error" class="ss-note ss-note--warn">
					โหลดวงเงินไม่สำเร็จ
					<button type="button" class="ss-link" @click="load_limit(form.worker)">ลองใหม่</button>
				</div>
				<LimitBreakdown v-else-if="limit" :limit="limit" :amount="Number(form.amount) || 0" mode="request" />
				<label class="ss-field">
					<span class="ss-field-label">จำนวนเงินที่ขอ<em>*</em></span>
					<MoneyInput v-model="form.amount" />
				</label>
				<div class="ss-field">
					<span class="ss-field-label">วันที่ต้องการรับเงิน<em>*</em></span>
					<DateInput v-model="form.needed_date" :min="today()" />
				</div>
				<label class="ss-field">
					<span class="ss-field-label">เหตุผลที่ขอเบิก<em>*</em></span>
					<textarea v-model="form.reason" class="ss-input" rows="3" placeholder="เช่น ค่าเทอมลูก ค่ารักษาพยาบาล"></textarea>
				</label>
				<div class="ss-field">
					<span class="ss-field-label">ผู้อนุมัติ<em>*</em></span>
					<SelectBox v-model="form.approver" :options="data?.approvers || []" placeholder="เลือกผู้อนุมัติ" />
					<small v-if="!data?.approvers?.length" class="ss-muted">ยังไม่มีผู้อนุมัติของโครงการนี้ (ผู้จัดการโครงการที่ผูกพนักงานไว้)</small>
					<small v-else class="ss-muted">แจ้งเตือนเฉพาะคนนี้ ผู้มีสิทธิ์อนุมัติคนอื่นอนุมัติแทนได้</small>
				</div>
				<p class="ss-note">ผู้อนุมัติตรวจคำขอก่อน แล้วบันทึกจ่ายเมื่อคนงานรับเงินจริง หักคืนจากค่าแรงรอบถัดไปอัตโนมัติ</p>
			</div>
			<template #footer>
				<div class="ss-sheet-actions">
					<button type="button" class="ss-btn ss-btn--ghost ss-btn--lg" @click="close_new">ยกเลิก</button>
					<button
						type="button"
						class="ss-btn ss-btn--primary ss-btn--lg ss-grow"
						:disabled="busy || !can_send"
						@click="send"
					>
						<Icon name="send" :size="18" /> ส่งคำขอ
					</button>
				</div>
			</template>
		</Sheet>

		<!-- รายละเอียด (ทุกสถานะ อ่านได้แม้ไม่มีปุ่ม) -->
		<Sheet :open="!!viewing" :title="viewing?.worker_name" :subtitle="`${viewing?.name || ''} · ${state.project?.project_name || ''}`" @close="close_view">
			<Skeleton v-if="!detail" :rows="4" />
			<div v-else class="lav-detail">
				<!-- จัดแบบเดียวกับใบพิมพ์ (แบบ Codex): ผู้ขอ+จำนวนเงิน, ข้อมูลรับเงิน, เหตุผล, การตรวจสอบและอนุมัติ, เกินวงเงิน, การจ่ายเงิน, การหักคืน -->
				<div class="lav-top">
					<div class="lav-who">
						<small>ผู้ขอเบิกเงิน</small>
						<b>{{ detail.worker_name }}<span v-if="detail.nickname"> ({{ detail.nickname }})</span></b>
						<span v-if="detail.position || detail.team">{{ [detail.position, detail.team && `ทีม ${detail.team}`].filter(Boolean).join(" · ") }}</span>
						<small>{{ detail.worker }}<template v-if="detail.daily_rate"> · ค่าแรง {{ money(detail.daily_rate) }} บาท/วัน</template></small>
					</div>
					<div class="lav-amount">
						<small>จำนวนเงินที่ขอเบิก</small>
						<b>{{ money(detail.amount) }} <small>บาท</small></b>
						<span class="ss-tag" :class="`tone-${detail.status_tone}`">{{ detail.status_label }}</span>
					</div>
				</div>
				<p v-if="legacy_draft" class="ss-note ss-note--warn">
					ร่างนี้สร้างก่อนมีขั้นตอนอนุมัติ ยังไม่ได้จ่าย กด "ส่งเข้าขั้นตอนอนุมัติ" เพื่อขออนุมัติตามขั้นตอนใหม่ หรือลบถ้าไม่ใช้แล้ว
				</p>

				<div class="lav-panel">
					<div>
						<small>บัญชีรับเงินของคนงาน</small>
						<b>{{ detail.bank_text || "รับเงินสด / ไม่ได้ระบุบัญชี" }}</b>
						<small v-if="detail.account_holder">ชื่อบัญชี {{ detail.account_holder }}</small>
					</div>
					<div>
						<small>ต้องการรับเงินวันที่</small>
						<b>{{ detail.needed_date ? thai_date(detail.needed_date, { year: "full" }) : "ไม่ระบุ" }}</b>
					</div>
				</div>

				<div class="lav-row">
					<span>เหตุผลที่ขอเบิก</span>
					<div>
						<p class="lav-text">{{ detail.reason || detail.remark || "—" }}</p>
						<button v-if="detail.attachment" type="button" class="ss-link lav-attach" @click="open_attachment(detail.attachment)">
							<Icon name="file" :size="14" /> เปิดหลักฐานแนบ
						</button>
					</div>
				</div>
				<div v-if="!detail.requested_by" class="lav-row">
					<span>สร้างโดย</span>
					<div>{{ detail.owner_name }} · {{ when(detail.creation) }}</div>
				</div>

				<section>
					<h3 class="lav-section"><span>การตรวจสอบและอนุมัติ</span><small>วงเงิน ณ วันที่ดำเนินการ</small></h3>
					<div class="lav-event" :class="{ 'is-done': detail.requested_by }">
						<span class="lav-event-key">ส่งคำขอ</span>
						<div>
							<template v-if="detail.requested_by">
								<b>{{ detail.requested_by_name || detail.requested_by }}</b>
								<small>{{ when(detail.requested_on) }}</small>
							</template>
							<small v-else>{{ detail.docstatus === 1 ? "ก่อนเริ่มระบบอนุมัติ" : "ยังไม่ได้ส่งคำขอ" }}</small>
						</div>
						<div v-if="detail.requested_by" class="lav-event-side">
							<span>วงเงิน <b>{{ money(detail.request_limit) }}</b> บาท</span>
							<b v-if="detail.over_request" class="lav-over">เกิน {{ money(detail.amount - detail.request_limit) }} บาท</b>
							<small v-else>อยู่ในวงเงิน</small>
						</div>
					</div>
					<div class="lav-event" :class="{ 'is-done': detail.reviewed_by }">
						<span class="lav-event-key">{{ review_label }}</span>
						<div>
							<template v-if="detail.reviewed_by">
								<b>{{ detail.reviewed_by_name || detail.reviewed_by }}</b>
								<small>{{ when(detail.reviewed_on) }}</small>
								<small v-if="detail.review_entered_by">
									{{ detail.review_mode === "Proxy" ? `ลงนามแทนโดย ${detail.review_entered_by_name}` : `ลงนามในเอกสารฉบับจริงแล้ว · บันทึกโดย ${detail.review_entered_by_name}` }}
								</small>
							</template>
							<small v-else>{{ detail.approval_status === "Pending" ? `รอ ${detail.approver_name || "ผู้จัดการโครงการ"} พิจารณา` : detail.approval_status === "Withdrawn" ? "ถอนคำขอแล้ว" : "ยังไม่ได้พิจารณา" }}</small>
						</div>
						<div v-if="detail.reviewed_by && detail.approval_status !== 'Rejected'" class="lav-event-side">
							<span>วงเงิน <b>{{ money(detail.review_limit) }}</b> บาท</span>
							<b v-if="detail.over_review" class="lav-over">เกิน {{ money(detail.amount - detail.review_limit) }} บาท</b>
							<small v-else>อยู่ในวงเงิน</small>
						</div>
					</div>
					<div v-if="detail.over_request || detail.over_review" class="lav-excess">
						<div class="lav-excess-head">
							<b><Icon name="alert" :size="16" /> ยอดขอเบิกเกินวงเงิน</b>
							<small>วงเงินเป็นเกณฑ์แจ้งเตือนประกอบการพิจารณา</small>
						</div>
						<div class="lav-excess-values">
							<span v-if="detail.over_request">ณ วันส่งคำขอ เกิน <b>{{ money(detail.amount - detail.request_limit) }} บาท</b></span>
							<span v-if="detail.over_review">ณ วันพิจารณา เกิน <b>{{ money(detail.amount - detail.review_limit) }} บาท</b></span>
						</div>
						<p v-if="detail.review_note && detail.approval_status !== 'Rejected'" class="lav-excess-note">
							<b>เหตุผลประกอบการพิจารณา:</b> {{ detail.review_note }}
						</p>
					</div>
					<div v-if="detail.review_note && !(detail.over_review && detail.approval_status !== 'Rejected')" class="lav-row">
						<span>{{ detail.approval_status === "Rejected" ? "เหตุผลที่ไม่อนุมัติ" : "ความเห็น" }}</span>
						<p class="lav-text">{{ detail.review_note }}</p>
					</div>
				</section>

				<LimitBreakdown v-if="detail.limit" :limit="detail.limit" :amount="detail.amount" :mode="detail.can_review ? 'review' : 'view'" />

				<section v-if="detail.docstatus === 1">
					<h3 class="lav-section"><span>การจ่ายเงิน</span><small>สำหรับฝ่ายบัญชี</small></h3>
					<div class="lav-event is-done">
						<span class="lav-event-key">ผู้จ่ายเงิน</span>
						<div>
							<b>{{ detail.paid_by_name || detail.paid_by || "—" }}</b>
							<small v-if="detail.paid_on">บันทึกเมื่อ {{ when(detail.paid_on) }}</small>
						</div>
						<div class="lav-event-side">
							<small>วันที่จ่ายเงิน</small>
							<b>{{ thai_date(detail.date, { year: "full" }) }}</b>
						</div>
					</div>
					<div class="lav-pay">
						<div>
							<small>บัญชีที่จ่ายเงิน</small>
							<b>{{ detail.paid_from_label || detail.paid_from_account }}</b>
							<small v-if="detail.remark">{{ detail.remark }}</small>
						</div>
						<div v-if="detail.journal_entry" class="lav-event-side">
							<small>เลขที่ใบสำคัญบัญชี</small>
							<b>{{ detail.journal_entry }}</b>
						</div>
					</div>
				</section>

				<section v-if="detail.docstatus === 1">
					<h3 class="lav-section"><span>การหักคืนจากค่าแรง</span><small>หน่วย: บาท</small></h3>
					<div class="lav-recovery">
						<b>{{ detail.status === "Deducted" ? "หักคืนครบแล้ว" : detail.deducted_amount ? "หักคืนบางส่วน" : "ยังไม่ได้หักคืน" }}</b>
						<div><small>หักคืนแล้ว</small><b>{{ money(detail.deducted_amount) }}</b></div>
						<div><small>คงเหลือหักคืน</small><b>{{ money(detail.outstanding_amount) }}</b></div>
					</div>
					<p v-if="!detail.deductions.length" class="ss-muted lav-small">ยังไม่มีรายการหักคืน · เริ่มหักจากค่าแรงงวดถัดไป</p>
					<table v-else class="lav-table">
						<thead>
							<tr><th>งวด / ใบลงเวลา</th><th class="is-num">หักงวดนี้</th><th class="is-num">คงเหลือ</th></tr>
						</thead>
						<tbody>
							<tr v-for="d in detail.deductions" :key="d.timesheet">
								<td>{{ thai_date(d.from_date) }}–{{ thai_date(d.to_date, { year: true }) }}<small>{{ d.timesheet }}</small></td>
								<td class="is-num">{{ money(d.amount) }}</td>
								<td class="is-num">{{ money(d.balance) }}</td>
							</tr>
						</tbody>
					</table>
					<p v-if="detail.blocking_sheets.length" class="ss-muted lav-small">
						ยกเลิกการจ่ายไม่ได้: ยกเลิกใบลงเวลา {{ detail.blocking_sheets.join(", ") }} ก่อน
					</p>
				</section>

				<!-- ลงชื่อแทน: ผู้มีสิทธิ์บันทึกผลแทนผู้อนุมัติอีกคน (ผู้ใหญ่ที่เซ็นกระดาษ / ลงนามแทนด้วยลายเซ็นตัวเอง) -->
				<template v-if="detail.can_review && detail.behalf_options?.length">
					<div class="ss-field">
						<span class="ss-field-label">พิจารณาในชื่อ</span>
						<SelectBox v-model="behalf" :options="behalf_choices" />
					</div>
					<div v-if="behalf" class="ss-field">
						<span class="ss-field-label">วิธีลงชื่อแทน<em>*</em></span>
						<SelectBox v-model="sign_mode" :options="SIGN_MODES" />
					</div>
				</template>
				<label v-if="detail.can_review || (detail.can_pay && returning)" class="ss-field">
					<span class="ss-field-label">
						{{
							!detail.can_review
								? "เหตุผลที่ส่งคืนคำขอ"
								: review_over
									? "เหตุผล (ต้องระบุ: ไม่อนุมัติ หรืออนุมัติเกินวงเงิน)"
									: "เหตุผล (ต้องระบุถ้าไม่อนุมัติ)"
						}}
					</span>
					<textarea v-model="note" class="ss-input" rows="2"></textarea>
				</label>
				<p v-if="detail.can_review" class="ss-note">อนุมัติแล้วจะส่งให้ฝ่ายบัญชีจ่าย ยังไม่ได้จ่ายเงินให้คนงาน</p>
			</div>
			<template v-if="detail && (has_actions || detail.can_print)" #footer>
				<div class="ss-sheet-actions">
					<!-- พิมพ์ = ปุ่มแรกของแถวล่าง (ผู้ใช้ขอ 2026-12-19) ไม่มีปุ่มอื่น = ปุ่มเต็มแถว -->
					<button
						v-if="detail.can_print"
						type="button"
						class="ss-btn ss-btn--soft ss-btn--lg"
						:class="{ 'ss-grow': !has_actions }"
						@click="open_print"
					>
						<Icon name="printer" :size="18" /> พิมพ์
					</button>
					<template v-if="detail.can_review">
						<button type="button" class="ss-btn ss-btn--ghost-danger ss-btn--lg" :disabled="busy || !note.trim()" @click="review(false)">
							<Icon name="x" :size="18" /> ไม่อนุมัติ
						</button>
						<button
							type="button"
							class="ss-btn ss-btn--primary ss-btn--lg ss-grow"
							:disabled="busy || (review_over && !note.trim())"
							@click="review(true)"
						>
							<Icon name="check" :size="18" /> อนุมัติ
						</button>
					</template>
					<template v-else-if="detail.can_pay">
						<button
							type="button"
							class="ss-btn ss-btn--ghost-danger ss-btn--lg"
							:disabled="busy || (returning && !note.trim())"
							@click="returning ? withdraw() : (returning = true)"
						>
							<Icon name="undo" :size="18" /> {{ returning ? "ยืนยันส่งคืน" : "ส่งคืนคำขอ" }}
						</button>
						<button type="button" class="ss-btn ss-btn--primary ss-btn--lg ss-grow" :disabled="busy" @click="open_pay">
							<Icon name="wallet" :size="18" /> จ่ายเงิน
						</button>
					</template>
					<button v-else-if="detail.can_withdraw" type="button" class="ss-btn ss-btn--ghost-danger ss-btn--lg ss-grow" :disabled="busy" @click="withdraw">
						<Icon name="undo" :size="18" /> ถอนคำขอ
					</button>
					<button
						v-else-if="detail.can_cancel && !detail.blocking_sheets.length"
						type="button"
						class="ss-btn ss-btn--ghost-danger ss-btn--lg ss-grow"
						:disabled="busy"
						@click="cancel"
					>
						<Icon name="ban" :size="18" /> ยกเลิกการจ่าย
					</button>
					<template v-else-if="legacy_draft">
						<button type="button" class="ss-btn ss-btn--ghost-danger ss-btn--lg" :disabled="busy" @click="cancel">
							<Icon name="trash" :size="18" /> ลบร่างเดิม
						</button>
						<button type="button" class="ss-btn ss-btn--primary ss-btn--lg ss-grow" :disabled="busy" @click="send_legacy">
							<Icon name="send" :size="18" /> ส่งเข้าขั้นตอนอนุมัติ
						</button>
					</template>
				</div>
			</template>
		</Sheet>

		<!-- บันทึกจ่าย (บัญชี) = Submit + Journal Entry -->
		<Sheet :open="paying" title="จ่ายเงินเบิกล่วงหน้า" :subtitle="detail && `${detail.worker_name} · ${money(detail.amount)} บาท`" form @close="paying = false">
			<div class="lav-form">
				<SelectBox v-model="pay_form.paid_from_account" :options="data?.cash_accounts || []" label="จ่ายจากบัญชี" />
				<div class="ss-field">
					<span class="ss-field-label">วันที่จ่ายจริง<em>*</em></span>
					<DateInput v-model="pay_form.date" :max="today()" :min="detail?.reviewed_on ? String(detail.reviewed_on).slice(0, 10) : undefined" />
				</div>
				<label class="ss-field">
					<span class="ss-field-label">หมายเหตุ</span>
					<input v-model="pay_form.remark" class="ss-input" />
				</label>
				<p class="ss-note">บันทึกแล้วลงบัญชีจ่ายเงินทันที (Journal Entry) ระบบหักคืนในใบลงเวลารอบถัดไป</p>
			</div>
			<template #footer>
				<div class="ss-sheet-actions">
					<button
						type="button"
						class="ss-btn ss-btn--primary ss-btn--block ss-btn--lg"
						:disabled="busy || !pay_form.paid_from_account || !pay_form.date"
						@click="pay"
					>
						<span v-if="busy" class="ss-spinner"></span>
						<template v-else>ยืนยันจ่าย {{ detail && money(detail.amount) }} บาท</template>
					</button>
				</div>
			</template>
		</Sheet>

		<DocPrint
			v-if="detail?.can_print"
			ref="printer"
			doctype="Labour Advance"
			:name="detail.name"
			:title="`ใบขอเบิก ${detail.name}`"
			:format="detail.print_html?.format"
			:pdf_url="pdf_url"
			:with_copies="false"
		/>
		<ImageViewer :open="!!image" :images="image ? [image] : []" @close="image = null" />
	</div>
</template>

<script setup>
import { computed, nextTick, reactive, ref } from "vue";
import Icon from "../../../shared/components/Icon.vue";
import TopBar from "../../../shared/components/TopBar.vue";
import Skeleton from "../../../shared/components/Skeleton.vue";
import Empty from "../../../shared/components/Empty.vue";
import LoadError from "../../../shared/components/LoadError.vue";
import StatusTabs from "../../../shared/components/StatusTabs.vue";
import DataTable from "../../../shared/components/DataTable.vue";
import Sheet from "../../../shared/components/Sheet.vue";
import Picker from "../../../shared/components/Picker.vue";
import MoneyInput from "../../../shared/components/MoneyInput.vue";
import DateInput from "../../../shared/components/DateInput.vue";
import SelectBox from "../../../shared/components/SelectBox.vue";
import ListHead from "../../../shared/components/ListHead.vue";
import ListCard from "../../../shared/components/ListCard.vue";
import ImageViewer from "../../../shared/components/ImageViewer.vue";
import DocPrint from "../../../shared/docs/DocPrint.vue";
import LimitBreakdown from "../../../shared/approvals/LimitBreakdown.vue";
import { matches, use_wide } from "../../../shared/table.js";
import { ask, call, money, post, show_error, state, thai_date, toast, today } from "../../../shared/api.js";

const API = "consbiz.labour.";
const COLUMNS = [
	{ key: "worker_name", label: "คนงาน / เลขใบ", sort: true, class: "col-subject" },
	{ key: "requested_by_name", label: "ผู้ขอ / วันส่ง", sort: true },
	{ key: "needed_date", label: "ต้องการรับ", sort: true, class: "col-date is-date" },
	{ key: "date", label: "จ่ายจริง", sort: true, class: "col-date is-date" },
	{ key: "amount", label: "ยอดขอ", sort: true, class: "is-num" },
	{ key: "deducted_amount", label: "หักแล้ว", sort: true, class: "is-num" },
	{ key: "outstanding_amount", label: "คงค้าง", sort: true, class: "is-num" },
	{ key: "status_label", label: "สถานะ", class: "col-status" },
];
const TABS = [
	{ value: "all", label: "ทั้งหมด" },
	{ value: "pending", label: "รออนุมัติ" },
	{ value: "approved", label: "รอจ่าย" },
	{ value: "paid", label: "ค้างหักคืน" },
	{ value: "closed", label: "ปิดแล้ว" },
];

const wide = use_wide();
const data = ref(null);
const failed = ref(false);
const loading = ref(false);
const busy = ref(false);
const txt = ref("");
const tab = ref("all");

const rows = computed(() => data.value?.rows || []);
const paid = (r) => r.docstatus === 1;
const counts = computed(() => Object.fromEntries(TABS.map((t) => [t.value, rows.value.filter((r) => t.value === "all" || r.tab === t.value).length])));
const sum_of = (key) => rows.value.filter((r) => r.tab === key).reduce((s, r) => s + (r.amount || 0), 0);
const tabs = computed(() => TABS.map((t) => ({ ...t, count: counts.value[t.value] })));
// งานเปิดเรียงตามวันต้องการรับก่อน ตามด้วยรายการล่าสุด
const shown = computed(() =>
	rows.value
		.filter((r) => (tab.value === "all" || r.tab === tab.value) && matches(txt.value, r.worker_name, r.nickname, r.name, r.requested_by_name, r.reason))
		.sort((a, b) => {
			const open = (r) => (r.tab === "pending" || r.tab === "approved" ? 0 : 1);
			return open(a) - open(b) || (open(a) ? 0 : String(a.needed_date).localeCompare(String(b.needed_date)));
		})
);
const outstanding = computed(() => rows.value.filter(paid).reduce((s, r) => s + (r.outstanding_amount || 0), 0));
const owing = computed(() => new Set(rows.value.filter((r) => paid(r) && r.outstanding_amount > 0).map((r) => r.worker)).size);
const key_date = (r) =>
	paid(r) ? `จ่าย ${thai_date(r.date)}` : r.needed_date ? `ต้องการ ${thai_date(r.needed_date)}` : thai_date(r.modified);
const when = (v) => (v ? `${thai_date(v, { year: true })} ${String(v).slice(11, 16)} น.` : "");

async function load() {
	loading.value = true;
	try {
		data.value = await call(API + "get_advances", { project: state.project.name });
		failed.value = false;
	} catch (error) {
		show_error(error);
		failed.value = true;
		data.value ??= { rows: [], workers: [], cash_accounts: [] };
	} finally {
		loading.value = false;
	}
}

// ---------------------------------------------------------------- ขอเบิก
const creating = ref(false);
const form = reactive({});
const limit = ref(null);
const limit_loading = ref(false);
const limit_error = ref(false);
const me = computed(() => window.frappe?.boot?.user?.full_name || data.value?.user || "");
const worker_options = computed(() =>
	(data.value?.workers || []).map((w) => ({
		value: w.name,
		label: w.nickname ? `${w.worker_name} (${w.nickname})` : w.worker_name,
		description: [w.position, w.team].filter(Boolean).join(" · "),
	}))
);
const can_send = computed(
	() =>
		form.worker &&
		(limit.value || limit_error.value) &&
		Number(form.amount) > 0 &&
		form.needed_date &&
		form.needed_date >= today() &&
		form.reason?.trim() &&
		form.approver
);

function open_new(source = null) {
	const from = source?.name ? source : null; // ปุ่มสร้างส่ง event มา
	Object.assign(form, {
		worker: from?.worker || null,
		amount: from?.amount || null,
		needed_date: today(),
		reason: from?.remark || "",
		replace: from?.name || null,
		approver: default_approver(),
	});
	limit.value = null;
	creating.value = true;
	if (form.worker) load_limit(form.worker);
}
// ผู้อนุมัติ: คนที่เลือกครั้งก่อน (จำในเครื่อง) ถ้ายังอนุมัติโครงการนี้ได้ / มีคนเดียว = เลือกให้
const APPROVER_KEY = "consbiz.labour.advance_approver";
function default_approver() {
	const list = data.value?.approvers || [];
	const last = localStorage.getItem(APPROVER_KEY);
	if (list.some((a) => a.value === last)) return last;
	return list.length === 1 ? list[0].value : null;
}
// ร่างเดิมก่อนระบบอนุมัติ → ฟอร์มขอเบิกเติมคนงาน/ยอด/หมายเหตุเดิม ส่งแล้วแทนที่ร่าง (request_advance replace)
function send_legacy() {
	const from = detail.value;
	close_view();
	open_new(from);
}
const over_amount = computed(() => (limit.value ? Number(form.amount || 0) - Number(limit.value.limit || 0) : 0));
async function close_new() {
	if (form.worker && (form.amount || form.reason) && !(await ask("ทิ้งคำขอที่กรอกไว้?", { ok: "ทิ้งคำขอ", cancel: "กรอกต่อ", danger: true }))) return;
	creating.value = false;
}
// เปลี่ยนคนงาน = ล้างวงเงินเดิม ผลที่ตอบกลับช้าของคนก่อนหน้าไม่ทับ
let limit_request = 0;
async function load_limit(worker) {
	const request = ++limit_request;
	limit.value = null;
	limit_error.value = false;
	if (!worker) return;
	limit_loading.value = true;
	try {
		const result = await call(API + "get_advance_limit", { worker });
		if (request === limit_request) limit.value = result;
	} catch (error) {
		if (request === limit_request) limit_error.value = true;
		show_error(error);
	} finally {
		if (request === limit_request) limit_loading.value = false;
	}
}
async function send() {
	const worker = worker_options.value.find((w) => w.value === form.worker);
	const ok = await ask(`${worker?.label}\n${money(form.amount)} บาท · ต้องการรับ ${thai_date(form.needed_date, { year: true })}`, {
		title: "ส่งคำขอเบิก?",
		note: over_amount.value > 0 ? `เกินวงเงิน ${money(over_amount.value)} บาท ผู้อนุมัติจะเห็นคำเตือนนี้` : "",
		ok: "ส่งคำขอ",
	});
	if (!ok) return;
	busy.value = true;
	try {
		const result = await post(API + "request_advance", {
			worker: form.worker,
			amount: form.amount,
			needed_date: form.needed_date,
			reason: form.reason,
			approver: form.approver,
			replace: form.replace,
		});
		localStorage.setItem(APPROVER_KEY, form.approver);
		creating.value = false;
		const approver = data.value?.approvers?.find((a) => a.value === form.approver);
		toast(`ส่งคำขอ ${result.name} แล้ว รอ ${approver?.label || "ผู้อนุมัติ"} อนุมัติ`, "success");
		await load();
		open({ name: result.name, worker_name: worker?.label });
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}

// ---------------------------------------------------------------- รายละเอียด
const viewing = ref(null);
const detail = ref(null);
const note = ref("");
const returning = ref(false);
const image = ref(null);
let detail_request = 0;
async function open(row) {
	const request = ++detail_request;
	viewing.value = row;
	detail.value = null;
	note.value = "";
	returning.value = false;
	behalf.value = "";
	sign_mode.value = "Paper";
	try {
		const result = await call(API + "get_advance", { name: row.name });
		if (request === detail_request) detail.value = result;
	} catch (error) {
		show_error(error);
		if (request === detail_request) viewing.value = null;
	}
}
function close_view() {
	if (busy.value) return;
	detail_request++;
	viewing.value = null;
	detail.value = null;
}
const review_label = computed(() => ({ Approved: "อนุมัติ", Rejected: "ไม่อนุมัติ" })[detail.value?.reviewed_by && detail.value.approval_status] || (detail.value?.docstatus === 1 && detail.value?.reviewed_by ? "อนุมัติ" : "พิจารณา"));
const review_over = computed(() => detail.value?.can_review && detail.value.limit && detail.value.amount > detail.value.limit.limit);
// พิมพ์: แบบ HTML (print_html) = หน้าตัวอย่างทันที แบบอื่นที่ตั้งเอง = PdfViewer
const printer = ref(null);
const pdf_url = ref("");
async function open_print() {
	if (!detail.value.print_html?.format) {
		try {
			pdf_url.value = await call(API + "get_print_url", { name: detail.value.name, doctype: "Labour Advance" });
		} catch (error) {
			show_error(error);
			return;
		}
	}
	await nextTick();
	printer.value?.print();
}
const legacy_draft = computed(() => detail.value?.docstatus === 0 && !detail.value?.approval_status && data.value?.can_create);
const has_actions = computed(() => {
	const d = detail.value;
	return d && (d.can_review || d.can_pay || d.can_withdraw || (d.can_cancel && !d.blocking_sheets.length) || legacy_draft.value);
});
function open_attachment(url) {
	if (/\.(jpe?g|png|webp|gif|heic)$/i.test(url)) image.value = url;
	else window.open(url, "_blank", "noopener");
}

async function act(method, args, message) {
	busy.value = true;
	try {
		await post(API + method, args);
		toast(message, "success");
		const name = detail.value.name;
		await load();
		paying.value = false;
		busy.value = false;
		await open({ name, worker_name: detail.value?.worker_name });
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}
// ลงชื่อแทน: "" = ตัวเอง
const behalf = ref("");
const sign_mode = ref("Paper");
const SIGN_MODES = [
	{ value: "Paper", label: "ลงนามในเอกสารฉบับจริงแล้ว", description: "ใบพิมพ์ขึ้นชื่อผู้อนุมัติ ไม่มีรูปลายเซ็น" },
	{ value: "Proxy", label: "ลงนามแทนด้วยลายเซ็นของฉัน", description: "ใบพิมพ์ใช้ลายเซ็นของฉัน พร้อมข้อความ \"ลงนามแทน\"" },
];
const behalf_choices = computed(() => [{ value: "", label: `ตัวเอง (${me.value})` }, ...(detail.value?.behalf_options || [])]);
const review = (approve) =>
	act(
		"review_advance",
		{
			name: detail.value.name,
			approve: approve ? 1 : 0,
			reason: note.value,
			on_behalf: behalf.value || null,
			sign_mode: behalf.value ? sign_mode.value : null,
		},
		approve ? "อนุมัติแล้ว ส่งให้บัญชีจ่าย" : "บันทึกไม่อนุมัติแล้ว"
	);
async function withdraw() {
	if (!returning.value && !(await ask("หัวหน้าโครงการจะไม่เห็นคำขอนี้อีก ถ้าต้องการเบิกต้องส่งใหม่", { title: "ถอนคำขอ?", ok: "ถอนคำขอ", danger: true }))) return;
	act("withdraw_advance", { name: detail.value.name, reason: note.value }, returning.value ? "ส่งคืนคำขอแล้ว" : "ถอนคำขอแล้ว");
}
async function cancel() {
	const draft = detail.value.docstatus === 0;
	const ok = draft
		? await ask(`ลบร่าง ${detail.value.name} ถาวร`, { title: "ลบร่างใบเบิก?", ok: "ลบ", danger: true })
		: await ask("ยกเลิก Journal Entry ของการจ่ายนี้ด้วย", { title: "ยกเลิกการจ่าย?", ok: "ยกเลิกการจ่าย", cancel: "ไม่ยกเลิก", danger: true });
	if (!ok) return;
	busy.value = true;
	try {
		await post(API + "cancel_advance", { name: detail.value.name });
		toast(draft ? "ลบแล้ว" : "ยกเลิกการจ่ายแล้ว", "success");
		busy.value = false;
		close_view();
		await load();
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}

// ---------------------------------------------------------------- จ่าย
const paying = ref(false);
const pay_form = reactive({});
function open_pay() {
	Object.assign(pay_form, { paid_from_account: data.value?.cash_accounts?.[0]?.value || null, date: today(), remark: "" });
	paying.value = true;
}
async function pay() {
	const account = (data.value?.cash_accounts || []).find((a) => a.value === pay_form.paid_from_account);
	const ok = await ask(`${detail.value.worker_name}\n${money(detail.value.amount)} บาท จาก ${account?.label} · ${thai_date(pay_form.date, { year: true })}`, {
		title: "ยืนยันจ่ายเงิน?",
		ok: "จ่ายเงิน",
	});
	if (!ok) return;
	act("pay_advance", { name: detail.value.name, ...pay_form }, "จ่ายเงินแล้ว");
}

load();
</script>

<style scoped>
.lav-tone {
	--tone: var(--ss-brand);
	--tone-bg: var(--ss-brand-soft);
}
.lav-form,
.lav-detail {
	display: flex;
	flex-direction: column;
	gap: 14px;
}
.lav-text {
	margin: 0;
	white-space: pre-line;
	overflow-wrap: anywhere;
}
/* หน้ารายละเอียดจัดแบบใบพิมพ์ (แบบ Codex) */
.lav-detail small {
	color: var(--ss-muted);
	font-size: var(--ss-fs-sm);
}
.lav-top {
	display: flex;
	flex-wrap: wrap;
	justify-content: space-between;
	gap: 12px 20px;
}
.lav-who,
.lav-amount {
	display: flex;
	flex-direction: column;
	gap: 2px;
}
.lav-who > b {
	font-size: var(--ss-fs-lg);
	line-height: 1.3;
}
.lav-who > b span {
	font-weight: 500;
	color: var(--ss-text-2);
}
.lav-amount {
	align-items: flex-end;
	text-align: right;
}
.lav-amount > b {
	font-size: var(--ss-fs-xl);
	font-variant-numeric: tabular-nums;
	line-height: 1.2;
}
.lav-panel {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
	border-block: 1px solid var(--ss-border);
	background: var(--ss-surface-2);
}
.lav-panel > div {
	display: flex;
	flex-direction: column;
	gap: 2px;
	padding: 10px 14px;
}
.lav-panel > div + div {
	border-left: 1px solid var(--ss-border);
}
.lav-row {
	display: grid;
	grid-template-columns: 110px minmax(0, 1fr);
	gap: 12px;
}
.lav-row > span {
	font-weight: 600;
}
.lav-attach {
	display: inline-flex;
	align-items: center;
	gap: 4px;
	margin-top: 4px;
}
.lav-section {
	display: flex;
	align-items: center;
	gap: 10px;
	margin: 0 0 4px;
	font-size: var(--ss-fs);
	font-weight: 700;
}
.lav-section::after {
	content: "";
	order: 1;
	flex: 1;
	border-top: 1px solid var(--ss-border);
}
.lav-section small {
	order: 2;
	font-weight: 400;
}
.lav-event,
.lav-pay {
	display: grid;
	grid-template-columns: 110px minmax(0, 1fr) auto;
	gap: 4px 12px;
	padding: 8px 0;
	border-bottom: 1px solid var(--ss-border);
}
.lav-pay {
	grid-template-columns: minmax(0, 1fr) auto;
}
.lav-event > div,
.lav-pay > div {
	display: flex;
	flex-direction: column;
	min-width: 0;
}
.lav-event-key {
	display: flex;
	align-items: baseline;
	gap: 8px;
	font-weight: 600;
}
.lav-event-key::before {
	content: "";
	flex: none;
	width: 7px;
	height: 7px;
	border: 1.5px solid currentColor;
	border-radius: 50%;
	transform: translateY(-1px);
}
.lav-event.is-done .lav-event-key::before {
	background: currentColor;
}
.lav-event-side {
	align-items: flex-end;
	text-align: right;
	font-variant-numeric: tabular-nums;
}
.lav-over {
	color: var(--ss-warning);
}
.lav-excess {
	margin-top: 10px;
	padding: 10px 12px;
	border-left: 3px solid var(--ss-warning);
	border-radius: var(--ss-radius-sm);
	background: var(--ss-warning-soft);
}
.lav-excess-head {
	display: flex;
	flex-wrap: wrap;
	align-items: center;
	gap: 2px 10px;
}
.lav-excess-head b {
	display: inline-flex;
	align-items: center;
	gap: 6px;
	color: var(--ss-warning);
}
.lav-excess-values {
	display: flex;
	flex-wrap: wrap;
	gap: 2px 18px;
	margin-top: 4px;
}
.lav-excess-note {
	margin: 8px 0 0;
	padding-top: 8px;
	border-top: 1px solid var(--ss-border);
	white-space: pre-line;
}
.lav-recovery {
	display: grid;
	grid-template-columns: minmax(0, 1fr) auto auto;
	align-items: center;
	gap: 6px 18px;
	padding: 10px 14px;
	background: var(--ss-surface-2);
}
.lav-recovery > div {
	display: flex;
	flex-direction: column;
	align-items: flex-end;
	font-variant-numeric: tabular-nums;
}
@media (max-width: 520px) {
	.lav-row,
	.lav-event {
		grid-template-columns: minmax(0, 1fr) auto;
	}
	.lav-row > span,
	.lav-event-key {
		grid-column: 1 / -1;
	}
}
.lav-table {
	width: 100%;
	border-collapse: collapse;
	font-size: var(--ss-fs-sm);
}
.lav-table th,
.lav-table td {
	padding: 6px 8px;
	border-bottom: 1px solid var(--ss-border);
	text-align: left;
}
.lav-table th {
	color: var(--ss-muted);
	font-weight: 600;
}
.lav-table .is-num {
	text-align: right;
	font-variant-numeric: tabular-nums;
}
.lav-table small {
	display: block;
	color: var(--ss-muted);
}
.lav-small {
	font-size: var(--ss-fs-sm);
}
</style>
