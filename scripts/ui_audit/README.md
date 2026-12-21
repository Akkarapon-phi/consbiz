# ConsERP UI audit

Run from the repository root, using Node.js. The measurement and inventory scripts have no dependencies:

```sh
node scripts/ui_audit/measure.mjs
node scripts/ui_audit/inventory.mjs
node scripts/ui_audit/measure.mjs --check
node scripts/ui_audit/check_rules.mjs
```

Generated reports are in `scripts/ui_audit/out/`, which is ignored because screenshots and reports can contain sensitive data. `measure.json` contains per-file counts, totals and shared CSS value frequencies; `measure.md` ranks files by the sum of style blocks, inline styles, hex colors, px font sizes and raw tables. Component counts are informational and are free to grow as pages migrate. Frozen legacy Desk apps (`construction_management/`, `project_dashboard/`) are excluded from `measure.mjs` Soft (C) totals per `DESIGN.md`. Counts are lexical estimates, not a Vue or CSS parser: review results in context. CSS values containing `var(--...)` are marked variable, even when mixed with literals. The baseline captures the working tree at creation; update it deliberately after reviewing an accepted change. `--check` fails only when any of the 5 problem totals (`style_blocks`, `inline_style`, `hex_colors`, `px_font_size`, `raw_tables`) increase.

`inventory.mjs` also refreshes measurements. It evaluates the local route and view registries in an isolated VM with stubbed application state, without executing application imports. Patterns use component tags and simple CSS/name clues in the route component itself; they do not follow child component trees. A route may have different patterns in different states. Paths include explicit view names; section roots can select a different home based on permissions. Route parameters other than known document identifiers are treated as optional; inspect the inventory before screenshotting. Contractor home can use an alternate view when linked to an agreement.

To capture screenshots, install Playwright globally with its Chromium browser, generate the inventory, then provide a site origin and credentials via environment variables (never put credentials in files or command arguments):

```sh
export UI_AUDIT_USER='your user'
read -rs UI_AUDIT_PASSWORD; export UI_AUDIT_PASSWORD
node scripts/ui_audit/shots.mjs --base https://your-site.example
unset UI_AUDIT_USER UI_AUDIT_PASSWORD
```

The script logs in via Frappe, captures 390, 820 and 1440 px widths at device scale 1, and creates contact sheets in `out/contact/`. It skips routes needing document identifiers and records skips and failures in `out/shots-report.txt`. Permissions, project selection, redirects, session state, and empty data affect what is visible; manually review captures for access-denied pages and ensure the account can access the intended sections. Contractor token links and record-specific pages need manual capture. Treat all output as confidential and delete it when no longer needed. The script exits nonzero on capture failures.

## Overflow check (mobile)

`check_overflow.mjs` opens every inventory route that does not need document parameters at 360x780 and 390x844 (mobile emulation, touch, device scale 1), waits for the network to settle, and reports:

- elements whose right edge is more than 1px past the viewport width (elements inside an `overflow-x: auto/scroll` ancestor and hidden offscreen `position: fixed` drawers are excluded);
- `input`, `textarea` and `select` elements with computed font-size below 16px (iOS zooms on focus below 16px).

It uses the same login variables and `--base` origin rule as `shots.mjs`. It sends no screenshots and records only tag and class names, never text content. Run it after `inventory.mjs`:

```sh
export UI_AUDIT_USER='your user'
read -rs UI_AUDIT_PASSWORD; export UI_AUDIT_PASSWORD
node scripts/ui_audit/check_overflow.mjs --base https://your-site.example
unset UI_AUDIT_USER UI_AUDIT_PASSWORD
```

The report is written to `out/overflow-report.txt`. The script exits nonzero when it finds overflowing elements, small inputs, or capture failures. Like the screenshot script, results depend on the account's permissions and data, so review findings in context.
