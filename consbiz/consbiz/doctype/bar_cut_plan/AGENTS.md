# Bar cut plans

## DocType

- `Bar Cut Plan` uses `Rebar Type` and `Bar Shape` (length formula + SVG). The optimizer is `optimizer.py` in this folder.
- Dimensions A-F, R (mm), N (turns), T (degrees). Formulas may use `sqrt` and `sin`/`cos`/`tan` (degrees).
- Standard data seeded by patches `seed_bar_cut_masters`, `seed_more_bar_shapes`, `seed_more_rebar_types` (skip existing). Shape codes are not BS 8666 codes.
  Seeds are also called from `consbiz/install.py`.
- Weight per metre uses nominal mass from TIS 20/24 (`rebar_type.nominal_mass`).

## Site app (menu "ตัดเหล็ก" in work control, `/conserp/work/rebar`, 2026-11-15)

- API `consbiz/bar_cut_app.py`; pages `site_app/views/work/Rebar.vue` (list by project) + `RebarPlan.vue` (tabs cut list / cut result / settings); helper `rebar.js`.
- Cut lengths and cutting are computed in the Bar Cut Plan validate as before. The app sends `INPUT`/`ITEM`/`STOCK`, then "คำนวณและบันทึก"; results always come from the server.
  Cut length before adding a row = `preview` (same function as the desk dialog).
- Add bar = 2-step sheet: pick a shape from pictures (first row; later rows reuse it, "เปลี่ยนรูปทรง" to change), then enter dimensions.
  Bar Shape SVG is shown with `shape_svg` in rebar.js (strip script/on* before v-html; dimension labels match `bar_cut_plan.js` / `.py`).
- Permissions `boot.can.bar_cut` / `bar_cut_write`. Plans without a project don't appear in the app.
