# ConsERP office sections (`/conserp/purchase`, `/conserp/sales`, ... large screens)

`public/js/office_app/`; `sections.js` exports `PARENT_TAB` / `KIND_PAGES` / `SUMMARY_API`, which `site_app.bundle.js` merges in (one bundle with the site app).
Framework: `shared/AGENTS.md`. Purchase/sales documents: `shared/docs/AGENTS.md`. Each `views/<section>/` may have its own AGENTS.md.

- Boot = `site_app.boot_data` (site sections `site_sections` + office `office_sections`; office data `add_office_boot`; `office_boot_data` is the old name).
- Office sections do not force a project (`app.project_filter`): the project is a filter (`ProjectFilter.vue`, empty = all projects)
  + company picker at the top of the sidebar (`state.company`, `boot.companies`). The office overview page is no longer used.
- Generic list page `views/common/KindList.vue` (saraban, subcontract, retention, HR docs, master, accounting). Kinds are collected in `common/kinds.js`
  (api, boot, open, create, `create_label` (create button label if different from the list name), date/amount columns, status tabs).
- Document pages highlight their list menu via `params.kind` (`kind_pages`).
- Section `labour` pages are wrapped with `needs_project` (`shared/components/needs_project.js`): no project selected = project picker button.
- BOQ section (`views/boq/`): see `consbiz/consbiz/doctype/construction_management/AGENTS.md`.
