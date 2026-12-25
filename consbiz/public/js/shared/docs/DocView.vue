<!-- รายละเอียดเอกสารจัดซื้อ/ขาย: หัวเอกสาร, ความคืบหน้า, รายการ, ยอดรวม, เอกสารต้นทาง/ปลายทาง, PDF, ส่งเอกสาร -->
<template>
<div :class="{ 'ss-purchase-page': sheet_view }">
		<TopBar :title="config.label" :breadcrumb="sheet_view ? 'จัดซื้อ' : mobile_view ? 'ขาย' : undefined" :subtitle="params.name" :back_to="list_view">
			<template #status>
				<span v-if="doc && !mobile_view" class="ss-tag" :class="`tone-${doc.status_tone}`">{{ doc.status_label }}</span>
			</template>
			<template #actions>
				<!-- เปิด/ปิด sidebar ขวา (มอบหมาย ไฟล์แนบ ความคิดเห็น ความเคลื่อนไหว) -->
				<button
					v-if="doc && !sheet_view && !mobile_view"
					type="button"
					class="ss-icon-btn"
					:class="{ 'is-on': side_open }"
					:aria-pressed="side_open"
					aria-label="แผงข้อมูลเอกสาร"
					title="แผงข้อมูลเอกสาร (มอบหมาย ไฟล์แนบ ความคิดเห็น)"
					@click="toggle_side"
				>
					<Icon name="panel-right" :size="19" />
				</button>
			</template>
		</TopBar>

		<div v-if="mobile_view">
			<div v-if="!doc" class="ss-content"><Skeleton :rows="3" /></div>
			<template v-else>
				<DocViewMobile :m="mobile" @rail="mobile_rail = $event" />
				<DocSumBar stacked :summary="doc.summary" :outstanding="doc.totals.outstanding_amount" :due_word="due_word" :actions="mobile_bar.actions" :menu="mobile_bar.menu" :busy="busy" />
			</template>
		</div>
		<div v-else class="ss-content ss-docview" :class="{ 'ss-purchase-view ss-purchase-content': sheet_view }">
			<div class="ss-doc-frame" :class="{ 'has-dock': sheet_view && doc && xl, 'has-rail': sheet_view && doc && xl && side_open }">
			<div v-if="doc" ref="doc_stick" class="ss-doc-stick" :class="{ 'is-stuck': purchase_stuck }">
				<FormHead
					:model-value="active_tab"
					:tabs="tabs"
					:actions="actions"
					:menu="menu"
					:busy="busy"
					:on-print="print"
					@update:model-value="select_tab"
				>
					<template v-if="sheet_view" #header-tools>
						<button
							type="button"
							class="ss-icon-btn ss-doc-rail-toggle"
							:class="{ 'is-on': side_open }"
							:aria-expanded="side_open"
							:aria-label="rail_label"
							title="ข้อมูลเพิ่มเติม"
							@click="toggle_side"
						>
							<Icon name="panel-right" :size="19" />
							<span v-if="!side_open && activity_count" class="ss-doc-rail-badge" aria-hidden="true">{{ activity_count }}</span>
						</button>
					</template>
				</FormHead>
			</div>
			<Skeleton v-if="!doc" :rows="3" />
			<div v-else-if="active_tab === 'main'" class="ss-doc-sheet" :class="{ 'ss-purchase-paper': sheet_view, 'ss-po-layout': sheet_view }" :role="sheet_view ? 'tabpanel' : null" :aria-label="sheet_view ? 'รายละเอียด' : null">
				<header v-if="sheet_view" class="ss-purchase-head">
					<MiniSteps :steps="doc.steps" show-progress />
				</header>
				<MiniSteps v-else :steps="doc.steps" />

				<!-- หัวเอกสารแบบการ์ด (ตกลง 2026-11-18): ข้อมูลเอกสาร | รายละเอียดการจัดซื้อ/ขาย เลขที่/สถานะอยู่แถบบน ขั้นตอนอยู่ใต้แท็บ -->
				<div class="ss-doc-cards">
					<section class="ss-doc-card">
						<h2 class="ss-doc-card-title"><Icon name="file" :size="18" /> ข้อมูลเอกสาร</h2>
						<dl class="ss-doc-fields">
							<div class="is-wide">
								<dt>{{ config.party || "เรื่อง" }}</dt>
								<dd>
									<InlineEdit
										v-if="!config.party && edit.title"
										:model-value="doc.title"
										:label="edit.title.label"
										:display="doc.title || doc.name"
										editable
										:save="(v) => save_field('title', v)"
									/>
									<template v-else>{{ doc.party || doc.title || doc.name }}</template>
								</dd>
							</div>
							<div>
								<dt>วันที่เอกสาร</dt>
								<dd :class="{ 'is-empty': sheet_view && !doc.date }">
									{{ thai_date(doc.date, { year: 'full' }) || (sheet_view ? "—" : "") }}
								</dd>
							</div>
							<PurchaseField v-if="sheet_view" label="บริษัท" :value="doc.company" />
							<div v-if="!sheet_view && doc.po_no && !edit.po_no">
								<dt>เลขที่ใบสั่งซื้อลูกค้า</dt>
								<dd>{{ doc.po_no }}</dd>
							</div>
							<div v-if="!sheet_view && doc.bill_no">
								<dt>เลขที่บิลผู้ขาย</dt>
								<dd>{{ doc.bill_no }}</dd>
							</div>
							<div class="is-wide">
								<dt>โครงการ</dt>
								<dd :class="{ 'is-empty': !doc.project }" :title="doc.project_name">
									<template v-if="doc.project"
										>{{ doc.project_name || doc.project }}
										<small v-if="!sheet_view || (doc.project_name && doc.project_name !== doc.project)">({{ doc.project }})</small></template
									>
									<template v-else>{{ sheet_view ? "—" : "–" }}</template>
								</dd>
							</div>
							<PurchaseField v-if="Object.hasOwn(purchase, 'cost_center')" label="ศูนย์ต้นทุน" :value="purchase.cost_center" />
							<PurchaseField v-if="sheet_view" label="ผู้จัดทำ" :value="doc.owner_name" icon="user" />
						</dl>
					</section>
					<section class="ss-doc-card">
						<h2 class="ss-doc-card-title">
							<Icon :name="config.section === 'buy' ? 'cart' : 'briefcase'" :size="18" />
							{{ detail_title }}
						</h2>
						<dl class="ss-doc-fields">
							<div v-if="doc.purpose" :class="{ 'is-wide': sheet_view }">
								<dt>วัตถุประสงค์</dt>
								<dd>{{ doc.purpose }}</dd>
							</div>
							<div v-if="sheet_view || doc.due || edit[due_field]">
								<dt>{{ sheet_view && (is_mr || params.kind === "po") ? "วันที่ต้องการ" : config.due || "วันที่ต้องการ" }}</dt>
								<dd :class="{ 'is-due': overdue, 'is-empty': !doc.due && !edit[due_field] }">
									<InlineEdit
										v-if="edit[due_field]"
										fieldtype="Date"
										:model-value="doc.due"
										:label="sheet_view && (is_mr || params.kind === 'po') ? 'วันที่ต้องการ' : edit[due_field].label"
										:display="thai_date(doc.due, { year: 'full' })"
										:min="doc.date"
										:apply_label="
											item_date_field === due_field ? 'ใช้วันนี้กับทุกรายการ' : null
										"
										required
										editable
										:save="(v, apply) => save_field(due_field, v, apply)"
									/>
									<template v-else>{{ thai_date(doc.due, { year: 'full' }) || "—" }}</template>
								</dd>
							</div>
							<template v-if="sheet_view">
								<PurchaseField
									v-for="field in purchasing_fields"
									:key="field.fieldname"
									v-bind="field"
									:editable="!!edit[field.fieldname]"
									:save="(value) => save_field(field.fieldname, value)"
								/>
								<PurchaseField v-if="signer_name" :label="doc.approval?.words.who || (is_mr ? 'ผู้อนุมัติ' : 'ผู้ลงนาม')" :value="signer_name" />
								<PurchaseField v-if="is_mr" label="ผู้ขอซื้อ" :value="doc.request_by" />
							</template>
							<div v-else>
								<dt>{{ is_mr ? "ผู้ขอซื้อ" : "ผู้จัดทำ" }}</dt>
								<dd class="ss-doc-person">
									<Icon name="user" :size="15" />{{ doc.request_by || doc.owner_name }}
								</dd>
							</div>
							<div v-if="!sheet_view && (is_mr || doc.approval)">
								<dt>{{ doc.approval?.words.who || "ผู้อนุมัติ" }}</dt>
								<dd :class="{ 'is-empty': !signer_name }">{{ signer_name || "–" }}</dd>
							</div>
							<!-- ช่องที่แก้ได้หลังส่ง (เลขที่ใบกำกับภาษี, เลขที่ PO ลูกค้า ฯลฯ) ที่ไม่ได้แสดงที่อื่น -->
							<div v-for="f in sheet_view ? [] : extra_fields" :key="f.fieldname">
								<dt>{{ f.label }}</dt>
								<dd :class="{ 'is-empty': f.read_only && !f.value }">
									<InlineEdit
										v-if="!f.read_only"
										:model-value="f.value"
										:label="f.label"
										add_label=""
										:fieldtype="f.fieldtype"
										:display="
											f.fieldtype === 'Date' ? thai_date(f.value, { year: 'full' }) : f.value
										"
										editable
										:save="(v) => save_field(f.fieldname, v)"
									/>
									<template v-else>{{ f.value || "—" }}</template>
								</dd>
							</div>
						</dl>
					</section>
				</div>

				<!-- ขั้นอนุมัติ/ลงนาม (consbiz/doc_approval.py): รออยู่ / ส่งกลับแก้ไข + เหตุผล / ลงนามแล้ว (บันทึกแทน + ไฟล์ที่เซ็น) -->
				<div v-if="approval_banner && (params.kind !== 'po' || doc.docstatus === 2 || (doc.docstatus === 0 && doc.amended_from))" class="ss-notice" :class="`tone-${approval_banner.tone}`">
					<Icon :name="approval_banner.icon" :size="22" />
					<div class="ss-grow">
						<div class="ss-notice-title">{{ approval_banner.title }}</div>
						<div class="ss-notice-text">
							{{ approval_banner.text }}
							<template v-if="doc.approval?.proof">
								· <a :href="doc.approval.proof" target="_blank" rel="noopener noreferrer">เอกสารที่ลงนาม</a>
							</template>
						</div>
					</div>
				</div>

				<!-- PO ที่แก้ตามใบงานเพิ่ม ผรม.: Rev. ปัจจุบัน + รอส่งผู้รับเหมา (ใครในฝ่ายจัดซื้อก็กดส่งได้) + PDF ฉบับก่อนๆ -->
				<div v-if="doc.revision" class="ss-notice" :class="doc.revision.pending ? 'tone-amber' : 'tone-blue'">
					<Icon :name="doc.revision.pending ? 'alert' : 'check'" :size="22" />
					<div class="ss-grow">
						<div class="ss-notice-title">
							Rev.{{ doc.revision.revision }}
							{{ doc.revision.pending ? "รอส่งฉบับนี้ให้ผู้รับเหมา" : "ส่งผู้รับเหมาแล้ว" }}
						</div>
						<div class="ss-notice-text">
							{{ doc.revision.note || "ฉบับตามสัญญาเดิม" }}
							<template v-if="!doc.revision.pending && doc.revision.sent_by_name">
								· ส่งโดย {{ doc.revision.sent_by_name }}
								{{ thai_date(doc.revision.sent_on, { year: 'full' }) }}
							</template>
							<template v-for="f in doc.revision.snapshots" :key="f.file_url">
								· <a :href="f.file_url" target="_blank" rel="noopener noreferrer">{{ f.file_name }}</a>
							</template>
						</div>
					</div>
					<button
						v-if="doc.revision.can_mark_sent"
						type="button"
						class="ss-btn ss-btn--primary"
						:disabled="busy"
						@click="mark_sent"
					>
						ส่งผู้รับเหมาแล้ว
					</button>
				</div>

				<section class="ss-doc-card ss-doc-card--items">
					<h2 class="ss-doc-card-title">
						<Icon name="layers" :size="18" /> {{ items_title }}
						<span class="ss-count">{{ doc.items.length }}</span>
					</h2>

					<!-- จอกว้าง: ตารางรายการ -->
					<div v-if="wide" class="ss-doc-table-wrap" :tabindex="sheet_view ? 0 : null" :role="sheet_view ? 'region' : null" :aria-label="sheet_view ? items_title : null">
						<table class="ss-table ss-table--doc ss-doc-table">
							<colgroup v-if="sheet_view">
								<col class="c-idx" />
								<col />
								<col class="c-qty" />
								<col class="c-uom" />
								<col class="c-rate" />
								<col class="c-amount" />
								<col v-if="has_item_date" class="c-date" />
							</colgroup>
							<thead>
								<tr>
									<th class="is-idx">#</th>
									<th>รายการ</th>
									<th class="is-num">จำนวน</th>
									<th>หน่วย</th>
									<th class="is-num">หน่วยละ</th>
									<th class="is-num">เป็นเงิน</th>
									<th v-if="has_item_date">{{ item_date_head }}</th>
								</tr>
							</thead>
							<tbody>
								<tr v-for="(it, i) in doc.items" :key="i" class="is-static">
									<td class="is-idx">{{ i + 1 }}</td>
									<td class="is-item">
										<b>{{ it.item_name || it.item_code }}</b>
										<small
											>{{ it.item_code
											}}<template v-if="item_progress(it)">
												· {{ item_progress(it) }}</template
											><template v-if="is_mr && it.custom_vat_nocal">
												· ไม่คิดภาษี</template
											></small
										>
										<RichText
											v-if="has_desc(it)"
											:html="it.description"
											class="ss-item-desc"
										/>
									</td>
									<td class="is-num">{{ num(it.qty) }}</td>
									<td>{{ it.uom }}</td>
									<td class="is-num">{{ money(it.rate) }}</td>
									<td class="is-num is-strong">{{ money(it.amount) }}</td>
									<td v-if="has_item_date" class="is-date">
										<InlineEdit
											v-if="item_date_field"
											fieldtype="Date"
											:model-value="it[item_date_field]"
											:label="item_date_label"
											:subtitle="it.item_name || it.item_code"
											:display="thai_date(it[item_date_field], { year: 'full' })"
											:min="doc.date"
											required
											editable
											:save="(v) => save_item(it, v)"
										/>
										<template v-else>{{
											thai_date(it.schedule_date || it.delivery_date, {
												year: 'full',
											})
										}}</template>
									</td>
								</tr>
							</tbody>
						</table>
					</div>

					<!-- มือถือ: แถวรายการในการ์ด -->
					<div v-else class="ss-doc-lines">
						<div v-for="(it, i) in doc.items" :key="i" class="ss-doc-line">
							<div class="ss-doc-row">
								<span class="ss-doc-title">{{ it.item_name || it.item_code }}</span>
								<b class="ss-doc-money">{{ money(it.amount) }}</b>
							</div>
							<span class="ss-card-meta ss-item-code">{{ it.item_code }}</span>
							<span class="ss-card-meta"
								>{{ num(it.qty) }} {{ it.uom }} × {{ money(it.rate)
								}}<template
									v-if="!item_date_field && (it.schedule_date || it.delivery_date)"
								>
									· ต้องการ
									{{ thai_date(it.schedule_date || it.delivery_date) }}</template
								></span
							>
							<span v-if="item_date_field" class="ss-card-meta"
								>{{ item_date_label }}
								<InlineEdit
									fieldtype="Date"
									:model-value="it[item_date_field]"
									:label="item_date_label"
									:subtitle="it.item_name || it.item_code"
									:display="thai_date(it[item_date_field])"
									:min="doc.date"
									required
									editable
									:save="(v) => save_item(it, v)"
							/></span>
							<RichText
								v-if="has_desc(it)"
								:html="it.description"
								:lines="4"
								class="ss-item-desc"
							/>
							<div v-if="item_progress(it) || it.custom_vat_nocal" class="ss-chips">
								<span v-if="item_progress(it)" class="ss-chip">{{
									item_progress(it)
								}}</span>
								<span v-if="it.custom_vat_nocal" class="ss-chip">ไม่คิดภาษี</span>
							</div>
						</div>
					</div>

					<!-- ใต้ตาราง: ปุ่มของรายการ -->
					<div class="ss-doc-items-foot">
						<button
							type="button"
							class="ss-btn ss-btn--ghost ss-doc-items-btn"
							title="ดาวน์โหลดรายการเป็นไฟล์ Excel (CSV)"
							@click="export_items"
						>
							<Icon name="receive" :size="15" /> ดาวน์โหลด
						</button>
					</div>
				</section>

				<section v-if="sheet_view && accounting_fields.length" class="ss-doc-card">
					<h2 class="ss-doc-card-title"><Icon name="calculator" :size="18" /> บัญชี</h2>
					<dl class="ss-doc-fields ss-purchase-accounting">
						<PurchaseField v-for="field in accounting_fields" :key="field.label" v-bind="field" />
					</dl>
					<div v-if="is_mr" class="ss-dv-flags">
						<span class="ss-flag" :class="{ 'is-on': doc.included_vat }">
							<span class="ss-checkmark" :class="{ 'is-on': doc.included_vat }"
								><Icon v-if="doc.included_vat" name="check" :size="12" :stroke="3.2"
							/></span>
							มูลค่ารวมภาษี
						</span>
						<span class="ss-flag" :class="{ 'is-on': doc.vat_override }">
							<span class="ss-checkmark" :class="{ 'is-on': doc.vat_override }"
								><Icon v-if="doc.vat_override" name="check" :size="12" :stroke="3.2"
							/></span>
							แก้ไขภาษี
						</span>
					</div>
				</section>

				<div class="ss-doc-foot">
					<div class="ss-doc-foot-notes">
						<section v-if="!sheet_view || doc.remarks || edit[remarks_field]" class="ss-doc-notes" :class="{ 'ss-doc-card': sheet_view }">
							<h2 v-if="sheet_view" class="ss-doc-card-title"><Icon name="message" :size="18" /> หมายเหตุ</h2>
							<div v-if="sheet_view || doc.remarks || edit[remarks_field]" class="ss-doc-remarks">
								<span v-if="!sheet_view" class="ss-doc-remarks-label"><Icon name="message" :size="17" /> หมายเหตุ</span>
								<InlineEdit
									v-if="edit[remarks_field]"
									:model-value="doc.remarks"
									label="หมายเหตุ"
									add_label=""
									multiline
									editable
									:save="(v) => save_field(remarks_field, v)"
									><div class="ss-text-block">{{ doc.remarks || "—" }}</div></InlineEdit
								>
								<div v-else class="ss-text-block" :class="{ 'is-empty': !doc.remarks }">
									{{ doc.remarks || "—" }}
								</div>
							</div>
						</section>
						<section v-if="sheet_view && (doc.delivery?.warehouse || doc.delivery?.warehouse_name || doc.delivery?.place?.length)" class="ss-doc-card">
							<h2 class="ss-doc-card-title"><Icon name="truck" :size="18" /> สถานที่จัดส่ง</h2>
							<PurchaseDelivery :delivery="doc.delivery" />
						</section>
					</div>
					<PurchaseTotals v-if="sheet_view" :summary="doc.summary" :outstanding="doc.totals.outstanding_amount" :currency="doc.currency" />
					<div v-else class="ss-doc-totals">
						<span class="ss-doc-totals-icon"><Icon name="calculator" :size="20" /></span>
						<div class="ss-totals">
							<div v-for="r in doc.summary.rows" :key="r.label">
								<span>{{ r.label }}</span
								><b>{{ money(r.value) }}</b>
							</div>
							<div class="is-grand">
								<span>{{ doc.summary.grand_label }}</span
								><b>{{ money(doc.summary.grand) }}</b>
							</div>
							<div v-if="doc.summary.in_words" class="ss-totals-words">
								({{ doc.summary.in_words }})
							</div>
							<template v-if="doc.summary.net !== undefined">
								<div v-for="d in doc.summary.deductions" :key="d.label" class="is-deduct">
									<span>{{ d.label }}</span
									><b>{{ money(d.value) }}</b>
								</div>
								<div class="is-net">
									<span>{{ doc.summary.net_label }}</span
									><b>{{ money(doc.summary.net) }}</b>
								</div>
							</template>
							<div v-if="doc.totals.outstanding_amount" class="is-due">
								<span>ค้าง{{ due_word }}</span
								><b>{{ money(doc.totals.outstanding_amount) }}</b>
							</div>
						</div>
					</div>
				</div>

				<section v-if="sheet_view && additional_fields.length" class="ss-doc-card ss-purchase-more">
					<h2 class="ss-doc-card-title">
						<button type="button" class="ss-purchase-more-toggle" :aria-expanded="show_more" aria-controls="purchase-more-fields" @click="show_more = !show_more">
							เพิ่มเติม
							<Icon :name="show_more ? 'chevron-up' : 'chevron-down'" :size="18" />
						</button>
					</h2>
					<div v-show="show_more" id="purchase-more-fields" class="ss-purchase-more-fields">
						<dl class="ss-doc-fields ss-purchase-accounting">
							<PurchaseField
								v-for="field in additional_fields"
								:key="field.fieldname"
								v-bind="field"
								:editable="!!edit[field.fieldname]"
								:save="(value) => save_field(field.fieldname, value)"
							/>
						</dl>
					</div>
				</section>
			</div>
			<PurchaseViewTab v-else :key="active_tab" :tab="tab_content[active_tab]" :currency="doc.currency" />
			<!-- ไม่ใช้ v-show: คอลัมน์กริดกว้าง 0 ↔ 300px เลื่อนเปิด-ปิดได้ (ปิด = inert ไม่รับโฟกัส) -->
			<aside v-if="sheet_view && doc && xl" class="ss-purchase-rail" :inert="!side_open" :aria-hidden="!side_open" aria-label="ข้อมูลเพิ่มเติม">
				<div ref="docked_rail" class="ss-purchase-rail-scroll" />
			</aside>
			</div>
		</div>

		<Sheet
			v-if="sheet_view"
			:open="!!doc && side_open && !xl && !mobile_view"
			:side="wide"
			:half="!wide"
			title="ข้อมูลเพิ่มเติม"
			@close="side_open = false"
		>
			<div ref="sheet_rail" />
		</Sheet>

		<!-- Keep the activity mounted for the closed badge and preserve the comment draft across breakpoints. -->
		<div v-if="sheet_view" v-show="false" ref="hidden_rail" />
		<Teleport v-if="doc && rail_target" :to="rail_target">
			<DocActivity
				ref="activity"
				class="ss-purchase-activity"
				:kind="params.kind"
				:name="params.name"
				:doctype="config.doctype"
				:comments_only="params.kind === 'po'"
				@count="activity_count = $event"
			>
				<template #approval>
					<section v-if="config.pending && (approval_banner || approval_summary)" class="ss-act-block">
						<h3>การอนุมัติ/ลงนาม</h3>
						<div v-if="approval_banner" class="ss-purchase-approval ss-notice" :class="`tone-${approval_banner.tone}`">
							<Icon :name="approval_banner.icon" :size="18" />
							<div>
								<div class="ss-notice-title">{{ approval_banner.title }}</div>
								<div class="ss-notice-text">{{ approval_banner.text }}</div>
								<a v-if="doc.approval.proof" :href="doc.approval.proof" target="_blank" rel="noopener">เอกสารที่ลงนาม</a>
							</div>
						</div>
						<p v-else class="ss-act-muted">{{ approval_summary }}</p>
					</section>
				</template>
				<DocRelated :links="related" :label="link_label" always @open="open_link" />
			</DocActivity>
		</Teleport>

		<!-- sidebar ขวาแยกจากเนื้อหา: จอ ≥1480 กางค้างและดันเนื้อหา (html[data-rside]) จอเล็กกว่าเลื่อนทับพร้อมพื้นหลังมืด -->
		<Teleport v-if="!sheet_view && !mobile_view" to="#ss-layer">
			<Transition name="ss-rside-fade">
				<div v-if="side_open && !xl" class="ss-rside-backdrop" @click="side_open = false"></div>
			</Transition>
			<Transition name="ss-rside">
				<aside
					v-if="side_open && doc"
					class="ss-rside"
					:class="{ 'is-overlay': !xl }"
					aria-label="ข้อมูลเอกสาร"
				>
					<header class="ss-rside-head">
						<b>ข้อมูลเอกสาร</b>
						<button
							type="button"
							class="ss-icon-btn ss-icon-btn--sm"
							aria-label="ปิดแผง"
							@click="toggle_side"
						>
							<Icon name="x" :size="18" />
						</button>
					</header>
					<div class="ss-rside-body">
						<DocActivity
							ref="activity"
							:kind="params.kind"
							:name="params.name"
							:doctype="config.doctype"
						>
							<DocRelated :links="related" :label="link_label" @open="open_link" />
						</DocActivity>
					</div>
				</aside>
			</Transition>
		</Teleport>


		<Sheet :open="confirm" :title="`${submit_word}${config.label}`" :subtitle="params.name" @close="confirm = false">
			<p v-if="doc?.approval" class="ss-muted">
				{{ submit_word }}แล้วเอกสารมีผล ({{ doc.approval.mode === "sign" ? "ชื่อและลายเซ็นของคุณขึ้นในช่องผู้อนุมัติของแบบพิมพ์" : "สั่งซื้อต่อได้" }})
				แก้ได้เฉพาะบางช่อง (มีรูปดินสอ)
			</p>
			<p v-else class="ss-muted">
				ยืนยันแล้วแก้ได้เฉพาะบางช่อง (มีรูปดินสอ) เช่น กำหนดส่ง เลขที่อ้างอิง
				ที่เหลือต้องยกเลิกแล้วแก้ในระบบเต็ม
			</p>
			<div v-if="doc" class="ss-facts ss-facts--grid">
				<div class="ss-fact">
					<span>{{ config.party || "เรื่อง" }}</span
					><b>{{ doc.party || doc.title }}</b>
				</div>
				<div class="ss-fact">
					<span>ยอดรวม</span><b>{{ money(doc.summary.grand) }}</b>
				</div>
			</div>
			<template #footer>
				<button
					type="button"
					class="ss-btn ss-btn--primary ss-btn--block ss-btn--lg"
					:disabled="busy"
					@click="submit"
				>
					<span v-if="busy" class="ss-spinner"></span>
					<template v-else>{{ submit_word }}</template>
				</button>
			</template>
		</Sheet>

		<!-- ส่งอนุมัติ/ส่งลงนาม ตอนเอกสารยังไม่ระบุผู้อนุมัติ/ผู้ลงนาม: เลือกในหน้าต่างนี้แล้วส่งเลย ไม่ต้องกดแก้ไขก่อน -->
		<Sheet
			v-if="doc?.approval"
			:open="picking"
			:title="doc.approval.words.send"
			:subtitle="params.name"
			@close="picking = false"
		>
			<div class="ss-form">
				<ComboBox
					v-model="send_to"
					:label="doc.approval.words.who"
					:placeholder="`เลือก${doc.approval.words.who}`"
					:display_value="send_to_label"
					:remote_fn="search_approvers"
					@select="(o) => (send_to_label = o?.label || '')"
				/>
				<p class="ss-muted">ระบบบันทึกชื่อนี้ในเอกสาร และแจ้งเตือนผู้นี้ทันที (กระดิ่งในแอป)</p>
			</div>
			<template #footer>
				<button
					type="button"
					class="ss-btn ss-btn--primary ss-btn--block ss-btn--lg"
					:disabled="busy || !send_to"
					@click="send_picked"
				>
					<span v-if="busy" class="ss-spinner"></span>
					<template v-else><Icon name="send" :size="16" /> {{ doc.approval.words.send }}</template>
				</button>
			</template>
		</Sheet>

		<!-- ไม่อนุมัติ / ส่งกลับแก้ไข: ต้องมีเหตุผล (แจ้งผู้ส่ง) -->
		<Sheet
			v-if="doc?.approval"
			:open="rejecting"
			:title="doc.approval.words[reject_mode]"
			:subtitle="params.name"
			@close="rejecting = false"
		>
			<div class="ss-form">
				<label class="ss-field">
					<span class="ss-field-label">เหตุผล<em>*</em></span>
					<textarea v-model="reject_reason" class="ss-input" rows="3"></textarea>
				</label>
				<p class="ss-muted">
					{{
						reject_mode === "decline"
							? "ปิดเอกสารนี้ ผู้ส่งแก้ไขหรือส่งใหม่ไม่ได้ (เก็บไว้เป็นประวัติ ทำซ้ำเป็นใบใหม่ได้)"
							: "เอกสารกลับเป็นร่าง ผู้ส่งแก้ไขแล้วส่งใหม่ได้"
					}}
				</p>
			</div>
			<template #footer>
				<button
					type="button"
					class="ss-btn ss-btn--danger ss-btn--block ss-btn--lg"
					:disabled="busy || !reject_reason.trim()"
					@click="reject"
				>
					<span v-if="busy" class="ss-spinner"></span>
					<template v-else>{{ doc.approval.words[reject_mode] }}</template>
				</button>
			</template>
		</Sheet>

		<!-- ยกเลิกเอกสารที่อนุมัติ/ลงนามแล้ว (consbiz/doc_cancel.py) -->
		<Sheet v-if="doc?.can_cancel" :open="cancelling" :title="`ยกเลิก${config.label}`" :subtitle="params.name" form @close="cancelling = false">
			<label class="ss-field"><span class="ss-field-label">เหตุผล<em>*</em></span><textarea v-model="cancel_reason" class="ss-input" rows="3" placeholder="ผู้ส่งและผู้อนุมัติจะเห็นข้อความนี้"></textarea></label>
			<p class="ss-note">ยกเลิกแล้วกลับมาใช้ใบเดิมไม่ได้ ถ้าต้องใช้ต่อ กด "แก้ไขฉบับใหม่" แล้วส่งอนุมัติอีกครั้ง</p>
			<template #footer>
				<button type="button" class="ss-btn ss-btn--danger ss-btn--block ss-btn--lg" :disabled="busy || !cancel_reason.trim()" @click="cancel_doc">ยืนยันยกเลิก</button>
			</template>
		</Sheet>

		<!-- บันทึกการลงนามแทน (เมนู ⋯): ผู้ลงนามเซ็นบนกระดาษแล้ว เจ้าหน้าที่บันทึกให้ + ไฟล์สแกน/รูป (บังคับ) -->
		<Sheet
			v-if="doc?.approval?.can_record"
			:open="recording"
			title="ลงนามแทน"
			:subtitle="params.name"
			@close="recording = false"
		>
			<div class="ss-form">
			<p class="ss-muted">
				สำหรับเอกสารที่ผู้ลงนามเซ็นบนกระดาษแล้ว บันทึกในระบบแทน (ผู้ลงนามได้รับแจ้งเตือน และประวัติเอกสารระบุชื่อผู้บันทึก)
			</p>
			<div class="ss-form-row">
				<div class="ss-field">
					<span class="ss-field-label">ผู้ลงนาม<em>*</em></span>
					<SelectBox v-model="record.signer" label="ผู้ลงนาม" :options="signers" placeholder="เลือกผู้ลงนาม" />
				</div>
				<div class="ss-field">
					<span class="ss-field-label">วันที่ลงนาม<em>*</em></span>
					<DateInput v-model="record.date" label="วันที่ลงนาม" />
				</div>
			</div>
			<div class="ss-field">
				<span class="ss-field-label">ไฟล์เอกสารที่ลงนามแล้ว (สแกน/รูปถ่าย)<em>*</em></span>
				<label class="ss-btn ss-btn--soft ss-record-file">
					<Icon name="file" :size="16" />
					<span>{{ record.file ? record.file.name : "เลือกไฟล์" }}</span>
					<input type="file" accept="image/*,application/pdf" hidden @change="pick_proof" />
				</label>
			</div>
			<label class="ss-field">
				<span class="ss-field-label">หมายเหตุ</span>
				<textarea v-model="record.note" class="ss-input" rows="2"></textarea>
			</label>
			</div>
			<template #footer>
				<button
					type="button"
					class="ss-btn ss-btn--primary ss-btn--block ss-btn--lg"
					:disabled="busy || !record.signer || !record.date || !record.file"
					@click="save_record"
				>
					<span v-if="busy" class="ss-spinner"></span>
					<template v-else>บันทึกการลงนาม</template>
				</button>
			</template>
		</Sheet>

		<DeleteSheet
			:open="deleting"
			:label="config.label"
			:name="params.name"
			method="consbiz.site_docs.delete_doc"
			:args="{ kind: params.kind, name: params.name }"
			@close="deleting = false"
			@deleted="after_delete"
		/>

		<PaymentSheet
			v-if="doc?.can_pay"
			:open="paying"
			:kind="params.kind"
			:name="params.name"
			@close="paying = false"
			@done="after_pay"
		/>

		<DocPrint
			v-if="doc"
			ref="printer"
			:doctype="config.doctype"
			:name="params.name"
			:title="config.label"
			:format="doc.print_html?.format"
			:with_copies="!!doc.print_html?.copies"
			:fast_pdf="!!doc.print_html?.fast_pdf"
			:landscape="!!doc.print_html?.landscape"
			:no_letterhead="!!doc.print_html?.no_letterhead"
			:pdf_url="doc.pdf_url"
		/>
	</div>
</template>

<script setup>
import { computed, inject, onBeforeUnmount, reactive, ref, watch } from "vue";
import Icon from "../components/Icon.vue";
import FormHead from "../components/FormHead.vue";
import MiniSteps from "../components/MiniSteps.vue";
import { LABELS, can_duplicate, doc_menu, duplicate_doc, step_actions } from "../form_actions.js";
import TopBar from "../components/TopBar.vue";
import Skeleton from "../components/Skeleton.vue";
import Sheet from "../components/Sheet.vue";
import DocPrint from "./DocPrint.vue";
import DeleteSheet from "../components/DeleteSheet.vue";
import RichText from "../components/RichText.vue";
import DocActivity from "./DocActivity.vue";
import DocRelated from "./DocRelated.vue";
import PurchaseViewTab from "./PurchaseViewTab.vue";
import PurchaseDelivery from "./PurchaseDelivery.vue";
import PurchaseField from "./PurchaseField.vue";
import PurchaseTotals from "./PurchaseTotals.vue";
import { purchase_accounting, purchase_additional, purchase_header_fields, purchase_tabs, use_purchase_sticky } from "./purchase_view.js";
import PaymentSheet from "./PaymentSheet.vue";
import DocViewMobile from "../mobile/DocViewMobile.vue";
import DocSumBar from "../mobile/DocSumBar.vue";
import { lab_on } from "../mobile/lab.js";
import InlineEdit from "../components/InlineEdit.vue";
import SelectBox from "../components/SelectBox.vue";
import ComboBox from "../components/ComboBox.vue";
import DateInput from "../components/DateInput.vue";
import { use_shortcuts } from "../shortcuts.js";
import { DOC_KINDS, doc_kind, doc_list_view, doc_target, go_doc, in_app, open_doc } from "./kinds.js";
import {
	boot,
	call,
	celebrate,
	desk_url,
	go,
	html_text,
	money,
	num,
	post,
	replace_params,
	show_error,
	state,
	thai_date,
	toast,
	today,
	upload,
} from "../api.js";

const reload_summary = inject("reload_summary");
const params = { ...state.route.params, kind: doc_kind(state.route.params.kind) };
const list_view = doc_list_view(params.kind);
const form_target = doc_target(DOC_KINDS[params.kind] ? params.kind : "po", "form");
const config = DOC_KINDS[params.kind] || DOC_KINDS.po;
const sheet_view = !!config.sheet_view;
const view = state.route.view;
const mobile_view = computed(() => lab_on.value);

const doc = ref(null);
const { doc_stick, purchase_stuck } = use_purchase_sticky(sheet_view);
const busy = ref(false);
const confirm = ref(false);
const printer = ref(null);
const print = () => printer.value?.print();
const tab_content = computed(() => sheet_view && doc.value ? purchase_tabs(doc.value) : {});
const tabs = computed(() => [
	{ value: "main", label: sheet_view ? "รายละเอียด" : config.label },
	...Object.entries(tab_content.value).map(([value, tab]) => ({ value, label: tab.label })),
]);
const active_tab = computed(() => {
	const tab = state.route.params.tab;
	return sheet_view && Object.hasOwn(tab_content.value, tab) ? tab : "main";
});
function select_tab(tab) {
	if (!sheet_view || active_tab.value === tab) return;
	const params = { ...state.route.params };
	if (tab === "main") delete params.tab;
	else params.tab = tab;
	replace_params(view, params);
}

// แท็บเล็ต/จอใหญ่: ตารางรายการ + ช่องข้อมูลหลายคอลัมน์, มือถือ: การ์ด
const mq_wide = window.matchMedia("(min-width: 768px)");
const wide = ref(mq_wide.matches);
const on_media = () => (wide.value = mq_wide.matches);
mq_wide.addEventListener("change", on_media);
onBeforeUnmount(() => mq_wide.removeEventListener("change", on_media));

const is_mr = params.kind === "mr";
const detail_title = config.section === "buy" ? "รายละเอียดการจัดซื้อ" : "รายละเอียดการขาย";
const items_title = is_mr ? "รายการสินค้า/วัสดุ" : "รายการ";
// รายละเอียดที่ต่างจากชื่อรายการ (ERPNext ตั้ง description = ชื่อรายการเป็นค่าเริ่มต้น)
const has_desc = (it) => {
	const text = html_text(it.description);
	return !!text && text !== it.item_name;
};
const due_word = config.section === "buy" ? "จ่าย" : "รับ";
const overdue = computed(
	() =>
		doc.value?.docstatus === 1 &&
		doc.value.due &&
		new Date(doc.value.due) < new Date(new Date().toDateString()) &&
		(doc.value.totals.outstanding_amount > 0 || doc.value.status_tone === "amber")
);
const related = computed(() =>
	doc.value
		? [
				...doc.value.before.map((x) => ({ ...x, dir: "before" })),
				...doc.value.after.map((x) => ({ ...x, dir: "after" })),
		  ]
		: []
);
const has_item_date = computed(
	() => !!item_date_field.value || doc.value?.items.some((it) => it.schedule_date || it.delivery_date)
);

// ---------------------------------------------------------------- แก้ไขหลังส่ง (ช่อง Allow on Submit, site_docs.AFTER_SUBMIT)
const activity = ref(null);
const after = computed(() => doc.value?.after_submit || null);
const edit = computed(() => Object.fromEntries((after.value?.fields || []).map((f) => [f.fieldname, f])));
const due_field = computed(() => after.value?.due_field);
const remarks_field = computed(() => after.value?.remarks_field);
// ช่องที่ไม่มีที่แสดงในหน้าดู: ต่อท้ายช่องข้อมูล
const extra_fields = computed(() => (after.value?.fields || []).filter(
	(f) =>
		![due_field.value, remarks_field.value].includes(f.fieldname) &&
		!(f.fieldname === "title" && !config.party)
));
// เอกสารขายบนมือถือแบบใหม่: ช่องที่แก้หลังส่งได้ + เลขที่ใบสั่งซื้อลูกค้าของร่าง
const sale_fields = computed(() => [
	...(doc.value?.po_no && !edit.value.po_no ? [{ fieldname: "po_no", label: "เลขที่ใบสั่งซื้อลูกค้า", value: doc.value.po_no }] : []),
	...extra_fields.value.map(({ fieldname, label, value, fieldtype }) => ({ fieldname, label, value, fieldtype })),
]);
const purchase = computed(() => doc.value?.purchase_view || {});
// หน้าดู: ช่องที่ว่างและแก้ไม่ได้ไม่ต้องแสดง
const has_value = (f) => (f.value != null && f.value !== "") || !!edit.value[f.fieldname];
const purchasing_fields = computed(() => purchase_header_fields(purchase.value).filter(has_value));
const accounting_fields = computed(() => {
	const fields = purchase_accounting(purchase.value).filter(has_value);
	// เหลือแต่ภาษี 0.00 = ไม่มีข้อมูลบัญชี
	return !is_mr && fields.length === 1 && !Number(purchase.value.vat_amount) && !purchase.value.tax_label ? [] : fields;
});
const additional_fields = computed(() => purchase_additional(purchase.value).filter(has_value));
const show_more = ref(state.route.params.tab === "more");
const item_date_field = computed(
	() => (after.value?.items || []).find((f) => ["schedule_date", "delivery_date"].includes(f)) || null
);
const item_date_head = computed(() =>
	["po", "so"].includes(params.kind) ? (params.kind === "so" ? "กำหนดส่งมอบ" : "กำหนดส่ง") : "วันที่ต้องการ"
);
const item_date_label = computed(() => (params.kind === "po" || item_date_field.value === "delivery_date" ? "กำหนดส่ง" : "ต้องการ"));

async function save_after(values, items, apply) {
	try {
		doc.value = await post("consbiz.site_docs.save_after_submit", {
			kind: params.kind,
			name: params.name,
			values,
			items,
			apply_items: apply ? 1 : 0,
			modified: after.value?.modified,
		});
		toast("บันทึกแล้ว", "success");
		activity.value?.reload();
	} catch (error) {
		show_error(error);
		throw error;
	}
}
const save_field = (field, value, apply) => save_after({ [field]: value }, null, apply);
const save_item = (it, value) => save_after({}, [{ name: it.name, [item_date_field.value]: value }]);
// ---------------------------------------------------------------- sidebar ขวา
const SIDE_KEY = sheet_view ? "consbiz.doc.sheet_rail" : "consbiz.site.doc_side";
const mq_xl = window.matchMedia(sheet_view ? "(min-width: 1280px)" : "(min-width: 1480px)");
const xl = ref(mq_xl.matches);
let saved_side = (() => {
	try {
		return localStorage.getItem(SIDE_KEY);
	} catch {
		return null;
	}
})();
// จอใหญ่: ค่าเริ่มต้นเปิด (จำในเครื่อง) จอเล็ก: ปิดจนกดปุ่ม
const side_open = ref(xl.value && saved_side !== "closed");
const activity_count = ref(null);
const hidden_rail = ref(null);
const docked_rail = ref(null);
const sheet_rail = ref(null);
const mobile_rail = ref(null);
const rail_target = computed(() => mobile_rail.value || (xl.value ? docked_rail.value : sheet_rail.value) || hidden_rail.value);
const rail_label = computed(() => {
	const count = activity_count.value;
	return !side_open.value && count !== null ? `ข้อมูลเพิ่มเติม (${count} ไฟล์แนบและความเห็น)` : "ข้อมูลเพิ่มเติม";
});
function toggle_side() {
	side_open.value = !side_open.value;
	if (xl.value) {
		const preference = side_open.value ? "open" : "closed";
		if (sheet_view) saved_side = preference;
		try {
			localStorage.setItem(SIDE_KEY, preference);
		} catch {
			/* เก็บไม่ได้: ใช้ค่าเริ่มต้น */
		}
	}
}
const on_xl = () => {
	xl.value = mq_xl.matches;
	side_open.value = xl.value && saved_side !== "closed";
};
mq_xl.addEventListener("change", on_xl);
if (sheet_view) {
	watch(wide, () => {
		if (!xl.value) side_open.value = false;
	}, { flush: "sync" });
}
const on_key = (e) => e.key === "Escape" && !xl.value && (side_open.value = false);
if (!sheet_view) {
	window.addEventListener("keydown", on_key);
	watch(
		() => side_open.value && xl.value,
		(push) => {
			if (push) document.documentElement.dataset.rside = "open";
			else delete document.documentElement.dataset.rside;
		},
		{ immediate: true }
	);
}
onBeforeUnmount(() => {
	mq_xl.removeEventListener("change", on_xl);
	if (!sheet_view) {
		window.removeEventListener("keydown", on_key);
		delete document.documentElement.dataset.rside;
	}
});

// เอกสารถัดไปสร้างได้เฉพาะชนิดที่แอปนี้ดูแล (หน้างานขอซื้อได้ สั่งซื้อทำที่แอปออฟฟิศ)
const next_kind = computed(() =>
	doc.value?.next_kind && in_app(doc.value.next_kind) ? doc.value.next_kind : null
);

// หัวฟอร์ม: ร่าง → ยืนยัน → สร้างเอกสารถัดไป (ขอซื้อ → สั่งซื้อ → แจ้งหนี้, เสนอราคา → สั่งขาย → แจ้งหนี้) / รับ-จ่ายชำระ
const actions = computed(() => {
	const d = doc.value;
	if (!d) return [];
	const form = (args) => go_doc(params.kind, "form", args);
	const ap = d.approval;
	return step_actions({
		stage: ap?.pending ? "pending" : ["draft", "done", "cancelled"][d.docstatus],
		// ยกเลิก / ฉบับแก้ไข (consbiz/doc_cancel.py)
		cancel: d.can_cancel && open_cancel,
		amend: d.can_amend && amend,
		submit: d.can_submit && { label: submit_word.value, run: () => (confirm.value = true) },
		// ขั้นอนุมัติ/ลงนาม (ใบขอซื้อ/สั่งซื้อ/แจ้งหนี้ซื้อ)
		send: ap?.can_send && { label: ap.words.send, icon: "send", run: start_send },
		withdraw: ap?.can_withdraw && { label: LABELS.withdraw, run: () => approval_step("withdraw") },
		// ส่งกลับแก้ไข = ปุ่มรอง (ไม่ปิดเอกสาร) ไม่อนุมัติ (ปิดเลย) = ปุ่มแดง
		reject: ap?.can_reject && { label: ap.words.reject, tone: "soft", run: () => open_reject("reject") },
		decline: ap?.can_decline && { label: ap.words.decline, run: () => open_reject("decline") },
		next: [
			d.can_pay && {
				label: params.kind === "si" ? "รับชำระ" : "จ่ายชำระ",
				icon: params.kind === "si" ? "receive" : "send",
				run: () => (paying.value = true),
			},
			next_kind.value && {
				label: `สร้าง${DOC_KINDS[next_kind.value].label}`,
				icon: "plus",
				run: () =>
					go_doc(next_kind.value, "form", { name: "new", source: params.name }),
			},
			can_receive.value && {
				key: "receive",
				label: "รับของ",
				icon: "truck",
				tone: next_kind.value ? "soft" : "primary",
				run: () => go("receive-form", { doctype: config.doctype, name: params.name, project: d.project }),
			},
		],
		extra: [
			d.amended_to && { key: "amended", label: "เปิดฉบับแก้ไข", icon: "copy", run: () => go_doc(params.kind, "doc", { name: d.amended_to }) },
			// ลงนามแทน (ตกลง 2026-11-19): ผู้ที่ไม่ใช่ผู้ลงนามที่ระบุ ใช้กับเอกสารที่ลงนามบนกระดาษแล้ว
			ap?.can_record && { key: "record", label: "ลงนามแทน", icon: "pen", run: open_record },
			d.can_edit && {
				key: "edit",
				label: "แก้ไข",
				icon: "pen",
				tone: d.can_submit || ap?.can_send ? "soft" : "primary",
				run: () => form({ name: params.name }),
			},
		],
	});
});
const make_menu = (items = []) => {
	const d = doc.value;
	if (!d) return [];
	return doc_menu({
		items,
		duplicate:
			can_duplicate(config.doctype) &&
			(() => duplicate_doc(config.doctype, params.name, form_target.view, { kind: form_target.kind })),
		refresh: load,
		desk: boot.desk !== false ? [config.doctype, params.name] : null,
		remove: d.can_delete && (() => (deleting.value = true)),
	});
};
const menu = computed(() => make_menu());

// ---------------------------------------------------------------- มือถือแบบใหม่ (shared/mobile/DocViewMobile.vue)
const to_receive = computed(
	() => params.kind === "po" && doc.value?.docstatus === 1 && ["To Receive and Bill", "To Receive"].includes(doc.value.status)
);
// รับของต้องรู้โครงการของใบ (ของเข้าคลังโครงการนั้น) ใบที่ไม่ระบุโครงการรับจากหมวดสโตร์
const can_receive = computed(
	() => mobile_view.value && to_receive.value && !!doc.value.project && !!boot.can?.receive && boot.sections.includes("store")
);
// แถบล่างแถวเดียว: ⋯ + ปุ่มรอง 1 + ปุ่มหลัก 1 ที่เหลือ (และพิมพ์ ถ้าไม่มีที่) อยู่ใน ⋯
const SECOND = ["send", "reject", "receive", "withdraw", "decline", "edit", "record"];
const rank = (a) => (SECOND.indexOf(a.key) + 1 || 99);
const mobile_bar = computed(() => {
	const all = actions.value;
	const main = all.find((a) => a.tone === "primary");
	const rest = all.filter((a) => a !== main).sort((a, b) => rank(a) - rank(b));
	const print_action = { key: "print", label: "พิมพ์", icon: "printer", tone: main || rest.length ? "soft" : "primary", onClick: print };
	const second = rest.shift();
	const room = !main || !second;
	return {
		actions: [room && print_action, second, main].filter(Boolean),
		menu: make_menu([
			...rest.map((a) => ({ key: a.key, label: a.label, icon: a.icon, run: a.onClick, danger: a.tone === "danger" })),
			!room && { key: "print", label: "พิมพ์", icon: "printer", run: print },
			{ key: "export", label: "ดาวน์โหลดรายการ", icon: "download", run: export_items },
		]),
	};
});

// รับ/จ่ายชำระ: หน้ารายการของหมวดบัญชี (เปิดรายการที่สร้างในแอปถ้าเข้าหมวดบัญชีได้)
const PAYMENT_LIST = { si: "acc-receipts", pi: "acc-payments" };
const paying = ref(false);
const payment_list = (kind = params.kind) =>
	boot.sections?.includes("accounting") && boot.accounting?.[PAYMENT_LIST[kind]] ? PAYMENT_LIST[kind] : null;
async function after_pay(result) {
	paying.value = false;
	reload_summary();
	const list = payment_list();
	if (list) go("acc-payment", { kind: list, name: result.name });
	else await load();
}

const deleting = ref(false);
function after_delete() {
	reload_summary();
	go(list_view, {}, { replace: true });
}

const LINK_LABELS = {
	"Material Request": "ใบขอซื้อ",
	"Purchase Order": "ใบสั่งซื้อ",
	"Purchase Receipt": "ใบรับของ",
	"Purchase Invoice": "ใบแจ้งหนี้ซื้อ",
	Quotation: "ใบเสนอราคา",
	"Sales Order": "ใบสั่งขาย",
	"Delivery Note": "ใบส่งของ",
	"Sales Invoice": "ใบแจ้งหนี้ขาย",
	"Payment Entry": "รับ/จ่ายเงิน",
};
const link_label = (doctype) => LINK_LABELS[doctype] || doctype;

// ปริมาณที่ดำเนินการแล้วของแต่ละรายการ
// ช่องปริมาณที่เกี่ยวกับเอกสารแต่ละชนิด (แถวของ SO มี ordered_qty ของการผลิต ไม่ใช่การสั่งซื้อ)
const ITEM_PROGRESS = {
	mr: [
		["ordered_qty", "สั่งแล้ว"],
		["received_qty", "รับแล้ว"],
	],
	po: [["received_qty", "รับแล้ว"]],
	so: [["delivered_qty", "ส่งมอบแล้ว"]],
};
function item_progress(it) {
	const pairs = ITEM_PROGRESS[params.kind] || [];
	if (doc.value.docstatus !== 1) return "";
	return pairs
		.filter(([field]) => it[field] !== undefined && it[field] !== null)
		.map(([field, label]) => `${label} ${num(it[field])}/${num(it.qty)}`)
		.join(" · ");
}

// เอกสารจัดซื้อ/ขาย: ชนิดที่แอปนี้ดูแลเปิดในแอป ชนิดอื่นไปแอปที่ดูแล (open_doc) ที่เหลือ (ใบรับของ, ใบส่งของ, รับ/จ่ายเงิน) เปิดในระบบเต็ม
function open_link(l) {
	if (l.kind) open_doc(l.kind, l.name);
	else if (l.doctype === "Payment Entry" && payment_list()) go("acc-payment", { kind: payment_list(), name: l.name });
	else window.location.href = desk_url(l.doctype, l.name);
}

// ส่งออกรายการเป็นไฟล์ที่เปิดใน Excel ได้ (CSV UTF-8 มี BOM ให้ภาษาไทยไม่เพี้ยน)
function export_items() {
	const d = doc.value;
	const head = ["#", "รหัส", "รายการ", "จำนวน", "หน่วย", "หน่วยละ", "เป็นเงิน"];
	if (has_item_date.value) head.push(item_date_head.value);
	const rows = d.items.map((it, i) => {
		const r = [i + 1, it.item_code, it.item_name || "", it.qty, it.uom, it.rate, it.amount];
		if (has_item_date.value)
			r.push(it[item_date_field.value] || it.schedule_date || it.delivery_date || "");
		return r;
	});
	const cell = (v) => {
		const t = v == null ? "" : String(v);
		return /[",\n]/.test(t) ? `"${t.replace(/"/g, '""')}"` : t;
	};
	const csv = "﻿" + [head, ...rows].map((r) => r.map(cell).join(",")).join("\r\n");
	const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
	const a = document.createElement("a");
	a.href = url;
	a.download = `${params.name}.csv`;
	a.click();
	setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function load() {
	try {
		doc.value = await call("consbiz.site_docs.get_doc", { kind: params.kind, name: params.name });
	} catch (error) {
		show_error(error);
	}
}

async function mark_sent() {
	busy.value = true;
	try {
		await post("consbiz.subcontract.mark_po_sent", { name: params.name });
		toast("บันทึกว่าส่งผู้รับเหมาแล้ว", "success");
		reload_summary();
		await load();
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}

// ---------------------------------------------------------------- อนุมัติ/ลงนาม (consbiz/doc_approval.py)
const submit_word = computed(() => doc.value?.approval?.words.do || LABELS.confirm);
const signer_name = computed(() => {
	const ap = doc.value?.approval;
	if (ap?.signed_by_name && doc.value.docstatus === 1) return ap.signed_by_name;
	return ap?.approver_name || (is_mr ? doc.value?.approve_by : null);
});
const approval_summary = computed(() => {
	const ap = doc.value?.approval;
	if (ap && signer_name.value) return `${ap.words.who} ${signer_name.value}`;
	if (ap?.status === "Approved") return null;
	return "ยังไม่มีบันทึกการอนุมัติ/ลงนาม";
});
const when = (v) => (v ? thai_date(String(v).slice(0, 10), { year: 'full' }) : "");
const approval_banner = computed(() => {
	const d = doc.value;
	const ap = d?.approval;
	if (d?.docstatus === 2)
		return { tone: "rose", icon: "ban", title: "ยกเลิกแล้ว", text: [d.cancel_reason, d.amended_to && `ใช้ฉบับแก้ไข ${d.amended_to} แทน`].filter(Boolean).join(" · ") };
	if (!ap) return null;
	if (ap.pending)
		return {
			tone: "amber",
			icon: "clock",
			title: ap.words.pending,
			text: `ส่งโดย ${ap.sent_by_name || "-"} ${when(ap.sent_on)} · ระหว่างรอแก้ไขไม่ได้ (ผู้ส่งดึงกลับได้)`,
		};
	if (d.docstatus === 0 && ap.status === "Declined")
		return {
			tone: "rose",
			icon: "ban",
			title: `${ap.words.decline} (ปิดแล้ว)`,
			text: `${ap.review_note || ""} · แก้ไข/ส่งใหม่ไม่ได้ ทำซ้ำเป็นใบใหม่ได้ (เมนู ⋯)`,
		};
	if (d.docstatus === 0 && ap.status === "Rejected")
		return { tone: "rose", icon: "alert", title: ap.words.reject, text: ap.review_note || "" };
	if (d.docstatus === 0 && d.amended_from)
		return { tone: "blue", icon: "copy", title: "ฉบับแก้ไข", text: `แทน ${d.amended_from} ที่ยกเลิกไป · ต้อง${ap.words.send}ใหม่` };
	if (d.docstatus === 1 && ap.signed_by_name)
		return {
			tone: "green",
			icon: "check",
			title: `${ap.words.done}โดย ${ap.signed_by_name}`,
			text:
				when(ap.signed_on) +
				(ap.proxy_name ? ` · บันทึกการลงนามแทนโดย ${ap.proxy_name}` : "") +
				(ap.sent_by_name ? ` · ส่งโดย ${ap.sent_by_name}` : ""),
		};
	return null;
});

const APPROVAL_DONE = {
	send: "ส่งแล้ว",
	withdraw: "ดึงเอกสารกลับแล้ว",
	reject: "ส่งกลับแล้ว",
	decline: "ไม่อนุมัติแล้ว",
};
async function approval_step(step, args = {}, done = null) {
	busy.value = true;
	try {
		doc.value = await post(`consbiz.doc_approval.${step}`, { kind: params.kind, name: params.name, ...args });
		toast(done || APPROVAL_DONE[step] || "บันทึกแล้ว", "success");
		reload_summary();
		activity.value?.reload();
		return true;
	} catch (error) {
		show_error(error);
		return false;
	} finally {
		busy.value = false;
	}
}

// ส่ง: ระบุผู้อนุมัติ/ผู้ลงนามแล้ว = ส่งเลย ยังไม่ระบุ = หน้าต่างเลือกชื่อ (send รับ approver แล้วบันทึกลงเอกสาร)
const picking = ref(false);
const send_to = ref(null);
const send_to_label = ref("");
const search_approvers = (txt) => call("consbiz.doc_approval.search_approvers", { kind: params.kind, txt });
async function start_send() {
	const ap = doc.value?.approval;
	if (ap?.approver) {
		await approval_step("send", {}, `${ap.words.send}ถึง ${ap.approver_name || ap.approver} แล้ว`);
		return;
	}
	send_to.value = null;
	send_to_label.value = "";
	picking.value = true;
}
async function send_picked() {
	const w = doc.value.approval.words;
	const done = `${w.send}ถึง ${send_to_label.value || send_to.value} แล้ว`;
	if (await approval_step("send", { approver: send_to.value }, done)) picking.value = false;
}

const rejecting = ref(false);
const reject_reason = ref("");
// reject = ส่งกลับแก้ไข (กลับเป็นร่าง) / decline = ไม่อนุมัติ (ปิดเลย)
const reject_mode = ref("reject");
function open_reject(mode) {
	reject_mode.value = mode;
	rejecting.value = true;
}
async function reject() {
	if (await approval_step(reject_mode.value, { reason: reject_reason.value })) {
		rejecting.value = false;
		reject_reason.value = "";
	}
}

const cancelling = ref(false);
const cancel_reason = ref("");
function open_cancel() {
	cancel_reason.value = "";
	cancelling.value = true;
}
async function cancel_doc() {
	busy.value = true;
	try {
		doc.value = await post("consbiz.doc_cancel.cancel", { kind: params.kind, name: params.name, reason: cancel_reason.value });
		cancelling.value = false;
		toast("ยกเลิกแล้ว", "success");
		reload_summary();
		activity.value?.reload();
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}
// ร่างฉบับแก้ไข (Amended) เปิดฟอร์มให้แก้ต่อทันที
async function amend() {
	busy.value = true;
	try {
		const { name } = await post("consbiz.doc_cancel.amend", { kind: params.kind, name: params.name });
		toast(`สร้างร่าง ${name} แล้ว`, "success");
		reload_summary();
		go_doc(params.kind, "form", { name });
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}

const recording = ref(false);
const signers = ref([]);
const record = ref({ signer: null, date: null, file: null, note: "" });
async function open_record() {
	record.value = { signer: null, date: today(), file: null, note: "" };
	recording.value = true;
	try {
		const result = await call("consbiz.doc_approval.get_signers", { kind: params.kind, name: params.name });
		signers.value = result.options;
		record.value.signer ??= result.default;
	} catch (error) {
		show_error(error);
	}
}
function pick_proof(e) {
	record.value.file = e.target.files?.[0] || null;
	e.target.value = "";
}
async function save_record() {
	busy.value = true;
	try {
		const file = await upload(record.value.file, { doctype: config.doctype, docname: params.name });
		doc.value = await post("consbiz.doc_approval.record_signing", {
			kind: params.kind,
			name: params.name,
			signer: record.value.signer,
			signed_on: record.value.date,
			proof: file.file_url,
			note: record.value.note,
		});
		recording.value = false;
		await celebrate("บันทึกการลงนามแล้ว", params.name);
		reload_summary();
		activity.value?.reload();
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}

async function submit() {
	busy.value = true;
	try {
		// ขั้นอนุมัติ/ลงนาม: doc_approval.approve (แจ้งผู้ส่ง) อื่นๆ = submit_doc ตามเดิม
		if (doc.value?.approval) await post("consbiz.doc_approval.approve", { kind: params.kind, name: params.name });
		else await post("consbiz.site_docs.submit_doc", { kind: params.kind, name: params.name });
		confirm.value = false;
		await celebrate(`${submit_word.value}${config.label}แล้ว`, params.name);
		reload_summary();
		await load();
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}

const mobile = reactive({
	kind: params.kind,
	is_mr,
	doc,
	busy,
	overdue,
	edit,
	due_field,
	party_label: config.party,
	// ชื่อเดียวกับช่องในฟอร์ม
	due_label: ["mr", "po"].includes(params.kind) ? "วันที่ต้องการ" : config.due || "ครบกำหนด",
	due_word,
	detail_title,
	detail_icon: config.section === "buy" ? "cart" : "briefcase",
	remarks_field,
	item_date_field,
	item_date_label,
	save_field,
	save_item,
	has_cost_center: computed(() => Object.hasOwn(purchase.value, "cost_center")),
	cost_center: computed(() => purchase.value.cost_center),
	signer_name,
	fields: computed(() => (config.section === "buy" ? purchase_header_fields(purchase.value) : sale_fields.value)),
	accounting: accounting_fields,
	more_fields: additional_fields,
	tab_content,
	approval_banner,
	submit_word,
	to_receive,
	mark_sent,
	open_link,
	activity_count,
});

load();

// คีย์ลัด (แอปออฟฟิศ): e แก้ไขร่าง, p PDF, i แผงข้อมูลเอกสาร
use_shortcuts({
	e: () => doc.value?.can_edit && go_doc(params.kind, "form", { name: params.name }),
	p: () => print(),
	i: () => doc.value && toggle_side(),
});
</script>

<style scoped>
.ss-purchase-view .ss-doc-frame {
	display: grid;
	grid-template-columns: minmax(0, 1fr);
	grid-template-rows: auto 1fr;
	width: 100%;
}
/* สองคอลัมน์เสมอเมื่อมีแผงติดข้าง: ปิด = 0px เปิด = 300px (กริดเปลี่ยนจำนวนแทร็กไม่ animate) */
.ss-purchase-view .ss-doc-frame.has-dock {
	grid-template-columns: minmax(0, 1fr) 0px;
	column-gap: 0;
	transition: grid-template-columns 0.3s var(--ss-ease), column-gap 0.3s var(--ss-ease);
}
.ss-purchase-view .ss-doc-frame.has-dock.has-rail {
	grid-template-columns: minmax(0, 1fr) 300px;
	column-gap: 12px;
}
.ss-purchase-rail {
	min-width: 0;
	/* clip ไม่ใช่ hidden: hidden ทำให้แผงเป็น scroll container แล้ว sticky ของเนื้อหาในแผงใช้ไม่ได้ */
	overflow: clip;
	border-inline-start: 1px solid var(--ss-work-line, var(--ss-border));
	opacity: 0;
	transition: opacity 0.2s var(--ss-ease);
}
.has-rail > .ss-purchase-rail {
	opacity: 1;
	transition-delay: 0.08s;
}
.ss-purchase-rail-scroll {
	/* กว้างคงที่ ไม่ให้เนื้อหาในแผงจัดบรรทัดใหม่ระหว่างกาง */
	width: 299px;
	position: sticky;
	top: calc(var(--ss-head-h) + 60px);
	max-height: calc(100dvh - var(--ss-head-h) - 72px);
	overflow-y: auto;
	/* ซ่อน scrollbar: ไม่ให้มีแถบ 2 เส้นคู่กับ scrollbar ของหน้า (ยังเลื่อนด้วยล้อ/นิ้วได้) */
	scrollbar-width: none;
}
.ss-purchase-activity { gap: 0; }
.ss-purchase-activity :deep(.ss-act-block) {
	padding: 14px 16px;
	border-radius: 0;
	background: transparent;
	box-shadow: none;
}
.ss-purchase-activity :deep(.ss-act-block + .ss-act-block) {
	border-top: 1px solid var(--ss-work-line, var(--ss-border));
}
.ss-purchase-approval {
	align-items: flex-start;
	margin: 0;
	padding: 8px;
}
.ss-purchase-approval .ss-icon { flex: none; }
.ss-doc-rail-toggle {
	position: relative;
}
.ss-doc-rail-toggle.is-on {
	background: var(--ss-brand-soft);
	color: var(--ss-brand);
}
.ss-doc-rail-badge {
	position: absolute;
	right: -3px;
	top: -3px;
	min-width: 15px;
	padding: 0 3px;
	border-radius: var(--ss-radius-badge);
	/* จำนวนความเคลื่อนไหว = ข้อมูล ไม่ใช่คำเตือน: สีหลัก ไม่ใช้ทอง (DESIGN.md กฎข้อ 1) */
	background: var(--ss-brand-fill);
	color: var(--ss-on-brand);
	font-size: var(--ss-fs-sm);
	font-variant-numeric: tabular-nums;
	line-height: 15px;
}
@media (max-width: 767px) {
	.ss-doc-rail-toggle { margin-inline: 4px 8px; }
}
</style>
