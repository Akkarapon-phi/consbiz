# Saraban: letters, transmittals, envelopes

App section `saraban` (`/conserp/saraban`, `consbiz/saraban.py`, pages here, 2026-11-14) wraps `Letter In` / `Letter Out` / `Transmittal` / `Envelope`.
Document rules stay in the DocTypes. Desk transmittal script: `public/js/transmittal.js`.

## App

- One kind = one menu. Kind = list page name (`letters-in`, `letters-out`, `transmittals`, `envelopes`) in both `KINDS` of saraban.py and `kinds.js`,
  because view/form pages (`saraban-doc`, `saraban-form`) highlight the menu via `params.kind` (`kind_pages`). Section home = first menu the user can open (getter `home` in sections.js).
- Permission per kind = `boot.saraban` (`boot_permissions`: readable = menu shown, `create` = create button). Section shown when at least one kind is readable (`saraban_kinds`).
- After submit only `after` fields of KINDS are editable: letter out status (`document_status`), transmittal sent date/receiver/received date.
  Cancel is possible in the app; Amend uses desk.
- Letter in: save and register (Submit) → propose for approval (`propose`, users with Role `Approver`) → approver `decide` (decline needs a reason);
  while waiting `withdraw` / `change_approver`. Same steps as desk buttons (`letter_in.js`).
  Approver notified by Assign To (closed on decision, removed on withdraw/change). The approver doesn't need write permission (step permission checked, then saved with ignore_permissions).
- Last step "เสร็จสิ้น" of letters in and out (`DONE`, 2026-12-19): letter in `status`, letter out `document_status` (`STATUS_FIELD`) + `complete_date`.
  Button = `complete(kind, name)`, any writer after submit; letter in not while waiting for approval (approval is optional). Closes the matter (no due/age,
  list tab "เสร็จสิ้น"; approved/answered-but-not-done letters stay open). Letter out: not in `LETTER_OUT_STATUS`, `update_submitted` refuses it, no status edit after.
  Both controllers call `saraban.on_done` in `on_update_after_submit` (so desk works too): sets `complete_date` if empty and deletes every attached File.
  Drafts cannot be done (controller `validate`).
- Attachments of letters in/out (decided 2026-12-19, replaces the earlier "no attachments"): copies for checking while the matter is open, the original is filed elsewhere.
  `SarabanFiles.vue` under the info card shows the selected file in the page (PDF iframe, image; full screen = PdfViewer/ImageViewer). Attach = Frappe `upload_file`
  (write permission), remove = `remove_file(kind, name, file)`; both only before "เสร็จสิ้น". The complete confirm says how many files will be deleted.
- Menu counts: letters waiting for this user (`to_approve`) and transmittals to send (`to_send`); letters in/out also `<kind>_todo` (tasks assigned to me, not yet acknowledged)
  and `<kind>_overdue` (red dot).
- Follow-up of letters in/out (2026-12-19, `TRACKED` in saraban.py, `SarabanFollow.vue` = side column of the view page):
  - `due_date` ("กำหนดตอบกลับ", Allow on Submit, editable after submit via `update_submitted`). `due_left` (days, negative = overdue) is computed in `due_left()` for
    list rows and the view; None when draft, no due date, or the matter is closed (letter in approved/rejected/done, letter out answered/done). Lists have tabs "เลยกำหนด" / "มอบให้ฉัน" (hidden when empty).
  - Assignment = Frappe `ToDo` via `assign_to._add` (`assign_doc`): anyone who can read the document may assign; the assignee must be able to read the DocType (no auto-share).
    The assignee gets the Assign To notification. The assignee ticks "รับทราบ" (`acknowledge` closes only their own ToDo and notifies the assigner). Assigner or a writer can remove open ones.
  - The approval ToDo (description starts with `APPROVAL_TODO`) is a special assignment: excluded from `todos_of`, `todo_filters`, counts, and has no acknowledge tick
    (decided via "พิจารณาอนุมัติ"). While pending it shows as the first row of the assignment list (`approval_of` → `activity.approval`).
    Approval steps go into the timeline as full sentences from Version (`approval_text`: proposed to X / approved / rejected + reason / withdrawn / approver changed / done); letter out done = `done_text`.
  - Timeline also lists file attach/remove (Comment types `Attachment` / `Attachment Removed`). The view page reloads the follow column on every view change.
  - Timeline = created + Version + Comment/Info + assignments/acknowledgements (own Thai text, not Frappe's Assigned comments). Comments via `add_comment` / `delete_comment` (own only).
- Transmittal "ดึงเอกสาร" = `transmittal.get_documents` (via `transmittal_documents`). Envelopes are created from a transmittal via `envelope.make_envelope`
  (`saraban-form/envelopes/new/<transmittal>`). Envelopes print in 3 sizes (`ENVELOPE_FORMATS`: Print Formats `Envelope`, `Envelope DL`, `Envelope 9/125`).

## Transmittal (DocType)

- `Transmittal` (formerly `Transmittal Ext`, patch `merge_transmittals`): one document type for sending to customers / suppliers / the accounting office.
- Rows (`Transmittal List`) reference system documents via `reference_doctype` + `reference_name`, or are typed/imported from Excel (qty = count, amount = money).
- "ดึงเอกสาร" uses `SOURCES` in `transmittal.py` (sales/purchase tax invoices, WHT certificates of thai_tax, SI, PI, Retention Invoice).
  Documents already in a (non-cancelled) transmittal to the same receiver type/party are hidden; different receivers are allowed.
- Status is always computed from dates: Draft / To Send / Sent (`sent_date`) / Received (`received_date`) / Cancelled.
- Source document forms have Create > ใบนำส่งเอกสาร and a banner showing it was sent (`public/js/transmittal.js`; the list must match `SOURCES`).
- `Transmittal Entry` / `Transmittal Note` (sending tax invoices to the accounting office) are retired and deleted; their old tables remain in the database.
