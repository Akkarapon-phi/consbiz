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
- Menu counts: letters waiting for this user (`to_approve`) and transmittals to send (`to_send`).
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
