# ConsERP framework (shared code of all app bundles)

Changes in `shared/` affect every app: check every app each time. Visual rules: `DESIGN.md`.

## Apps and URLs (plan agreed 2026-11-06)

One Frappe app `consbiz`, screens split by user group/device. Screens wrap ERPNext/HRMS DocTypes; do not write new systems.

| URL | Users | Content |
|---|---|---|
| `/conserp` | site staff (mobile) | work control, store, plan, resources, finance, purchase requests + status |
| `/conserp/purchase`, `/conserp/sales`, ... | office (large screen) | purchase, sales, accounting (payments, VAT, WHT, tax reports, retention (2026-11-15: in accounting + own menu in sales/purchase)), saraban, subcontract. Daily labour is under the admin group |
| `/conserp/self` | every employee | Self Service: overview (check-in + calendar), leave, shift booking + team table, advances, payslips + approvals (replaces old `/hr-app` plan) |
| `/contractor` | subcontractors (outsiders) | own agreements/claims, draft claims with photos, submit for review; separate API, permission checked on every request |

- Never use `/me` (Frappe My Account), `/hr/...` (HRMS Roster), `/hrms` (HRMS ESS).
- Users see one app, "ConsERP" (2026-11-08): one PWA `site_app/manifest.webmanifest` (scope `/conserp`, start_url `/conserp/desktop`,
  id `/site` kept from the old app, never change it). After editing the manifest bump `?v=` on its link in `www/*.html` (`/assets` is cached 12 h).
- Every www page of the app links this manifest. Icon = `public/images/logo.png` (generates `conserp-round-*.png` (rounded) + `conserp-maskable.png`
  (full bleed, Android crops), `logo-96.png`). Changing the image requires a new file name, because Chrome caches icons by URL in `public/site_app/`.
- Every section of every app is at `/conserp/<section>` (every bundle `base: "/conserp"`). The server picks the bundle by section name (`website_route_rules`):
  site + office = one bundle (`site_app.bundle.js` in `www/site.html`, merged 2026-11-17); Self Service = `www/self.html` (`_SELF_SECTIONS`).
  Section names and view names must be unique across a bundle (`go(view)` finds the section via `ROUTES`).
- Login = our own page `/conserp/login` (`www/conserp_login.html/.py`, route first in `website_route_rules`, 2026-12-13): inside the PWA scope, so no browser bar over the app.
  Plain HTML + JS (no bundle) posting to Frappe `/api/method/login`; Guest on `www/site.py` / `self.py`, session expiry (`api.js`) and logout all go there.
  `redirect-to` passes `safe_target` (local paths only, tested in `consbiz/test_conserp_login.py`). Not yet: OTP/2FA, LDAP/social login, password reset
  (page tells the user to contact the admin). `www/contractor.py` still uses Frappe `/login` (outsiders, not part of the PWA).
- Staff app = second PWA `/staff` (same pages as `/conserp/self`): see `self_app/AGENTS.md`. Never hard-code `/conserp/login` or the service worker scope: use `shared/staff.js`.
- Old URLs `/site`, `/office`, `/conserp/office`, `/store`, `/conserp/admin` (→ `labour`) redirect (`website_redirects`, first match wins).
- Entry from desk: Desktop Icon "ConsERP" (`consbiz/desktop_icon/conserp.json`, External → /conserp/desktop) and "ConsOffice" (`consoffice.json` → /conserp/purchase,
  patch `add_consoffice_to_desktop_layouts`). Users with their own Desktop Layout only see new icons that are in their layout (patch `add_conserp_to_desktop_layouts`).
- Frappe build has no code splitting. Bundles were split per app group (2026-11-08), then site + office merged into one (2026-11-17:
  switching groups used to reload the page; production gzip 430 KB from 311 KB). Self Service and contractor stay separate bundles; the approval inbox joined the main bundle on 2026-12-25.

## Code layout

- `AppShell.vue` (Dock, bottom bar, project picker, toast), `api.js` (API calls, router, state, formatting),
  `app.js` (`configure()` per-app values: base, storage, sections, routes, views, summary_api), `components/`, `docs/` (purchase/sales docs, `kinds.js` = DOC_KINDS),
  `style.css` (entry manifest importing `@layer` modules in `styles/00-layers.css`–`12-width-overrides.css`, classes `ss-`; keep `00-layers.css` first so esbuild declares `@layer tokens, base, app, overrides;` before rules).
- Each app = `<app>.bundle.js` that calls `configure()` then mounts `AppShell`. Never read `app` at module load time (imports run before configure).
- No desk: API via own fetch (`api.js`). A request aborted by leaving the page (e.g. switching to another bundle's section) is a silent error (`silent`),
  not "เชื่อมต่อเซิร์ฟเวอร์ไม่ได้". Own router: `<base>/<section>/<view>/<params>`; a section's main page has no `<view>` in the URL, params follow the section.
- CSS must be `@import`ed in the `<style>` of `AppShell.vue` (Frappe only embeds CSS that comes from .vue; importing .css directly deletes the JS file at build).
- Never name CSS classes/ids with ad-blocker words: prefix `ad-`/`ads-`/`advert`, `banner`, `sponsor`, `promo`, `popup-ad` etc.
  Cosmetic filters (EasyList in uBlock/AdBlock) hide them, so the page renders blank only for users with a blocker
  (2026-12-19: the labour advance detail used `ad-*`, empty in the user's Chrome, fine in another browser; renamed `lav-*`).
- Never put a root-level comment in `<template>` (next to the root element). Put it above `<template>` or inside the element.
  The `--production` build counts the comment as a root, so class/attrs from the parent (e.g. `ss-view`) are lost; dev builds don't show it.
  It once made the purchase/sales home wider than the screen with long project names.
- Page bottom bars / floating buttons must `<Teleport to="#ss-layer">` (during view transitions the view has a transform that breaks position: fixed).
- Never pass Vue reactive objects to `history.pushState/replaceState` (cannot be cloned; app hangs).
- PDF viewer in the app (`PdfViewer.vue`) renders with PDF.js from `public/js/lib/pdfjs/` (mobile can't show PDF in an iframe), loaded on first use.
  `HtmlViewer.vue` = iframe viewer for HTML documents (sharp at any zoom, prints the iframe).
- Inputs: `SelectBox.vue` / `DateInput.vue` (Buddhist-era calendar) — never native `<select>` / `<input type="date">`.
  Money: `MoneyInput.vue` (shows 1,234.50, raw number while focused). Item rich text (Quill HTML): show with `RichText.vue`, edit with `RichEditor.vue`.
  HTML from desk must go through `sanitize_html` (api.js) before `v-html` every time (strips `span.ql-ui`; Quill 2 uses `li[data-list]` for ordered vs bullet).
- `LiveCamera.vue` = live camera capture (getUserMedia, no file picker).
- Confirmations = `await ask(message, { title, note, ok, cancel, danger })` from `api.js` (Promise<boolean>, `components/ConfirmDialog.vue` mounted once in AppShell,
  queue `state.asks`, z-index 85 above sheets). Never use `window.confirm` (browser box, no app styling, shows the domain). Leave guards may return its promise.

## Shell, navigation and sections

- Desktop (home) = special section `desktop` that `configure()` adds to every app (`components/Desktop.vue`, no project needed) =
  app icons only, centred, grouped (`ModuleGrid home`, 2026-12-11).
- Section name/icon/colour of every app: `modules.js` (`MODULE_META`) only; sections.js files read from it.
- Sections the user may open across all apps = `site_app.app_modules` → `boot.modules`. Sections of apps in the same bundle
  (`app.section_apps`, `local_apps()` in app.js) switch in-page; other apps (self) are links.
- Visible sections by permission (`site_app.boot_data` → `sections`). Switching: mobile = grid of all apps' sections (`SectionLauncher.vue` → `ModuleGrid.vue`)
  opened from the leftmost `TopBar.vue` button. Home/section grids = icon + name (description in tooltip).
- Sidebar (`.ss-rail`) sits under the top bar from 768px, shows this group's sections by permission (home shows all groups); collapsed 56px or expanded 220px on touch and mouse.
  Button `.ss-rail-toggle` remembers state locally; `html[data-side]` sets `--ss-side` for content and sheets. Dock collapsed/expanded is one value for all bundles (`consbiz.conserp.sidebar`).
- In-section menu: `SectionTabs.vue` (data from AppShell `section_nav`); overflow items go under "…"; mobile uses the bottom menu.
- Menu groups work in every section: `section.groups` + `tab.group`. Top/bottom bar = one slot per group (opens the group's last page).
  Group items = dropdown of the group slot in the top bar (`SectionTabs.vue`, 2026-11-18) / bottom sheet when tapping the group in the mobile bottom bar (`group_sheet` in AppShell).
- Switching section opens its last menu (`state.last_tab`). Summaries are per section in `state.summaries`; a `lazy` section's summary loads only when opened.
- Project/company picker and avatar are in `TopBar.vue`; mobile has a full-width scope row under the top bar. View/form pages never switch project mid-way.
- Site sections require a project. Office sections (`filter_sections`) use the project as a filter (`app.project_filter` = getter by open section, `is_filter_section`).
  One selected project shared by all sections. `configure({ no_project: true })` = AppShell neither loads nor shows projects.
- Global search = `GlobalSearch.vue` from TopBar or Ctrl/⌘+K, API `site_app.global_search` limited by permissions, results open via `open_document`.
- Keyboard shortcuts (`shortcuts.js`, `app.shortcuts`): lists `/` search, `n` new, `j`/`k` move row; view pages `e` edit, `p` PDF, `i` info panel;
  `?` = shortcut sheet (`ShortcutHelp.vue`, also in avatar menu). `SHORTCUT_GROUPS` must match each page's `use_shortcuts`.
- Tooltips everywhere = `components/AppTooltip.vue` (mounted once in AppShell); pages just write `title`.
- Right sidebar of view pages is separate from content, toggled from TopBar: ≥1480 stays open (`html[data-rside]` → `--ss-rside` pushes content/bottom bar, remembered locally); smaller = overlays (z-index below sheets).

## Permissions on screens

- Menu = `tab.when(boot)` (read permission `boot.can.view_*` / `boot.docs.<kind>.read`; opening by direct URL falls back to the section main page).
- Create/send/export buttons = `boot.can.*` / `can_doc(kind, ptype)` (`site_docs.doc_permissions`); per-document buttons = `can_*` from the server.
  No permission = not shown (not disabled). The API always re-checks. New menus/buttons must be tied to a permission.
- Sections that need a project (all site sections, office `labour`) are hidden without Project read (`site_sections` / `office_sections`);
  `get_projects` then returns [] (never throws, every page load calls it) and the TopBar project filter hides (`boot.can.project`).
  A section shown must open without a permission error: check every API its first page calls.
- Desk Desktop icons "ConsERP"/"ConsOffice" (App type, Frappe only checks ERPNext access) are removed by `boot_session` →
  `site_app.hide_desktop_icons` when the user has no section in that app (`DESKTOP_ICON_APPS`). New consbiz App icons go there too.
- Delete in app: `await ask(..., { danger: true })` (`components/ConfirmDialog.vue`) + `store_app.can_delete` / `delete_document` (draft or cancelled + delete permission; `DeleteSheet.vue` is deprecated and being consolidated into `ConfirmDialog`). New document kinds with a view page must send `can_delete`.

## Settings (2026-12-16)

- Topics live in `settings_pages.js`. Two separate sets:
  - "บัญชีของฉัน" = avatar menu (`PERSONAL`, everyone): profile (`settings/ProfileSettings.vue`, name via `site_app.update_my_profile` + Frappe `update_password`),
    appearance (`AppearanceSettings.vue`, colour mode `theme.js` + script in `www/*.html`). No system settings here.
  - "ตั้งค่าระบบ" = per section (`MODULE`, read through `module_topics(section)`), System Manager only (`boot.can.settings`; `module_topics` returns [] for others). Two entries, same topics:
    ⋯ menu of the section's `ListHead` ("ตั้งค่าระบบ<หมวด>", own section only, `SettingsDialog.vue`, AppShell provides `module_settings`), and
    the system settings page `/conserp/settings[/<section>/<topic>]` (`settings/SystemSettings.vue`, special section `SETTINGS` in modules.js, site bundle only;
    button at the end of the rail, on mobile at the end of `SectionLauncher`; Self Service links to it). One page per section, never all in one page.
- Never put a settings button in the TopBar or on the home page. `section.settings` / `groups[].settings` = topic opened first from ⋯.
- Every section gets a "สิทธิ์การใช้งาน" topic automatically = `settings/PermissionSettings.vue` (`module` = "app:section") + `consbiz/app_settings.py` (wraps Frappe Custom DocPerm).
  Section documents are listed in `MODULES` there; new sections/documents must be added.
  Switches are optimistic: flip on screen at once (client mirrors `REQUIRES`/`DEPENDENTS`), save in a queue per Role+DocType,
  `set_role_permission` returns only that DocType's rules (`doctype_rules`); a failed save reloads the Role (`get_role_rules`). Keep both dependency maps in step.
- Write endpoints of print formats, approvals and HR settings also require System Manager (`EDIT_ROLES`, `MANAGER_ROLES`). Labour accounts and contract templates use DocType permissions.
- Dark mode in CSS = `:where([data-theme="dark"])`; never `@media (prefers-color-scheme: dark)`.
  In `<style scoped>` use `[data-theme="dark"] .x` (Vue puts `[data-v]` inside `:where` and nothing matches).

## Document pages and form head

- Every document page (view/create/edit) uses the shared form head `components/FormHead.vue` (title tabs + step buttons + ⋯ menu; mobile buttons go to the bottom bar).
  Buttons come from `step_actions` / `doc_menu` in `form_actions.js` (labels `LABELS`). Never place document buttons in TopBar or the bottom bar yourself. Rules: DESIGN.md "card documents".
- Duplicate = `consbiz/form_actions.py` (`DUPLICATE` = kinds that can be duplicated + extra fields to clear; `boot.duplicate` = kinds the user may create).
  Kinds limited to one per project/period must not be added.
- Step forms ≥1180 = step list on the left (`.ss-wizard`) with step summaries (`step_hint`), one task per row, Ctrl/⌘+Enter = next/submit.
  Form layouts on tablet/desktop use container queries (`.ss-step-body`) on form width, not screen width.
- Mouse screens (`hover: hover` + `pointer: fine`): shorter inputs with borders; touch keeps large controls; bottom bar buttons right-aligned.

## Lists and states

- List header = `ListHead` + `StatusTabs`; the next row has search, filters and combined filter (`use_overflow_row`); mobile uses a sheet for filters.
- List pages of sections (and KindList) = ListHead + `components/ListCard.vue` (one card fitting the screen, see DESIGN.md).
- Empty = `Empty.vue` + follow-up button (clear search/filter or create, by permission). Load failure = `LoadError.vue` (retry); never show it as "ไม่มีรายการ".
  Failed summary numbers = `state.summary_failed[section]`.

## Layout

- Sizes/colours of top bar, sidebar, bottom bar and controls: DESIGN.md, using shared CSS sizes.
- All font sizes are `--ss-fs*` variables in `:root` of `styles/01-tokens.css` only (touch: content 13px / mouse: 12px, small 11px). No raw px,
  except the `plan-edit` Gantt table (11px, time header 10px).
- One primary colour for all sections (2026-12-10, DESIGN.md). `data-section` on `<html>` is still set but not used for colour.
- Responsive, 3 sizes: mobile = bottom menu bar; ≥768 = left icon bar + sheets as centred dialogs; ≥1180 = sidebar + split forms (`.ss-split`).
  Use the full screen: wider screens get more columns (auto-fill) instead of stretching cards; cards in a list have equal height (`grid-auto-rows: 1fr`).

## Install prompt (2026-11-25, `install.js`)

- Card on home (`InstallCard.vue`, dismissible, remembered locally) + avatar menu "ติดตั้งแอป".
  Android/desktop = `beforeinstallprompt` (`www/*.html` store it at `window.__consbiz_install` before the bundle loads).
  iPhone = sheet explaining Add to Home Screen (`InstallHelp.vue` in AppShell). Hidden when opened from the installed app or a page without the manifest.

## Notifications and Web Push (2026-11-25, not via LINE)

- Bell = `NotificationBell.vue`; `notifications.js` maps documents to app pages (`APP_PAGES`, may list several pages; first one the user can open wins).
- `consbiz/web_push.py` + `push.js`: every Notification Log → push to every device the user enabled (doc_events `after_insert` → queue `short`).
  Enable/disable/test per device at the bottom of the bell panel. Stored in DocType `Push Subscription` (404/410 or 5 failures in a row = deleted).
  Needs `pywebpush` (`pyproject.toml`; production runs `bench setup requirements` before migrate).
- VAPID keys are generated on first use and kept in site_config (`consbiz_vapid_private` / `_public`, never commit). Pass them to pywebpush as a `Vapid` object (PEM text doesn't work).
  Never log errors with traceback (Error Log stores locals; the key would leak).
- Service worker = `/api/method/consbiz.web_push.service_worker` (header `Service-Worker-Allowed: /conserp/`, scope `/conserp/`, caches `GET /assets/consbiz/` only — never `/api/method/`).
  Tapping a notification = `/conserp/desktop?notif=<log>` (`notifications.js` reads the query at module load because the router drops queries). Requires HTTPS.
- iPhone/iPad only on iOS 16.4+ opened from the home-screen icon (status `install` explains). Headless Chromium cannot test real push (permission always denied).

## Approvals (shared UI)

- Each module approves on its own pages when the user has permission, using `approvals/ApprovalSheet.vue` + `approvals/kinds.js` (KINDS/MODULES/`find_pending`).
  The inbox that collects them is in `public/js/self_app/AGENTS.md`.
- Photos open in `components/ImageViewer.vue` (full screen in the app, uses the `.ss-pdf` shell, prev/next, swipe, tap to zoom). Never open photos with `target="_blank"`.
- Times use `components/TimeInput.vue` (two scrolling columns: hours 0–23 and minutes 0–59, same popover as `DateInput`); never `<input type="time">`. Step forms may show the steps as header tabs on wide screens (`ReportForm.vue`: `ss-wizard--tabs`, tabs through `FormHead` `:tabs`) instead of the left rail.

## New mobile look (trial, 2026-12-22, `shared/mobile/`)

- `lab_on` (`mobile/lab.js`) = switch on this device (`consbiz.lab.mobile`) + width <768 + section in `LAB_SECTIONS`. It sets `html[data-lab]`; all CSS is in
  `styles/13-mobile-lab.css` (classes `m-`). Everything else must look unchanged when it is off. Visual rules: DESIGN.md "มือถือแบบใหม่".
- `TopBar.vue` / `AppShell.vue` / `DocList.vue` / `DocsHome.vue` branch on `lab_on`; list state and filters stay in `DocList.vue`, `DocListMobile.vue` only renders.
- Server: extra list tabs = `DOCS[kind]["tabs"]`, VAT sums with `get_docs(detail=1)`, dashboard = `site_docs.get_purchase_dashboard`.
- Status bar colour = page background (`PAGE` in `lab.js`, same values as `--ss-bg` in the CSS). The manifest must NOT have `theme_color`:
  Chrome locks an installed app's Android navigation bar to that one colour in both modes (`WebappIntentDataProvider.getNavigationBarColor`; the manifest has
  no dark variant). Without it the bar uses the device's own light/dark colour, which matches
  `--ss-surface`, not the page background (seen on the user's phone), and a page cannot set it. So the bottom menu is docked in `--ss-surface` to blend with it.
  The value is baked in at install, so test by reinstalling. Bump the manifest `?v=` after editing it.
- Generic lists: `KindList.vue` renders `mobile/KindListMobile.vue` on `lab_on`; optional per kind: `summary(rows)` (top card), `alert_tab`, `fab_label`.
- Home (section `desktop`): `Desktop.vue` renders `mobile/HomeMobile.vue` on `lab_on`. Only the main bundle has the data, so Home opened from the Self Service
  bundle reloads `/conserp/desktop`. "รอคุณทำ" rows are the `TODO` table in `mobile/home.js`: counts come from `state.summaries` (already loaded for menu badges),
  `self` is fetched by `HomeMobile.vue` (other bundle). New kind of waiting work = one row there. Failed summaries show a retry strip, never "ไม่มีงานค้าง".
- Shortcuts: every menu the user can open (`tab.when`) + create actions, keys `page/<view>`, `new/<kind>`, `self/<page>`, `module/<section>`. Saved per user as the default
  `consbiz_home_shortcuts` (`site_app.save_home_shortcuts`, max 4; null = role default). Never rename keys; keys the user can no longer open are skipped.
- Document view: `DocView.vue` keeps data, saving, sheets and actions; `mobile/DocViewMobile.vue` only renders (one `m` object). The bar is cut to 1 soft + 1 main
  action in `mobile_bar` (`SECOND` = priority), the rest goes to ⋯. Status pill text comes from `mobile/doc_note.js` (list and view).
- `mobile/DocSumBar.vue` is the bottom bar of both view (`stacked`: total on its own line above the buttons) and form; the view shows the total nowhere else.
- Document form: `DocForm.vue` is unchanged in fields and saving; on `lab_on` the `FormHead` bar is replaced by `mobile/DocSumBar.vue` (running total, expandable
  summary, save) and "ดึงรายการจาก" moves under the items.
- "รับของ" on a PO opens `receive-form/<doctype>/<name>/<project>`: the project is the PO's own, not the one selected in the app (goods go to that project's warehouse).
  The button needs `boot.can.receive`, the store section and a project on the PO.
- No pictures (user rejected illustrations 2026-12-22). No line patterns either (rejected the same day): gradients only.

## Shell behaviour and checks

- Scrollbars on mouse screens: native ones are hidden in `styles/02-base.css`; `overlay_scroll.js` (installed by AppShell) draws one floating thumb per axis for
  whichever box is scrolled or hovered. Boxes under 80px get none. Exception: `.pl-grid-bar` (planner) is itself a scrollbar and stays native.

- Sidebar lists every permitted section by group (same for the mobile home button). Expand/collapse animates `--ss-side` (`@property` `<length>`, 0.24s)
  so sidebar, content and top bar move together; labels and group headings fade after. Buttons are 40px high, left aligned in both states.
- Colour mode (device / light / dark) is chosen at avatar → บัญชีของฉัน → การแสดงผล.
- System settings are for admins only: a section's settings are in the ⋯ menu of its list header, all of them on the "ตั้งค่าระบบ" page at the end of the sidebar
  (one page per section). No settings button on the top bar or home. Personal settings are under avatar → บัญชีของฉัน. Global search is ⌘K / Ctrl+K.
- After changing `shared/`, check office, site and Self Service at 1440 / 900 / 390px, both colour modes, and with touch.
  After a large UI change run `/impeccable critique` again.
