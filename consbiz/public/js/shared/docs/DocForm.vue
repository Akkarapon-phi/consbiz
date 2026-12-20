<!-- สร้าง/แก้ไขร่างเอกสารจัดซื้อ/ขาย (ชุดเดียวทั้ง 6 ชนิด) ข้อมูล/บันทึกผ่าน site_docs.get_form / preview_doc / save_doc
     ยอดเงินและภาษีคำนวณที่ server (ERPNext) ทุกครั้งที่แก้ (หน่วงเล็กน้อย) ฟอร์มใหม่เก็บร่างใน localStorage -->
<template>
	<div :class="{ 'ss-purchase-page': sheet_view }">
		<TopBar :title="title" :subtitle="subtitle" :back_to="back_view" :back_params="back_params">
			<template #status>
				<span v-if="form" class="ss-tag">{{ is_new ? "ใหม่" : "ร่าง" }}</span>
			</template>
		</TopBar>

		<div class="ss-content ss-docform" :class="{ 'ss-purchase-content': sheet_view }">
			<!-- แท็บ (ติดบนจอ) + การ์ดเนื้อหาเป็นชิ้นเดียวกัน (ตกลง 2026-11-18) -->
			<div class="ss-doc-frame">
			<!-- ติดบนจอ: กล่องเหลี่ยมพื้นหน้ารองแถวแท็บ มุมโค้งจึงไม่เห็นเนื้อหาที่เลื่อนผ่าน -->
			<div v-if="form" ref="doc_stick" class="ss-doc-stick" :class="{ 'is-stuck': purchase_stuck }">
				<FormHead
					v-if="form"
					model-value="main"
					:tabs="[{ value: 'main', label: sheet_view ? 'รายละเอียด' : config.label }]"
					:actions="form_actions"
					:menu="form_menu"
					:on-print="form.pdf_url ? print : undefined"
					:busy="saving"
				/>
			</div>
			<Skeleton v-if="!form" :rows="3" />
			<div v-else class="ss-doc-sheet" :class="{ 'ss-purchase-paper ss-po-layout': sheet_view }">
			<header v-if="sheet_view" class="ss-purchase-head">
				<MiniSteps :steps="form.steps" show-progress />
			</header>
			<MiniSteps v-else :steps="form.steps" />
			<div class="ss-docform-body" :class="{ 'has-insight': xl }">
				<div class="ss-docform-main">
					<div v-if="from_plan" class="ss-banner tone-blue">
						<Icon name="info" :size="22" />
						<div>
							<div class="ss-banner-title">รายการจากแผนวัสดุ</div>
							<div class="ss-banner-text">
								ดึงเฉพาะส่วนที่ยังขาดมาให้แล้ว ยังไม่บันทึก ตรวจ แก้ไข แล้วกดบันทึกเอง
							</div>
						</div>
					</div>
					<div v-if="form.source" class="ss-banner tone-blue">
						<Icon name="info" :size="22" />
						<div>
							<div class="ss-banner-title">สร้างจาก {{ source_label }} {{ form.source }}</div>
							<div class="ss-banner-text">
								ดึงรายการที่ยังค้างมาให้แล้ว ลบหรือแก้จำนวนได้ เอกสารจะอ้างถึงต้นทางให้เอง
							</div>
						</div>
					</div>

					<!-- หัวเอกสารแบบการ์ด (ตกลง 2026-11-18) ช่องเดียวกับหน้าดู แต่ช่องที่แก้ได้เป็นช่องกรอก (เลขที่/สถานะอยู่แถบบน) -->
					<div class="ss-doc-cards">
						<section class="ss-doc-card">
							<h2 class="ss-doc-card-title"><Icon name="file" :size="18" /> ข้อมูลเอกสาร</h2>
							<div class="ss-doc-fields is-edit">
								<ComboBox
									v-if="party_field"
									v-model="form[party_field]"
									class="is-wide"
									:label="config.party"
									:display_value="form.party_label"
									:remote_fn="search_parties"
									required
									:error="show_errors && !form[party_field] ? `เลือก${config.party}` : undefined"
									@select="(o) => (form.party_label = o?.label || '')"
								/>
								<label v-if="form.fields.includes('title')" class="ss-field is-wide">
									<span class="ss-field-label">เรื่อง</span>
									<input
										v-model="form.title"
										class="ss-input"
										placeholder="เช่น ขอซื้อวัสดุงานโครงสร้าง ชั้น 2"
									/>
								</label>
								<template v-for="f in doc_fields" :key="f.field">
									<div v-if="f.type === 'date'" class="ss-field">
										<span class="ss-field-label">{{ f.label === "วันที่" ? "วันที่เอกสาร" : f.label }}<em v-if="f.required">*</em></span>
										<DateInput
											v-model="form[f.field]"
											:label="sheet_view && f.label === 'วันที่' ? 'วันที่เอกสาร' : f.label"
											:clearable="!f.required"
											:invalid="!!field_error(f)"
											@change="(v) => f.rows && fill_rows(f.rows, v)"
										/>
										<small v-if="field_error(f)" class="ss-field-error">{{ field_error(f) }}</small>
									</div>
									<label v-else class="ss-field">
										<span class="ss-field-label">{{ f.label }}<em v-if="f.required">*</em></span>
										<input v-model="form[f.field]" class="ss-input" :placeholder="f.placeholder" :aria-invalid="!!field_error(f)" />
										<small v-if="field_error(f)" class="ss-field-error">{{ field_error(f) }}</small>
									</label>
								</template>
								<!-- ออฟฟิศ: บริษัทของเอกสารใหม่ (มีหลายบริษัท) และโครงการเลือกในฟอร์ม -->
								<div v-if="company_choice" class="ss-field">
									<span class="ss-field-label">บริษัท<em>*</em></span>
									<SelectBox
										:model-value="form.company"
										label="บริษัท"
										:options="company_options"
										@update:model-value="change_company"
									/>
								</div>
								<div v-else-if="sheet_view" class="ss-field">
									<span class="ss-field-label">บริษัท</span>
									<span class="ss-doc-person">{{ form.company }}</span>
								</div>
								<ComboBox
									v-if="editable_project"
									v-model="form.project"
									class="is-wide"
									label="โครงการ"
									placeholder="ไม่ระบุโครงการ"
									:display_value="form.project_name"
									:remote_fn="search_projects"
									clearable
									@select="(o) => (form.project_name = o?.label || '')"
								/>
								<div v-else class="ss-field is-wide">
									<span class="ss-field-label">โครงการ</span>
									<span :class="[sheet_view ? 'ss-doc-person' : 'ss-doc-value', { 'is-empty': !form.project }]" :title="form.project_name"
										><template v-if="form.project"
											>{{ form.project_name || form.project }} <small>({{ form.project }})</small></template
										><template v-else>–</template></span
									>
								</div>
								<ComboBox
									v-if="has_cost_center"
									:model-value="form.cost_center || form.default_cost_center"
									label="ศูนย์ต้นทุน"
									:remote_fn="search_cost_centers"
									:clearable="!!form.cost_center"
									@update:model-value="form.cost_center = $event"
								/>
								<div v-if="sheet_view" class="ss-field">
									<span class="ss-field-label">ผู้จัดทำ</span>
									<span class="ss-doc-person"><Icon name="user" :size="15" />{{ form.owner_name }}</span>
								</div>
							</div>
						</section>
						<section class="ss-doc-card">
							<h2 class="ss-doc-card-title">
								<Icon :name="config.section === 'buy' ? 'cart' : 'briefcase'" :size="18" />
								{{ config.section === "buy" ? "รายละเอียดการจัดซื้อ" : "รายละเอียดการขาย" }}
							</h2>
							<div class="ss-doc-fields is-edit">
								<div v-if="form.fields.includes('material_request_type')" class="ss-field is-wide">
									<span class="ss-field-label">วัตถุประสงค์<em>*</em></span>
									<SelectBox v-model="form.material_request_type" label="วัตถุประสงค์" :options="PURPOSES" />
								</div>
								<div v-for="f in detail_fields" :key="f.field" class="ss-field">
									<span class="ss-field-label">{{ f.label }}<em v-if="f.required">*</em></span>
									<DateInput
										v-model="form[f.field]"
										:label="f.label"
										:clearable="!f.required"
										:invalid="!!field_error(f)"
										@change="(v) => f.rows && fill_rows(f.rows, v)"
									/>
								</div>
								<ComboBox
									v-if="form.fields.includes('payment_terms_template')"
									v-model="form.payment_terms_template"
									label="เงื่อนไขการชำระเงิน"
									:remote_fn="search_payment_terms"
									clearable
								/>
								<label v-if="form.fields.includes('order_confirmation_no')" class="ss-field">
									<span class="ss-field-label">เลขที่ผู้ขายยืนยัน</span>
									<input v-model="form.order_confirmation_no" class="ss-input" />
								</label>
								<div v-if="form.fields.includes('order_confirmation_date')" class="ss-field">
									<span class="ss-field-label">วันที่ผู้ขายยืนยัน</span>
									<DateInput v-model="form.order_confirmation_date" label="วันที่ผู้ขายยืนยัน" clearable />
								</div>
								<ComboBox
									v-if="has_warehouse"
									:key="form.company"
									:model-value="form.set_warehouse || form.delivery?.warehouse"
									label="คลังปลายทาง"
									:display_value="form.delivery?.warehouse_name"
									:remote_fn="search_warehouses"
									:clearable="!!form.set_warehouse"
									@select="select_warehouse"
								/>
								<ComboBox
									v-if="form.fields.includes('custom_approve_by')"
									v-model="form.custom_approve_by"
									label="ผู้อนุมัติ"
									:display_value="form.approve_by_label"
									:remote_fn="search_approvers"
									clearable
									@select="(o) => (form.approve_by_label = o?.label || '')"
								/>
								<!-- ผู้ลงนามของใบสั่งซื้อ/ใบแจ้งหนี้ซื้อ (ตกลง 2026-11-19): ปุ่มลงนามขึ้นเฉพาะคนนี้ ต้องเลือกก่อนส่งลงนาม -->
								<ComboBox
									v-if="form.fields.includes('custom_approver')"
									v-model="form.custom_approver"
									label="ผู้ลงนาม"
									placeholder="เลือกผู้ลงนาม"
									:display_value="form.approver_label"
									:remote_fn="search_approvers"
									clearable
									@select="(o) => (form.approver_label = o?.label || '')"
								/>
								<ComboBox
									v-if="form.fields.includes('custom_request_by')"
									v-model="form.custom_request_by"
									label="ผู้ขอซื้อ"
									:display_value="form.request_by_label"
									:remote_fn="search_signatures"
									clearable
									@select="(o) => (form.request_by_label = o?.label || '')"
								/>
							</div>
						</section>
					</div>

					<section class="ss-doc-card ss-doc-card--items">
						<h2 class="ss-doc-card-title">
							<Icon name="layers" :size="18" /> {{ is_mr ? "รายการสินค้า/วัสดุ" : "รายการ" }}
							<span class="ss-count">{{ form.items.length }}</span>
						</h2>
						<Empty
							v-if="!form.items.length && !wide"
							:icon="config.icon"
							title="ยังไม่มีรายการ"
							text="เลือกสินค้า/บริการ แล้วใส่จำนวนและราคา"
						/>
						<LineEditor
					ref="line_editor"
							:items="form.items"
							:wide="wide"
							:is_mr="is_mr"
							:date_field="row_date.field"
							:date_label="row_date.label"
							:show_errors="show_errors"
							:search_fn="find_items"
							@add="add_item"
					@fill="fill_item"
					@add-row="add_blank"
							@remove="remove_rows"
							@reorder="(items) => (form.items = items)"
							@detail="(row) => (detail_row = row)"
							@focus-row="(row) => (insight_row = row)"
							:active_row="xl ? insight_row : null"
							@browse="item_sheet = true"
						/>
						<!-- ใต้ตาราง: เพิ่มรายการ (เลือกหลายรายการ) / ส่งออก -->
						<!-- ใต้ตาราง (ตกลง 2026-11-18): ซ้าย = เพิ่มรายการ, เลือกหลายรายการ, ลบรายการ + ยกเลิกที่เลือก (เมื่อติ๊ก) / ขวา = ดาวน์โหลด, อัปโหลด -->
						<div class="ss-doc-items-foot">
							<button type="button" class="ss-btn ss-btn--primary ss-doc-items-btn" @click="add_blank">
								<Icon name="plus" :size="15" :stroke="2.6" /> เพิ่มรายการ
							</button>
							<button type="button" class="ss-btn ss-btn--ghost ss-doc-items-btn" @click="item_sheet = true">
								<Icon name="list-checks" :size="15" /> เลือกหลายรายการ
							</button>
							<template v-if="picked_count">
								<button
									type="button"
									class="ss-btn ss-btn--ghost-danger ss-doc-items-btn"
									@click="line_editor?.remove_picked()"
								>
									<Icon name="trash" :size="15" /> ลบรายการ ({{ picked_count }})
								</button>
								<button
									type="button"
									class="ss-btn ss-btn--ghost ss-doc-items-btn"
									@click="line_editor?.clear_picked()"
								>
									<Icon name="x" :size="15" /> ยกเลิกที่เลือก
								</button>
							</template>
							<span class="ss-grow"></span>
							<button
								type="button"
								class="ss-btn ss-btn--ghost ss-doc-items-btn"
								:disabled="!lines_count"
								title="ดาวน์โหลดรายการเป็นไฟล์ Excel (CSV)"
								@click="export_items"
							>
								<Icon name="receive" :size="15" /> ดาวน์โหลด
							</button>
							<button
								type="button"
								class="ss-btn ss-btn--ghost ss-doc-items-btn"
								:disabled="importing"
								title="นำเข้ารายการจากไฟล์ Excel (.xlsx) หรือ CSV: รหัส, รายการ, จำนวน, หน่วย, หน่วยละ"
								@click="file_input?.click()"
							>
								<span v-if="importing" class="ss-spinner ss-spinner--sm"></span>
								<Icon v-else name="issue" :size="15" /> อัปโหลด
							</button>
							<input
								ref="file_input"
								type="file"
								accept=".xlsx,.csv"
								hidden
								@change="import_file"
							/>
						</div>
					</section>

					<section v-if="sheet_view && (has_tax || deductions.length || has_mr_vat)" class="ss-doc-card">
						<h2 class="ss-doc-card-title"><Icon name="calculator" :size="18" /> บัญชี</h2>
						<div v-if="has_tax || deductions.length" class="ss-doc-fields is-edit ss-purchase-accounting">
							<div v-if="has_tax" class="ss-field">
								<span class="ss-field-label">ภาษี</span>
								<SelectBox v-model="tax_value" label="ภาษี" :options="tax_options" />
							</div>
							<DocDeductions :form="form" :deductions="deductions" />
						</div>
							<div v-if="has_mr_vat" class="ss-dv-flags">
								<label v-if="form.fields.includes('custom_included_vat')" class="ss-checkline">
									<input v-model="form.custom_included_vat" type="checkbox" :true-value="1" :false-value="0" />
									<span>มูลค่ารวมภาษี</span>
								</label>
								<label v-if="form.fields.includes('custom_vat_override')" class="ss-checkline">
									<input v-model="form.custom_vat_override" type="checkbox" :true-value="1" :false-value="0" />
									<span>แก้ไขภาษี</span>
								</label>
							</div>
					</section>

					<div v-if="sheet_view" class="ss-doc-foot">
						<div class="ss-doc-foot-notes">
							<section v-if="remarks_field" class="ss-doc-card ss-doc-notes">
								<h2 class="ss-doc-card-title"><Icon name="message" :size="18" /> หมายเหตุ</h2>
								<div class="ss-doc-remarks">
									<span class="ss-doc-textarea">
									<textarea
										v-model="form[remarks_field]"
										class="ss-input"
											aria-label="หมายเหตุ"
										rows="3"
										maxlength="500"
										placeholder="ระบุหมายเหตุ (ถ้ามี)"
									></textarea>
									<small>{{ (form[remarks_field] || "").length }} / 500</small>
									</span>
								</div>
							</section>
							<section v-if="has_warehouse" class="ss-doc-card" aria-live="polite">
								<h2 class="ss-doc-card-title">
									<Icon name="truck" :size="18" /> สถานที่จัดส่ง
									<button
										v-if="can_edit_delivery && !editing_delivery"
										type="button"
										class="ss-btn ss-btn--soft ss-btn--sm ss-doc-card-action"
										@click="start_delivery_edit"
									>
										<Icon name="pen" :size="14" /> แก้ไข
									</button>
								</h2>
								<div v-if="editing_delivery" class="ss-delivery-edit">
									<label class="ss-field">
										<span class="ss-field-label">ชื่อสถานที่ (บรรทัดแรก) ที่อยู่ และเบอร์โทร บรรทัดละรายการ</span>
										<textarea
											v-model="delivery_draft"
											class="ss-input"
											rows="5"
											maxlength="500"
											placeholder="เช่น โครงการ... / เลขที่ ถนน แขวง เขต จังหวัด / โทร 0X-XXX-XXXX"
										></textarea>
									</label>
									<div class="ss-delivery-edit-actions">
										<button type="button" class="ss-btn ss-btn--soft ss-btn--sm" @click="editing_delivery = false">ยกเลิก</button>
										<button
											v-if="form.custom_delivery_override"
											type="button"
											class="ss-btn ss-btn--soft ss-btn--sm"
											@click="reset_delivery"
										>
											ใช้ค่าจากคลัง
										</button>
										<button type="button" class="ss-btn ss-btn--primary ss-btn--sm" @click="apply_delivery_edit">ตกลง</button>
									</div>
								</div>
								<PurchaseDelivery v-else :delivery="form.delivery" />
								<p v-if="form.delivery?.override && !editing_delivery" class="ss-muted ss-docform-note">
									<Icon name="info" :size="14" /> แก้เฉพาะใบนี้ ไม่กระทบข้อมูลคลัง
								</p>
							</section>
						</div>
						<PurchaseTotals :summary="form.summary" :currency="form.currency" :previewing="previewing">
							<template v-if="is_mr && form.fields.includes('custom_vat') && form.custom_vat_override" #tax>
								<MoneyInput
									v-model="form.custom_vat"
									class="ss-cell ss-cell--num ss-totals-input"
									aria-label="ภาษีมูลค่าเพิ่ม"
								/>
							</template>
						</PurchaseTotals>
					</div>

					<section v-if="sheet_view && (has_discount || additional_fields.length)" class="ss-doc-card ss-purchase-more">
						<h2 class="ss-doc-card-title">
							<button type="button" class="ss-purchase-more-toggle" :aria-expanded="show_more" aria-controls="purchase-form-more-fields" @click="show_more = !show_more">
								เพิ่มเติม
								<Icon :name="show_more ? 'chevron-up' : 'chevron-down'" :size="18" />
							</button>
						</h2>
						<div v-show="show_more" id="purchase-form-more-fields" class="ss-purchase-more-fields">
							<div class="ss-doc-fields is-edit ss-purchase-accounting">
								<label v-if="has_discount" class="ss-field">
									<span class="ss-field-label">ส่วนลดท้ายบิล (%)</span>
									<input
										v-model.number="form.additional_discount_percentage"
										class="ss-input ss-input--num"
										type="number"
										inputmode="decimal"
										min="0"
										max="100"
										step="any"
										placeholder="0"
									/>
								</label>
								<template v-for="f in additional_fields" :key="f.field">
									<div v-if="f.type === 'date'" class="ss-field">
										<span class="ss-field-label">{{ f.label }}</span>
										<DateInput v-model="form[f.field]" :label="f.label" clearable />
									</div>
									<label v-else class="ss-field">
										<span class="ss-field-label">{{ f.label }}</span>
										<input v-model="form[f.field]" class="ss-input" :placeholder="f.placeholder" />
									</label>
								</template>
							</div>
						</div>
					</section>

					<!-- ท้ายเอกสาร: ตัวเลือกภาษี/หัก + หมายเหตุ (ซ้าย) / สรุปยอด (ขวา) -->
					<section v-if="!sheet_view" class="ss-doc-foot">
						<div class="ss-doc-notes">
							<div v-if="form.tax_templates.length || has_discount" class="ss-doc-fields is-edit ss-doc-tax-fields">
								<div v-if="form.tax_templates.length" class="ss-field">
									<span class="ss-field-label">ภาษี</span>
									<SelectBox v-model="tax_value" label="ภาษี" :options="tax_options" />
								</div>
								<label v-if="has_discount" class="ss-field">
									<span class="ss-field-label">ส่วนลดท้ายบิล (%)</span>
									<input
										v-model.number="form.additional_discount_percentage"
										class="ss-input ss-input--num"
										type="number"
										inputmode="decimal"
										min="0"
										max="100"
										step="any"
										placeholder="0"
									/>
								</label>
							</div>
							<!-- หัก ณ ที่จ่าย / เงินประกันผลงาน (% ของยอดก่อนภาษี) ใบแจ้งหนี้ขายติ๊ก "แก้ไขยอดเอง" ได้ -->
							<div v-if="deductions.length" class="ss-deducts">
								<DocDeductions :form="form" :deductions="deductions" />
							</div>
							<label v-if="remarks_field" class="ss-doc-remarks">
								<span class="ss-doc-remarks-label"><Icon name="message" :size="17" /> หมายเหตุ</span>
								<span class="ss-doc-textarea">
									<textarea
										v-model="form[remarks_field]"
										class="ss-input"
										rows="3"
										maxlength="500"
										placeholder="ระบุหมายเหตุ (ถ้ามี)"
									></textarea>
									<small>{{ (form[remarks_field] || "").length }} / 500</small>
								</span>
							</label>
							<p v-if="!is_mr" class="ss-muted ss-docform-note">
								<Icon name="info" :size="14" /> เงื่อนไขชำระเงินและบัญชีอื่นๆ แก้ต่อได้ในระบบเต็มหลังบันทึก
							</p>
						</div>
						<div class="ss-doc-totals">
							<span class="ss-doc-totals-icon"><Icon name="calculator" :size="20" /></span>
							<div class="ss-totals" :class="{ 'is-stale': previewing }">
								<div v-for="r in form.summary.rows" :key="r.label">
									<span>{{ r.label }}</span>
										<b>{{ money(r.value) }}</b>
								</div>
								<div class="is-grand">
									<span
										>{{ form.summary.grand_label }}
										<span v-if="previewing" class="ss-spinner ss-spinner--sm"></span
									></span>
									<b>{{ money(grand_total) }}</b>
								</div>
								<div v-if="form.summary.in_words" class="ss-totals-words">({{ form.summary.in_words }})</div>
								<template v-if="form.summary.net !== undefined">
									<div v-for="d in form.summary.deductions" :key="d.label" class="is-deduct">
										<span>{{ d.label }}</span
										><b>{{ money(d.value) }}</b>
									</div>
									<div class="is-net">
										<span>{{ form.summary.net_label }}</span
										><b>{{ money(form.summary.net) }}</b>
									</div>
								</template>
							</div>
						</div>
					</section>

					<!-- รายละเอียดของแถว (ปุ่มปากกา) แบบฟอร์มแถวของระบบเต็ม -->
					<Sheet
						:open="!!detail_row"
						title="รายละเอียดรายการ"
						:subtitle="detail_row?.item_code"
						@close="detail_row = null"
					>
						<div v-if="detail_row" class="ss-form ss-row-detail">
							<div class="ss-field">
								<span class="ss-field-label">รายการ</span>
								<b>{{ detail_row.item_name }}</b>
							</div>
							<div class="ss-field">
								<span class="ss-field-label">รายละเอียด</span>
								<RichEditor
									v-model="detail_row.description"
									label="รายละเอียด"
									placeholder="รายละเอียด/สเปกของรายการ"
								/>
							</div>
							<div class="ss-form-row">
								<label class="ss-field">
									<span class="ss-field-label">จำนวน</span>
									<input
										v-model.number="detail_row.qty"
										class="ss-input ss-input--num"
										type="number"
										inputmode="decimal"
										step="any"
									/>
								</label>
								<div class="ss-field">
									<span class="ss-field-label">หน่วย</span>
									<SelectBox
										v-model="detail_row.uom"
										label="หน่วย"
										:options="
											(detail_row.uoms || []).map((u) => ({ value: u, label: u }))
										"
									/>
								</div>
							</div>
							<div class="ss-form-row">
								<label class="ss-field">
									<span class="ss-field-label">หน่วยละ</span>
									<MoneyInput
										v-model="detail_row.rate"
										class="ss-input ss-input--num"
										aria-label="หน่วยละ"
									/>
								</label>
								<div class="ss-field">
									<span class="ss-field-label">เป็นเงิน</span>
									<b class="ss-row-detail-amount">{{
										money((Number(detail_row.qty) || 0) * (Number(detail_row.rate) || 0))
									}}</b>
								</div>
							</div>
							<div v-if="row_date.field" class="ss-field">
								<span class="ss-field-label">{{ row_date.label }}</span>
								<DateInput v-model="detail_row[row_date.field]" :label="row_date.label" />
							</div>
							<label v-if="is_mr" class="ss-field">
								<span class="ss-field-label">WBS (งานในแผน)</span>
								<input
									v-model="detail_row.custom_wbs"
									class="ss-input"
									placeholder="เช่น 4.1.2"
								/>
							</label>
							<label v-if="is_mr" class="ss-checkline">
								<input
									v-model="detail_row.custom_vat_nocal"
									type="checkbox"
									:true-value="1"
									:false-value="0"
								/>
								<span>ไม่คิดภาษี</span>
							</label>
						</div>
						<template #footer>
							<button
								type="button"
								class="ss-btn ss-btn--primary ss-btn--block"
								@click="detail_row = null"
							>
								เสร็จ
							</button>
						</template>
					</Sheet>
				</div>
				<!-- ข้อมูลประกอบของแถวที่เลือก: ช่องขวาของฟอร์มทุกชนิด (จอ ≥1480, ตกลง 2026-12-11 ไม่วางใต้ตาราง) -->
				<ItemInsight v-if="xl" :kind="kind" :project="form.project || null" :row="insight_row" />
			</div>
			</div>
			</div>
		</div>


		<!-- เลือกสินค้า/บริการ (แตะได้หลายรายการ) -->
		<Sheet
			:open="item_sheet"
			title="เพิ่มรายการ"
			:subtitle="`เพิ่มแล้ว ${added} รายการ`"
			full
			@close="item_sheet = false"
		>
			<div class="ss-search">
				<Icon name="search" :size="18" />
				<input
					ref="item_input"
					v-model="item_txt"
					type="search"
					placeholder="ค้นหารหัส ชื่อ หรือกลุ่มสินค้า"
					@input="search_items"
				/>
			</div>
			<div class="ss-options">
				<button
					v-for="it in item_results"
					:key="it.item_code"
					type="button"
					class="ss-option"
					:class="{ 'is-active': in_form.has(it.item_code) }"
					@click="add_item(it)"
				>
					<span class="ss-check-box"
						><Icon v-if="in_form.has(it.item_code)" name="check" :size="14" :stroke="3"
					/></span>
					<span class="ss-option-main">
						<span class="ss-option-label">{{ it.item_name }}</span>
						<span class="ss-option-desc"
							>{{ it.item_code }} · {{ it.item_group }} · {{ it.stock_uom
							}}<template v-if="it.rate && !is_mr"> · {{ money(it.rate) }}</template></span
						>
					</span>
				</button>
				<div v-if="item_loading" class="ss-options-note">กำลังค้นหา…</div>
				<div v-else-if="!item_results.length" class="ss-options-note">ไม่พบรายการ</div>
			</div>
			<template #footer>
				<button
					type="button"
					class="ss-btn ss-btn--primary ss-btn--block"
					@click="item_sheet = false"
				>
					เสร็จ
				</button>
			</template>
		</Sheet>

		<!-- ดึงรายการจากเอกสาร (ปุ่มหัวฟอร์มก่อนบันทึก แบบ Get Items From ของระบบเต็ม, ตกลง 2026-12-11)
		     site_docs.pull_sources / pull_items: กรองเลขที่ + วันที่ต้องการ, เลือกหลายใบ หรือเลือกทีละรายการ ต่อท้ายตาราง -->
		<Sheet :open="pull_sheet" :title="`ดึงรายการจาก${pull_label}`" :subtitle="pull_scope" full @close="pull_sheet = false">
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
					<button type="button" class="ss-btn ss-btn--ghost" @click="pull_sheet = false">ยกเลิก</button>
					<button type="button" class="ss-btn ss-btn--primary" :disabled="!pull_ready || pulling" @click="pull_selected">
						<span v-if="pulling" class="ss-spinner ss-spinner--sm"></span>
						ดึงรายการ
					</button>
				</div>
			</template>
		</Sheet>

		<Sheet :open="confirm" :title="`ส่ง${config.label}`" @close="confirm = false">
			<p class="ss-muted">ส่งแล้วแก้ไขไม่ได้ ต้องยกเลิกแล้วแก้ไขในระบบเต็ม</p>
			<div v-if="form" class="ss-facts ss-facts--grid">
				<div v-if="party_field" class="ss-fact">
					<span>{{ config.party }}</span
					><b>{{ form.party_label || form[party_field] }}</b>
				</div>
				<div class="ss-fact">
					<span>รายการ</span><b>{{ form.items.length }}</b>
				</div>
				<div v-if="!is_mr" class="ss-fact">
					<span>ยอดรวม</span><b>{{ money(grand_total) }}</b>
				</div>
			</div>
			<template #footer>
				<button
					type="button"
					class="ss-btn ss-btn--primary ss-btn--block ss-btn--lg"
					:disabled="saving"
					@click="save(1)"
				>
					<span v-if="saving" class="ss-spinner"></span>
					<template v-else>ยืนยันส่ง</template>
				</button>
			</template>
		</Sheet>
		<DocPrint
			v-if="form?.pdf_url"
			ref="printer"
			:doctype="config.doctype"
			:name="form.name"
			:title="config.label"
			:format="form.print_html?.format"
			:pdf_url="form.pdf_url"
		/>
	</div>
</template>

<script setup>
import { computed, inject, nextTick, onBeforeUnmount, ref, watch } from "vue";
import DocPrint from "./DocPrint.vue";
import PurchaseDelivery from "./PurchaseDelivery.vue";
import DocDeductions from "./DocDeductions.vue";
import PurchaseTotals from "./PurchaseTotals.vue";
import { use_purchase_sticky, DEDUCTS } from "./purchase_view.js";
import Icon from "../components/Icon.vue";
import FormHead from "../components/FormHead.vue";
import MiniSteps from "../components/MiniSteps.vue";
import { doc_menu, step_actions } from "../form_actions.js";
import TopBar from "../components/TopBar.vue";
import Skeleton from "../components/Skeleton.vue";
import Empty from "../components/Empty.vue";
import ComboBox from "../components/ComboBox.vue";
import Sheet from "../components/Sheet.vue";
import Segmented from "../components/Segmented.vue";
import LineEditor from "./LineEditor.vue";
import ItemInsight from "./ItemInsight.vue";
import MoneyInput from "../components/MoneyInput.vue";
import RichEditor from "../components/RichEditor.vue";
import SelectBox from "../components/SelectBox.vue";
import DateInput from "../components/DateInput.vue";
import { DOC_KINDS, PLAN_SOURCE, clear_plan_request, doc_kind, doc_list_view, doc_target, go_doc, plan_request } from "./kinds.js";
import { app } from "../app.js";
import { ask, boot, call, celebrate, go, money, post, show_error, state, toast } from "../api.js";

const reload_summary = inject("reload_summary");

// จอ ≥768 (แท็บเล็ต/คอมพิวเตอร์): ตารางรายการแก้ไขในช่องแบบตัวอย่าง (ตกลง 2026-11-18, เนื้อหาแคบเลื่อนตารางซ้าย-ขวา)
// มือถือ: การ์ด กดง่ายบนจอสัมผัส
const mq_wide = window.matchMedia("(min-width: 768px)");
const wide = ref(mq_wide.matches);
const on_media = () => (wide.value = mq_wide.matches);
mq_wide.addEventListener("change", on_media);
onBeforeUnmount(() => mq_wide.removeEventListener("change", on_media));
const params = { ...state.route.params, kind: doc_kind(state.route.params.kind) };
const kind = DOC_KINDS[params.kind] ? params.kind : "po";
const config = DOC_KINDS[kind];
const is_mr = kind === "mr";
const sheet_view = !!config.sheet_view;
const { doc_stick, purchase_stuck } = use_purchase_sticky(sheet_view);
const show_more = ref(false);
// สถานที่จัดส่งที่แก้เองเฉพาะใบนี้ (ใบสั่งซื้อ: ช่อง custom_delivery_override) ว่าง = ใช้ข้อมูลจากคลัง
const editing_delivery = ref(false);
const delivery_draft = ref("");
const can_edit_delivery = computed(() => !!form.value?.fields?.includes("custom_delivery_override"));
function current_delivery_text() {
	const d = form.value.delivery || {};
	return [d.warehouse_name || d.warehouse, ...(d.place || []), d.phone && !d.override ? `โทร ${d.phone}` : ""]
		.filter(Boolean)
		.join("\n");
}
function start_delivery_edit() {
	delivery_draft.value = form.value.custom_delivery_override || current_delivery_text();
	editing_delivery.value = true;
}
function apply_delivery_edit() {
	const text = delivery_draft.value.trim();
	form.value.custom_delivery_override = !text || text === (form.value.delivery?.base_text || "") ? null : text;
	editing_delivery.value = false;
}
function reset_delivery() {
	form.value.custom_delivery_override = null;
	editing_delivery.value = false;
}
const is_new = !params.name || params.name === "new";
// ขอซื้อจากแผนวัสดุ: รายการมาจากแถวที่ติ๊กในหมวดทรัพยากร (ไม่ใช่เอกสารต้นทาง)
const from_plan = kind === "mr" && params.source === PLAN_SOURCE;
const plan = from_plan ? plan_request() : null;
const source_doc = from_plan ? null : params.source || null;

// ---------------------------------------------------------------- โครงการ / บริษัท (แอปออฟฟิศ)
const editable_project = computed(() => app.project_filter && !!config.project);
const company_choice = computed(
	() => app.project_filter && is_new && !params.source && (boot.companies || []).length > 1
);
const company_options = (boot.companies || []).map((c) => ({ value: c.name, label: c.name }));
const company_override = ref(null);
let project_list = null;
async function search_projects(txt) {
	project_list = project_list || (await call("get_projects"));
	const q = (txt || "").trim().toLowerCase();
	return project_list
		.filter((p) => !form.value?.company || p.company === form.value.company)
		.filter((p) => !q || `${p.name} ${p.project_name}`.toLowerCase().includes(q))
		.slice(0, 80)
		.map((p) => ({ value: p.name, label: p.project_name || p.name, description: p.name }));
}
// เปลี่ยนบริษัทของเอกสารใหม่ = เริ่มฟอร์มใหม่ (ภาษี/ราคา/คู่ค้าขึ้นกับบริษัท)
async function change_company(company) {
	if (!company || company === form.value?.company) return;
	if (form.value?.items.length && !(await ask("รายการที่กรอกไว้จะถูกล้าง", { title: "เปลี่ยนบริษัท?", ok: "เปลี่ยนบริษัท", danger: true }))) return;
	company_override.value = company;
	try {
		localStorage.removeItem(draft_key);
	} catch {
		/* เข้าถึงไม่ได้ */
	}
	form.value = null;
	await load();
}

// ช่องหัวเอกสาร (ตรงกับ FORM ใน site_docs.py) rows = ช่องของแถวที่ตามค่านี้เมื่อแก้
const PARTY = { po: "supplier", pi: "supplier", qtn: "party_name", so: "customer", si: "customer" };
const FIELDS = {
	mr: [
		{ field: "transaction_date", label: "วันที่", type: "date", required: true },
		{
			field: "schedule_date",
			label: "วันที่ต้องการ",
			type: "date",
			required: true,
			rows: "schedule_date",
		},
	],
	po: [
		{ field: "transaction_date", label: "วันที่", type: "date", required: true },
		{ field: "schedule_date", label: "วันที่ต้องการ", type: "date", required: true, rows: "schedule_date" },
	],
	pi: [
		{ field: "posting_date", label: "วันที่", type: "date", required: true },
		{ field: "due_date", label: "ครบกำหนดจ่าย", type: "date" },
		{ field: "bill_no", label: "เลขที่บิลผู้ขาย", placeholder: "เลขที่ใบแจ้งหนี้ของผู้ขาย" },
		{ field: "bill_date", label: "วันที่บิลผู้ขาย", type: "date" },
		{ field: "tax_invoice_number", label: "เลขที่ใบกำกับภาษี", placeholder: "เมื่อมีภาษีซื้อ" },
		{ field: "tax_invoice_date", label: "วันที่ใบกำกับภาษี", type: "date" },
	],
	qtn: [
		{ field: "transaction_date", label: "วันที่", type: "date", required: true },
		{ field: "valid_till", label: "ยืนราคาถึง", type: "date" },
	],
	so: [
		{ field: "po_no", label: "เลขที่ใบสั่งซื้อลูกค้า", placeholder: "PO ของลูกค้า (ถ้ามี)" },
		{ field: "transaction_date", label: "วันที่", type: "date", required: true },
		{ field: "delivery_date", label: "กำหนดส่งมอบ", type: "date", required: true, rows: "delivery_date" },
	],
	si: [
		{ field: "po_no", label: "เลขที่ใบสั่งซื้อลูกค้า", placeholder: "PO ของลูกค้า (ถ้ามี)" },
		{ field: "posting_date", label: "วันที่", type: "date", required: true },
		{ field: "due_date", label: "ครบกำหนดรับ", type: "date" },
	],
};
const REMARKS = { mr: "custom_remark", po: "remarks", pi: "remarks", si: "remarks" };
// หัก ณ ที่จ่าย / เงินประกันผลงาน (edit/amount = ใบแจ้งหนี้ขายกรอกยอดเอง)
const PURPOSES = [
	{ value: "Purchase", label: "ซื้อ" },
	{ value: "Customer Provided", label: "ผู้ว่าจ้างจัดหา" },
];
const SOURCE_KIND = { po: "mr", pi: "po", so: "qtn", si: "so" };

const party_field = PARTY[kind];
const form = ref(null);
const remarks_field = computed(() => (!sheet_view || form.value?.fields.includes(REMARKS[kind])) ? REMARKS[kind] : null);
const printer = ref(null);
const print = () => printer.value?.print();
let loaded_payload;
async function refresh_form() {
	if (JSON.stringify(payload()) === loaded_payload || (await ask("การแก้ไขที่ยังไม่บันทึกจะหายไป", { title: "โหลดใหม่?", ok: "โหลดใหม่", danger: true }))) {
		load();
	}
}
const form_menu = computed(() => {
	if (config.section !== "buy" || !form.value?.name) return [];
	return doc_menu({
		refresh: refresh_form,
		desk: boot.desk !== false ? [config.doctype, form.value.name] : null,
	});
});
const has_cost_center = computed(() => form.value?.fields.includes("cost_center"));
const has_warehouse = computed(() => form.value?.fields.includes("set_warehouse"));

const show_errors = ref(false);
const saving = ref(false);
const confirm = ref(false);
const previewing = ref(false);
let uid = 0;

// ช่องที่ server ไม่มี (เช่น ไม่ได้ติดตั้ง erpnext_thailand) ไม่แสดง
const fields = computed(() =>
	FIELDS[kind].filter((f) => !form.value?.fields || form.value.fields.includes(f.field))
);
// การ์ดข้อมูลเอกสาร = วันที่เอกสาร + เลขอ้างอิง / การ์ดรายละเอียด = วันที่ต้องการ กำหนดส่ง ครบกำหนด
const DOC_DATES = ["transaction_date", "posting_date"];
const EXTRA_FIELDS = ["bill_no", "bill_date", "tax_invoice_number", "tax_invoice_date"];
const additional_fields = computed(() => fields.value.filter((f) => EXTRA_FIELDS.includes(f.field)));
const doc_fields = computed(() => fields.value.filter((f) =>
	DOC_DATES.includes(f.field) || (!sheet_view && f.type !== "date")
));
const detail_fields = computed(() => fields.value.filter((f) =>
	f.type === "date" && !DOC_DATES.includes(f.field) && !EXTRA_FIELDS.includes(f.field)
));
const title = computed(() => (is_new ? `${config.label}ใหม่` : `แก้ไข${config.label}`));
const subtitle = computed(() =>
	is_new ? form.value?.project_name || state.project?.project_name || "" : params.name
);
const source_label = computed(() => DOC_KINDS[SOURCE_KIND[kind]]?.label || "");
const back_kind = (is_new && params.source && SOURCE_KIND[kind]) || kind;
const back_target = doc_target(back_kind, "doc");
const back_view = from_plan ? "resources" : is_new && !params.source ? doc_list_view(kind) : back_target.view;
const back_params = from_plan || (is_new && !params.source)
	? {}
	: { kind: back_target.kind, name: is_new ? params.source : params.name };
const grand_total = computed(() => form.value?.summary?.grand || 0);
const tax_options = computed(() => {
	const options = form.value.tax_templates.map((t) => ({ value: t.name, label: t.title || t.name }));
	const selected = form.value.taxes_and_charges;
	if (sheet_view && selected && !options.some((option) => option.value === selected))
		options.push({ value: selected, label: form.value.purchase_details?.tax_label || selected });
	return [...options, { value: "", label: "ไม่มีภาษี" }];
});
// ภาษี: select ใช้ "" แทน "ไม่มีภาษี"
const tax_value = computed({
	get: () => form.value?.taxes_and_charges || "",
	set: (value) => (form.value.taxes_and_charges = value || null),
});
const deductions = computed(() => DEDUCTS.filter((d) =>
	form.value?.fields.includes(sheet_view ? d.subject : "custom_subject_to_wht")
));
const has_tax = computed(() => form.value?.fields.includes("taxes_and_charges"));
const has_mr_vat = computed(() => is_mr && form.value.material_request_type !== "Customer Provided" &&
	["custom_included_vat", "custom_vat_override"].some((f) => form.value.fields.includes(f))
);
const has_discount = computed(() => !!form.value?.fields?.includes("additional_discount_percentage"));
// วันที่รายแถว (แก้ต่างจากหัวเอกสารได้)
const row_date = computed(
	() =>
		({
			mr: { field: "schedule_date", label: "ต้องการภายใน" },
			po: { field: "schedule_date", label: "กำหนดส่ง" },
			so: { field: "delivery_date", label: "กำหนดส่งมอบ" },
		}[kind] || {})
);
const lines_total = computed(() =>
	(form.value?.items || []).reduce((s, r) => s + (Number(r.qty) || 0) * (Number(r.rate) || 0), 0)
);
const find_items = (txt) =>
	call("consbiz.site_docs.search_items", { kind, txt, project: form.value?.project || null });

const in_form = computed(() => new Set(form.value?.items.map((r) => r.item_code)));

// ---------------------------------------------------------------- โหลด / ร่างในเครื่อง

const draft_key = `consbiz.site.docform.${kind}.${params.source || "new"}.${state.project?.name || ""}`;

function with_uid(items) {
	return items.map((row) => ({ ...row, uid: ++uid }));
}

async function load() {
	if (from_plan && !plan) {
		toast("เลือกวัสดุจากหน้าทรัพยากรอีกครั้ง", "warning");
		go("resources", {}, { replace: true });
		return;
	}
	try {
		const data = await call("consbiz.site_docs.get_form", {
			kind,
			name: is_new ? null : params.name,
			source: source_doc,
			// เอกสารใหม่: โครงการ (หน้างาน = ที่ทำงานอยู่, ออฟฟิศ = ตัวกรอง) / บริษัท (ออฟฟิศ)
			project: plan?.project || state.project?.name || null,
			company: company_override.value || state.company || null,
			plan_rows: plan ? JSON.stringify(plan.rows) : null,
		});
		data.items = with_uid(data.items);
		// รายการมาจากแผนที่เลือกครั้งนี้ ไม่กู้ร่างเก่าในเครื่องมาทับ
		const restored = is_new && !from_plan && restore_draft(data);
		form.value = data;
		loaded_payload = JSON.stringify(payload());
		if (data.plan_others) {
			toast(`รายการผู้ว่าจ้างจัดหาอีก ${data.plan_others} รายการต้องแยกใบ บันทึกใบนี้แล้วเลือกต่อที่หน้าทรัพยากร`, "info");
		}
		// ร่างที่กู้คืนยังไม่มียอดของรายการที่กรอกค้างไว้: คำนวณใหม่ทันที
		if (restored) preview();
	} catch (error) {
		show_error(error);
	}
}

function restore_draft(data) {
	try {
		const saved = JSON.parse(localStorage.getItem(draft_key) || "null");
		if (!saved) return;
		if (
			(saved.set_warehouse ?? null) !== (data.set_warehouse ?? null) ||
			(saved.project ?? null) !== (data.project ?? null) ||
			(saved.company ?? null) !== (data.company ?? null)
		) {
			delete data.delivery;
		}
		Object.assign(data, saved, { items: with_uid(saved.items || []) });
		toast("กู้ข้อมูลที่กรอกค้างไว้แล้ว", "info");
		return true;
	} catch {
		/* ร่างเสียหรือเข้าถึงไม่ได้: เริ่มใหม่ */
	}
}

// ค่าที่ส่งให้ server (ช่องที่กรอกได้เท่านั้น)
function payload() {
	const f = form.value;
	// โครงการ/บริษัทของเอกสาร (ออฟฟิศแก้โครงการได้ในฟอร์ม บริษัทเลือกได้เฉพาะเอกสารใหม่)
	const out = { name: f.name, source: f.source, project: f.project || null, company: f.company || null };
	if (plan) out.plan_rows = plan.rows;
	// ช่องหัวเอกสารที่ server รับ (FORM ใน site_docs.py ที่ DocType มีจริง)
	for (const field of [...(f.fields || []), party_field, remarks_field.value]) {
		if (field) out[field] = f[field] ?? null;
	}
	out.items = f.items.filter((row) => row.item_code).map((row) => ({
		key: row.key,
		item_code: row.item_code,
		qty: Number(row.qty) || 0,
		uom: row.uom,
		rate: Number(row.rate) || 0,
		description: row.description || null,
		...(row.links && !row.key ? { links: row.links } : {}),
		...(row.schedule_date ? { schedule_date: row.schedule_date } : {}),
		...(row.delivery_date ? { delivery_date: row.delivery_date } : {}),
		...(is_mr
			? { custom_wbs: row.custom_wbs || null, custom_vat_nocal: row.custom_vat_nocal ? 1 : 0 }
			: {}),
	}));
	return out;
}

let draft_timer = null;
let preview_timer = null;
let preview_id = 0;
watch(
	() => form.value && JSON.stringify(payload()),
	(value, old) => {
		if (!value || !old) return;
		if (is_new && !from_plan) {
			clearTimeout(draft_timer);
			draft_timer = setTimeout(() => {
				try {
					const { items, ...rest } = payload();
					localStorage.setItem(
						draft_key,
						JSON.stringify({
							...rest,
							party_label: form.value.party_label,
							items: form.value.items,
						})
					);
				} catch {
					/* พื้นที่เต็ม/โหมดส่วนตัว: ไม่เก็บร่าง */
				}
			}, 600);
		}
		clearTimeout(preview_timer);
		preview_timer = setTimeout(preview, 450);
	}
);

// ยอดรวม/ภาษีจาก ERPNext (ข้อมูลยังไม่ครบ เช่น ยังไม่เลือกผู้ขาย = คงยอดเดิมไว้)
async function preview() {
	const current_form = form.value;
	if (!current_form) return;
	const id = ++preview_id;
	const request = payload();
	previewing.value = true;
	try {
		const result = await post("consbiz.site_docs.preview_doc", { kind, data: request });
		if (id !== preview_id || current_form !== form.value) return;
		form.value.totals = result.totals;
		form.value.taxes = result.taxes;
		form.value.summary = result.summary;
		if (
			has_cost_center.value &&
			request.project === (form.value.project || null) &&
			request.cost_center === (form.value.cost_center ?? null)
		) {
			form.value.default_cost_center = result.default_cost_center;
		}
		if (
			result.delivery &&
			request.set_warehouse === (form.value.set_warehouse ?? null) &&
			request.project === (form.value.project || null)
		) {
			form.value.delivery = result.delivery;
		}
	} catch {
		/* แสดงข้อผิดพลาดตอนบันทึก */
	} finally {
		if (id === preview_id) previewing.value = false;
	}
}

// ---------------------------------------------------------------- รายการ

const item_sheet = ref(false);
const item_txt = ref("");
const item_results = ref([]);
const item_loading = ref(false);
const item_input = ref(null);
const added = ref(0);
let search_timer = null;

function search_items() {
	clearTimeout(search_timer);
	search_timer = setTimeout(async () => {
		item_loading.value = true;
		try {
			item_results.value = await call("consbiz.site_docs.search_items", {
				kind,
				txt: item_txt.value,
				project: form.value?.project || null,
			});
		} catch (error) {
			show_error(error);
		} finally {
			item_loading.value = false;
		}
	}, 220);
}

watch(item_sheet, async (open) => {
	if (!open) return;
	added.value = 0;
	item_txt.value = "";
	search_items();
	await nextTick();
	setTimeout(() => item_input.value?.focus(), 320);
});

function add_item(it) {
	const date_field = { mr: "schedule_date", po: "schedule_date", so: "delivery_date" }[kind];
	form.value.items.push({
		uid: ++uid,
		key: null,
		item_code: it.item_code,
		item_name: it.item_name,
		qty: 1,
		uom: it.stock_uom,
		uoms: it.uoms,
		rate: it.rate || 0,
		...(date_field ? { [date_field]: form.value[date_field] } : {}),
	});
	added.value++;
}

// ---------------------------------------------------------------- ดึงจากเอกสาร (ใบสั่งซื้อ: ใบขอซื้อ / ใบเสนอราคาผู้ขาย)
const PULL = { po: [{ value: "mr", label: "ใบขอซื้อ" }, { value: "sq", label: "ใบเสนอราคาผู้ขาย" }] };
const PULL_ROW = { mr: "material_request_item", sq: "supplier_quotation_item" };
const pull_options = PULL[kind] || [];
const pull_sheet = ref(false);
const pull_source = ref(pull_options[0]?.value);
const pull_txt = ref("");
const pull_required_by = ref(null);
const pull_by_item = ref(false);
const pull_rows = ref([]);
const pull_loading = ref(false);
const pull_picked = ref(new Set()); // ใบที่เลือกทั้งใบ
const pull_open = ref(new Set()); // ใบที่กางรายการ (โหมดทีละรายการ)
const pull_items_picked = ref(new Set()); // แถวต้นทางที่เลือก (โหมดทีละรายการ)
const pull_cache = ref({}); // ชื่อใบ → แถวค้าง (pull_items ของใบนั้น)
const pulling = ref(false);
let pull_timer = null;
const short_date = (d) =>
	d ? new Date(d).toLocaleDateString("th-TH", { day: "numeric", month: "short", year: "2-digit" }) : "";
const pull_label = computed(() => pull_options.find((o) => o.value === pull_source.value)?.label || "เอกสาร");
const pull_scope = computed(() => {
	const parts = [];
	if (form.value?.company) parts.push(form.value.company);
	if (pull_source.value === "mr" && form.value?.project) parts.push(`โครงการ ${form.value.project}`);
	if (pull_source.value === "sq" && party_field && form.value?.[party_field])
		parts.push(form.value.party_label || form.value[party_field]);
	return parts.join(" · ");
});
// แถวต้นทางที่อยู่ในใบนี้แล้ว (ดึงซ้ำไม่ได้)
const have_rows = computed(
	() => new Set((form.value?.items || []).map((r) => r.links?.[PULL_ROW[pull_source.value]]).filter(Boolean))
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
function open_pull() {
	pull_txt.value = "";
	pull_required_by.value = null;
	reset_pull_pick();
	pull_sheet.value = true;
	load_pull_sources();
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
				kind,
				source: pull_source.value,
				company: form.value?.company || null,
				supplier: (party_field && form.value?.[party_field]) || null,
				project: form.value?.project || null,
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
watch(pull_source, () => {
	reset_pull_pick();
	pull_cache.value = {};
	if (pull_sheet.value) load_pull_sources();
});
// สลับโหมด: ใบที่เลือกทั้งใบ → กางและเลือกทุกรายการของใบนั้น / กลับเป็นทั้งใบ = ใบที่มีรายการถูกเลือก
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
			kind,
			source: pull_source.value,
			names: [name],
			company: form.value?.company || null,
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
// สถานะติ๊กของใบ: all / some (บางรายการ) / none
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
			kind,
			source: pull_source.value,
			names,
			company: form.value.company || null,
			rows: by_item ? [...pull_items_picked.value] : null,
		});
		const field = PULL_ROW[pull_source.value];
		const rows = result.rows.filter((r) => !have_rows.value.has(r.links[field]));
		if (result.supplier && party_field && form.value[party_field] && form.value[party_field] !== result.supplier) {
			return toast(`ใบเสนอราคาเป็นของ ${result.supplier_label || result.supplier} ไม่ตรงกับผู้ขายของใบนี้`, "error");
		}
		if (result.supplier && party_field && !form.value[party_field]) {
			form.value[party_field] = result.supplier;
			form.value.party_label = result.supplier_label || result.supplier;
		}
		if (result.project && !form.value.project) form.value.project = result.project;
		const date_field = row_date.value.field;
		form.value.items = form.value.items.filter((r) => r.item_code);
		for (const it of rows) {
			form.value.items.push({
				...it,
				uid: ++uid,
				...(date_field ? { [date_field]: it.schedule_date || form.value[date_field] } : {}),
			});
		}
		pull_sheet.value = false;
		const skipped = result.rows.length - rows.length;
		toast(
			rows.length
				? `ดึง ${rows.length} รายการ${skipped ? ` (ข้าม ${skipped} รายการที่มีอยู่แล้ว)` : ""}`
				: "รายการของเอกสารที่เลือกอยู่ในใบนี้แล้ว",
			rows.length ? "success" : "info"
		);
	} catch (error) {
		show_error(error);
	} finally {
		pulling.value = false;
	}
}

// แถวที่ติ๊กในตาราง (ปุ่มลบ/ยกเลิกใต้ตาราง) และจำนวนแถวที่มีสินค้าแล้ว
const picked_count = computed(() => line_editor.value?.picked?.size || 0);
const lines_count = computed(() => (form.value?.items || []).filter((r) => r.item_code).length);

// อัปโหลด: Excel/CSV → site_docs.import_items (จับคู่รหัส/ชื่อ/ใกล้เคียง) ต่อท้ายตาราง แทนแถวว่าง
const file_input = ref(null);
const importing = ref(false);
async function import_file(event) {
	const file = event.target.files?.[0];
	event.target.value = "";
	if (!file) return;
	if (file.size > 5 * 1024 * 1024) return toast("ไฟล์ใหญ่เกิน 5MB", "error");
	importing.value = true;
	try {
		const content = await new Promise((resolve, reject) => {
			const reader = new FileReader();
			reader.onload = () => resolve(String(reader.result).split(",")[1] || "");
			reader.onerror = reject;
			reader.readAsDataURL(file);
		});
		const result = await post("consbiz.site_docs.import_items", { kind, filename: file.name, content });
		const date_field = row_date.value.field;
		form.value.items = form.value.items.filter((r) => r.item_code);
		for (const it of result.rows) {
			form.value.items.push({
				uid: ++uid,
				key: null,
				item_code: it.item_code,
				item_name: it.item_name,
				qty: it.qty,
				uom: it.uom,
				uoms: it.uoms,
				rate: it.rate || 0,
				...(date_field ? { [date_field]: form.value[date_field] } : {}),
			});
		}
		const approx = result.rows.filter((r) => r.approx).length;
		let msg = `นำเข้า ${result.rows.length} รายการ`;
		if (approx) msg += ` (ใกล้เคียง ${approx} รายการ ตรวจชื่อสินค้าอีกครั้ง)`;
		if (result.missing.length) msg += ` ไม่พบ ${result.missing.length}: ${result.missing.slice(0, 3).join(", ")}${result.missing.length > 3 ? "…" : ""}`;
		toast(msg, result.missing.length || approx ? "warning" : "success");
	} catch (error) {
		show_error(error);
	} finally {
		importing.value = false;
	}
}

// ปุ่ม "เพิ่มรายการ" = แถวว่างท้ายตาราง แล้วพิมพ์ค้นหาสินค้าในช่องรายการของแถวนั้น (มือถือ = เลือกจาก sheet)
const line_editor = ref(null);
async function add_blank() {
	if (!wide.value) return (item_sheet.value = true);
	const blank = form.value.items.find((r) => !r.item_code);
	if (!blank) {
		const date_field = row_date.value.field;
		form.value.items.push({
			uid: ++uid,
			key: null,
			item_code: null,
			item_name: "",
			qty: 1,
			uom: "",
			uoms: [],
			rate: 0,
			...(date_field ? { [date_field]: form.value[date_field] } : {}),
		});
	}
	await nextTick();
	line_editor.value?.focus_blank();
}
// เลือกสินค้าในแถวว่าง: เติมแถวนั้น (คงลำดับ/วันที่ที่ตั้งไว้)
function fill_item(row, it) {
	Object.assign(row, {
		item_code: it.item_code,
		item_name: it.item_name,
		uom: it.stock_uom,
		uoms: it.uoms,
		rate: it.rate || 0,
	});
}

// ลบแถว (1 แถวจากปุ่มถังขยะ หรือหลายแถวที่เลือกในตาราง)
function remove_rows(rows) {
	const gone = new Set(Array.isArray(rows) ? rows : [rows]);
	form.value.items = form.value.items.filter((r) => !gone.has(r));
}

// จอใหญ่มาก (≥1480): แผงข้อมูลประกอบของแถวที่เลือก (ItemInsight)
const mq_xl = window.matchMedia("(min-width: 1480px)");
const xl = ref(mq_xl.matches);
const on_xl = () => (xl.value = mq_xl.matches);
mq_xl.addEventListener("change", on_xl);
onBeforeUnmount(() => mq_xl.removeEventListener("change", on_xl));
const insight_row = ref(null);
watch(
	() => form.value?.items.length,
	() => {
		if (insight_row.value && !form.value?.items.includes(insight_row.value)) insight_row.value = null;
	}
);

// แถวที่เปิดรายละเอียด (ปุ่มปากกา)
const detail_row = ref(null);

const search_payment_terms = (txt) => call("frappe.desk.search.search_link", {
	doctype: "Payment Terms Template",
	reference_doctype: config.doctype,
	link_fieldname: "payment_terms_template",
	txt,
});
const search_signatures = (txt) => call("consbiz.site_docs.search_signatures", { txt });
const search_approvers = (txt) => call("consbiz.doc_approval.search_approvers", { kind, txt });

function fill_rows(field, value) {
	if (value) form.value.items.forEach((row) => (row[field] = value));
}

function field_error(field) {
	return show_errors.value && field.required && !form.value[field.field] ? `ใส่${field.label}` : "";
}

function row_error(row) {
	if (!(Number(row.qty) > 0)) return "ใส่จำนวนมากกว่า 0";
	return "";
}

async function search_parties(txt) {
	return call("consbiz.site_docs.search_parties", { kind, txt, company: form.value.company });
}

function search_cost_centers(txt) {
	return call("consbiz.site_docs.search_cost_centers", { txt, company: form.value.company });
}

function search_warehouses(txt) {
	return call("consbiz.site_docs.search_warehouses", { txt, company: form.value.company });
}

function select_warehouse(option) {
	form.value.set_warehouse = option?.value ?? null;
	form.value.delivery = option?.delivery;
}

// ส่งออกรายการเป็นไฟล์ที่เปิดใน Excel ได้ (CSV UTF-8 มี BOM ให้ภาษาไทยไม่เพี้ยน)
function export_items() {
	const d = form.value;
	const head = ["#", "รหัส", "รายการ", "จำนวน", "หน่วย", "หน่วยละ", "เป็นเงิน"];
	if (row_date.value.field) head.push(row_date.value.label);
	const rows = d.items.filter((it) => it.item_code).map((it, i) => {
		const r = [i + 1, it.item_code, it.item_name || "", it.qty, it.uom, it.rate, (Number(it.qty) || 0) * (Number(it.rate) || 0)];
		if (row_date.value.field) r.push(it[row_date.value.field] || "");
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
	a.download = `${is_new ? config.label : params.name}.csv`;
	a.click();
	setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// ---------------------------------------------------------------- บันทึก

function form_error() {
	if (party_field && !form.value[party_field]) return `เลือก${config.party}`;
	const missing = fields.value.find((f) => f.required && !form.value[f.field]);
	if (missing) return `ใส่${missing.label}`;
	const lines = form.value.items.filter((r) => r.item_code);
	if (!lines.length) return "เพิ่มรายการอย่างน้อย 1 รายการ";
	const bad = lines.find(row_error);
	if (bad) return `${bad.item_name || bad.item_code}: ${row_error(bad)}`;
	return "";
}

function ask_submit() {
	const error = form_error();
	if (error) {
		show_errors.value = true;
		return toast(error, "error");
	}
	confirm.value = true;
}

// หัวฟอร์ม: หน้านี้ = ร่าง ขั้นเดียวคือบันทึก แล้วยืนยันที่หน้าดูเอกสาร (ไม่ข้ามขั้น)
// ดึงรายการจากเอกสาร (ใบสั่งซื้อ) = ปุ่มรองทางซ้ายของบันทึก
const form_actions = computed(() =>
	step_actions({
		stage: "draft",
		is_new: true,
		save: () => save(0),
		extra: pull_options.length
			? [{ key: "pull", label: "ดึงรายการจาก", icon: "inbox", title: "ดึงรายการจากใบขอซื้อ หรือใบเสนอราคาผู้ขาย", run: open_pull }]
			: [],
	})
);

async function save(submit) {
	const error = form_error();
	if (error) {
		show_errors.value = true;
		return toast(error, "error");
	}
	saving.value = true;
	try {
		const result = await post("consbiz.site_docs.save_doc", { kind, data: payload(), submit });
		if (from_plan) clear_plan_request();
		try {
			localStorage.removeItem(draft_key);
		} catch {
			/* ไม่มีร่าง */
		}
		confirm.value = false;
		reload_summary();
		await celebrate(submit ? `ส่ง${config.label}แล้ว` : "บันทึกร่างแล้ว", result.name);
		go_doc(kind, "doc", { name: result.name }, { replace: true });
	} catch (err) {
		show_error(err);
	} finally {
		saving.value = false;
	}
}

load();
</script>
