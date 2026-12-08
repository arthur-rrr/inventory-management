# Migration guide

Detail behind Steps 1 to 5 of SKILL.md. Read it before Step 4.

## Contents
- Order of edits and batch sizes
- Nearest-token mappings
- Pitfalls
- Light sidebar variant

## Order of edits and batch sizes

Work in small batches and build after each one, so a regression points at a handful of files:

1. **Foundations and shell:** `tokens.css`, the entry import, the shell grid in the root component, the new sidebar component, the nav label key.
2. **Utilities, filters, layers:** relocate header controls, convert the filter bar to a toolbar, move every modal and popover onto the z-index scale.
3. **Views:** two views per batch. Apply the scoped-duplicate rule and the token swaps.
4. **Optional (Tier 2):** modal consolidation and per-view tile variants, only if the user opted in.

After each batch run the build, then re-screenshot only the routes the batch could have affected.

## Nearest-token mappings

Colors (Tailwind slate and blue are the common case; for other palettes map by role, not by hex):

| Literal | Token |
|---|---|
| `#f8fafc` | `--color-slate-50` (usually `--color-bg`) |
| `#f1f5f9` | `--color-slate-100` |
| `#e2e8f0` | `--color-border` |
| `#cbd5e1` | `--color-border-strong` |
| `#94a3b8` | `--color-slate-400` |
| `#64748b` | `--color-text-muted` |
| `#475569`, `#334155` | `--color-slate-600`, `--color-slate-700` |
| `#1e293b` | `--color-text` |
| `#0f172a` | `--color-heading` |
| `#2563eb`, `#3b82f6` | `--color-primary` (hover: `--color-primary-hover`, tint: `--color-primary-soft`) |
| greens, ambers, reds | the matching `--color-success`, `--color-warning`, `--color-danger` and their `-soft` / `-text` pairs |

Radii: 3px and 4px to `--radius-sm`; 6px to `--radius-sm`; 8px and 10px to `--radius-md`; 12px and larger to `--radius-lg`; `50%` and 9999px to `--radius-full` where the element is a circle or pill.

Shadows: a faint one-line shadow to `--shadow-xs` or `--shadow-sm`; a hover lift to `--shadow-md`; modals and popovers to `--shadow-lg`.

Spacing (rem to token): 0.25 to `--space-1`, 0.5 to `--space-2`, 0.75 to `--space-3`, 1 to `--space-4`, 1.25 to `--space-5`, 1.5 to `--space-6`, 2 to `--space-8`, 2.5 to `--space-10`, 3 to `--space-12`. Odd values (0.313, 0.4, 0.625, 0.875) round to the nearest step; a shift of 2px or less is acceptable and is the point of the exercise.

Font sizes: map to the nearest of `--text-xs` through `--text-3xl`. Many near-identical sizes (0.813, 0.875, 0.938, 0.95) collapse into `--text-sm` and `--text-base`.

Z-index: every value becomes a `--z-*` token. Typical mapping: sticky bars to `--z-sticky`, sidebar to `--z-sidebar`, popovers to `--z-dropdown`, modal and drawer backdrops to `--z-overlay`, the drawer panel to `--z-drawer`, modals to `--z-modal`.

## Pitfalls

- **Scoped specificity.** See Step 4: extracting a global rule does not override a scoped duplicate. Search for the class name across all components before assuming a global edit took effect.
- **Sticky offsets coupled to the nav.** `top: 70px` on a filter bar was tuned to the old nav height. Replace with `var(--topbar-h)`; grep for `top:` next to `position: sticky` and `position: fixed`.
- **z-index tangles.** Values like 90, 100, 1000 and 2000 scattered across files make layering a guess. Move every one onto the scale. A popover inside a sticky element lives in that element's stacking context, so its own z-index only competes with its siblings; give the sidebar its own `--z-sidebar` so its popovers beat sticky toolbars in the content.
- **Popover clipping.** An absolutely positioned dropdown inside any ancestor with `overflow: auto` or `hidden` is clipped. Keep popover triggers outside scrolling regions (the sidebar footer pattern), or position the dropdown relative to a non-clipping ancestor. Tables with `overflow-x: auto` and row-level dropdowns are the common offender.
- **Popover direction.** Top-bar dropdowns open downward and right-aligned. At the bottom-left of a sidebar they must open upward and left-aligned, or they fall off the screen.
- **Fixed widths.** `table-layout: fixed` with pixel columns, `minmax(450px, 1fr)` grids and fixed two-column grids break at 390px. Use `minmax(min(100%, Npx), 1fr)` and collapse fixed grids below the breakpoint.
- **Hard-coded light colors fighting the dark sidebar.** Components moved into the sidebar footer (language switcher, profile button) often carry white backgrounds and light borders. Restyle their triggers with `--sidebar-*` tokens; their popovers can stay light surface cards.
- **Active link semantics.** A prefix-matching active class marks the root route active on every page. Use exact matching for the root and let the router set `aria-current`.
- **Long labels.** Translated labels (Japanese, German) can overflow a 248px sidebar. Use `text-overflow: ellipsis` with a `title` attribute on the link rather than shrinking the font.
- **Charts.** Series colors are data. Leave them, but make sure the card around them uses tokens, and give SVG charts `viewBox` so they scale.
- **Gradients and one-off accent colors** (for example a purple used by a single feature) usually come from a copied snippet. Replace with the primary unless the project documents them as brand.
- **Mixed component styles.** Do not convert existing Options API components to `<script setup>` as part of a redesign. New components use `<script setup>`.

## Light sidebar variant

Change only the Sidebar block in `tokens.css`:

```css
--sidebar-bg: #ffffff;
--sidebar-fg: var(--color-slate-600);
--sidebar-fg-muted: var(--color-slate-500);
--sidebar-hover: var(--color-slate-100);
--sidebar-active-bg: var(--color-primary-soft);
--sidebar-active-fg: var(--color-primary);
--sidebar-border: var(--color-border);
```

Add a right border to the sidebar in this variant so it separates from the content area.
