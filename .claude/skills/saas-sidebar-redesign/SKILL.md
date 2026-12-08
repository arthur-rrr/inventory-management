---
name: saas-sidebar-redesign
description: Redesign a Vue 3 app's UI into a modern SaaS-style interface with a vertical left sidebar replacing the top nav, plain-CSS design tokens (color, spacing, radius, shadow, type, z-index), consistent cards, tables, buttons and forms, and a responsive drawer on small screens. Use this skill whenever the user wants to modernize, restyle, reskin or polish a Vue or Vite app, make it look professional or like a SaaS or admin dashboard, move navigation to the side, fix inconsistent spacing or colors across components, or introduce design tokens, even if they never say sidebar or redesign. Adds no dependencies.
---

# SaaS Sidebar Redesign for Vue 3 Apps

Turn a Vue 3 app with a top navigation bar and ad-hoc styling into a coherent, modern SaaS interface: a left sidebar for navigation and utilities, one set of design tokens, and consistent shared components. The work is a visual and structural refactor. The app must behave exactly as before.

## What "done" looks like

- A vertical sidebar (brand, navigation, utilities) replaces the top nav. Page content sits in one column with a consistent page header, and any global filters become a sticky toolbar card.
- One token file drives color, spacing, radius, shadow, type and z-index. The shell and the shared primitives (card, KPI tile, table, badge, button, form control) contain no raw values of their own.
- At 1024px and wider the sidebar is fixed. Below that it becomes an off-canvas drawer opened from a top bar. There is no horizontal page scroll at 390px.
- The build passes, there are no console errors, no logic or routing changed, and no dependencies were added.

## Ground rules, and why

1. **No new dependencies, CDN links or webfonts.** The diff stays reviewable, the app works offline, and nothing new needs a supply-chain review. Icons are inline SVG in one stroke style (24px viewBox, 1.75 stroke, round caps).
2. **No emojis in the UI.** They read as consumer-grade in a business app. If you touch a text glyph used as an icon (a multiplication sign, a play triangle), replace it with SVG.
3. **Do not rewrite logic or templates beyond what the layout needs.** A redesign that also changes behavior cannot be reviewed as a redesign.
4. **Obey the project's own rules.** Read CLAUDE.md, the README and any design docs first. They may fix the palette, require delegating `.vue` edits to a specialist agent, or name preferred tooling. If delegation is required, delegate, and brief every batch completely because the subagent does not see your context: token names, scope tier, what not to touch, and how to verify. If the project names a tool you are not allowed to use, such as an unapproved MCP server, use a headless browser and the build instead, and say so.
5. **Work on a branch and never commit or push unless asked.** Keep before/after screenshots outside the repository: the repo may be public and the screenshots may show real data.
6. **Report pre-existing bugs, do not silently fix them.** Mixing bug fixes into a redesign hides both. Fix only what blocks the redesign (for example a missing nav label), and say so.

## Step 0: Detect and audit

Look at the project before choosing an approach. The default path in this skill assumes Vue 3, vue-router and plain or scoped CSS. Other stacks branch to `references/variants.md`.

| Check | Default path | Otherwise |
|---|---|---|
| Router | vue-router, `RouterLink` active state | No router: variants.md |
| Styling | Plain or scoped CSS gets `tokens.css` | Tailwind or a UI library: variants.md |
| Component style | New components use `<script setup>`; leave existing ones alone unless you touch them | Match the file you are editing |
| Framework | Vite SPA | Nuxt: variants.md |
| i18n | Nav labels come from keys present in every locale | No i18n: plain strings |
| Existing dark mode | Keep it working through token overrides | Not needed |

Then measure the mess so you can prove the improvement:

```bash
python -I .claude/skills/saas-sidebar-redesign/scripts/audit_styles.py <app>/src --json <scratch>/before.json
```

Read the output for: distinct colors and near-duplicate groups (a split primary shows up here), z-index values, fixed or sticky pixel offsets (hard-coded nav heights are the usual trap), `@media` count, and selectors redeclared in several files. Capture BEFORE screenshots as described in `references/verification.md`.

Settle these with the user if they have not already said:
- **Scope tier.** Tier 1 (default): shell, tokens and shared primitives. Tier 2 (opt-in): per-view normalization of one-off variants, and consolidating copy-pasted modal CSS. State the tier at the start and stay inside it, because a full sweep of every view and modal sprawls.
- **Sidebar tone.** Dark (default) or light. It is a token swap, so it is cheap to change later.
- **Palette.** Precedence: the project's design-system docs, then the dominant existing colors from the audit, then this skill's defaults. Do not impose a primary color the project does not use.

## Step 1: Foundations

1. Copy `assets/tokens.css` to `src/styles/tokens.css` and edit the Brand and Sidebar blocks per the palette precedence above.
2. Import it once, first, in the app entry (`main.js`): `import './styles/tokens.css'`.
3. Collapse split colors into one. If the audit shows two blues in constant use, pick one as `--color-primary` and migrate the other.
4. Put base styles on tokens: body font, background and color; `box-sizing`; a global `:focus-visible` ring (`box-shadow: var(--ring)`).

Why tokens first: every later step becomes "swap a literal for a variable", and a future rebrand or light/dark switch becomes a one-file change.

## Step 2: Shell

Replace the top-nav layout with a grid:

```vue
<div class="app-shell">
  <AppSidebar :items="navItems" :brand="brand" v-model:open="drawerOpen">
    <template #footer><!-- language switcher, profile menu --></template>
  </AppSidebar>
  <div class="app-main">
    <!-- sticky toolbar (global filters) goes here -->
    <main class="app-content"><router-view /></main>
  </div>
</div>
```

```css
.app-shell { display: grid; grid-template-columns: var(--sidebar-w) minmax(0, 1fr); min-height: 100vh; }
.app-main { min-width: 0; }
.app-content { max-width: var(--content-max); margin: 0 auto; padding: var(--content-pad); }
@media (max-width: 1023.98px) {
  .app-shell { grid-template-columns: minmax(0, 1fr); padding-top: var(--topbar-h); }
}
```

- Use `minmax(0, 1fr)` and `min-width: 0`. Without them a wide table or chart stretches the grid track and the page scrolls sideways.
- Build the sidebar from `assets/AppSidebar.vue` (a reference implementation to adapt, not a drop-in). It is a flex column: brand, a nav list that scrolls on its own, then a footer slot.
- **Never put `overflow` on the element that contains popovers.** Only the middle nav list scrolls. The footer, which holds the language and profile popovers, sits outside the scroller, so nothing is clipped.
- Keep scrolling on the window, not on an inner container, so sticky toolbars keep working.
- Drive active state from the router (`aria-current="page"` on the exact-active link), not a hand-written path comparison. Give the root route `exact` matching so it is not active everywhere.
- Replace every hard-coded offset to the old nav height (`top: 70px`) with `var(--topbar-h)`.
- Delete the old top-nav markup and CSS. Dead code makes the next reader unsure which styles apply.
- If a nav label was hard-coded, add a proper key to every locale file.

## Step 3: Relocate header utilities

- Move the language switcher, profile menu and any similar controls into the sidebar's footer. Restyle their triggers for the sidebar tokens. Popovers open upward (`bottom: calc(100% + var(--space-2))`, `left: 0`) and use `--z-dropdown`.
- Keep each component's props, events and close behavior. If the parent owns modals opened by the menu, leave that wiring alone: relocating a component should not change its contract.
- A wide horizontal filter bar becomes a toolbar card at the top of the content area: `position: sticky; top: var(--topbar-h); z-index: var(--z-sticky)`, white surface, border, `--radius-lg`, `flex-wrap: wrap`. Unify the focus style of its controls. Do not move filters into the sidebar unless the user asks: four stacked selects make a long, busy sidebar.

## Step 4: Normalize shared primitives

Target specs, all expressed in tokens:

| Primitive | Spec |
|---|---|
| Page header | Title `--text-2xl`, bold, `--color-heading`, tight tracking. Subtitle `--text-sm`, muted. `--space-6` below. |
| Card | Surface background, 1px `--color-border`, `--radius-lg`, padding `--space-5`, no resting shadow. Only interactive cards get `--shadow-md` and `--color-border-strong` on hover. Header title `--text-lg`, semibold. |
| KPI tile | A card. Label `--text-xs`, uppercase, muted, letter-spaced. Value `--text-2xl` to `--text-3xl`, bold. |
| Table | Header on `--color-surface-muted`; `th` `--text-xs` uppercase muted semibold; cells `--space-3` by `--space-4`; row hover `--color-surface-muted`; wrapped in an `overflow-x: auto` container. |
| Badge | Pill (`--radius-full`), `--text-xs` semibold, semantic soft background and text colors. |
| Button | Primary, secondary and ghost. 2.25rem tall, `--radius-md`, medium weight, `var(--ring)` on focus-visible, 50% opacity when disabled. |
| Form control | 2.25rem tall, `--color-border-strong`, `--radius-md`; focus swaps the border to primary and adds `var(--ring)`. One focus style everywhere. |
| Modal | `--overlay-bg` backdrop, surface container with `--radius-lg` and `--shadow-lg`, `z-index: var(--z-modal)`. |

**Scoped CSS beats global CSS.** In a Vue SFC, `.card[data-v-x]` is more specific than a global `.card`, so moving shared rules into a global stylesheet changes nothing in any component that redeclares them. For each component with a `<style>` block:
1. Delete scoped rules that are identical to the global primitive.
2. Where they differ, replace literal values with the nearest token and keep any intentional difference.
3. Leave chart data colors and genuine one-offs alone, and list them in the report.

**Snap policy.** Snap neutrals, the primary and the semantic colors to tokens. Do not mass-replace every hex value: a chart series color is data, not theme. `references/migration-guide.md` has the nearest-token mapping for colors, radii, shadows and spacing.

## Step 5: Responsive

- At 1024px and wider: fixed sidebar. Below: a top bar of `--topbar-h` with a hamburger and the brand, and the sidebar becomes a drawer with a backdrop. 1024px leaves roughly 776px of content next to a 248px sidebar, which is the least a data table needs.
- Tables scroll inside `overflow-x: auto` containers. Grids use `repeat(auto-fit, minmax(min(100%, Npx), 1fr))`, and fixed two-column grids collapse. Toolbars wrap.
- Honor `prefers-reduced-motion`.

## Step 6: Verify

Follow `references/verification.md`. In short: the build passes after every batch; screenshots of every route at 1440, 1024 and 390px; click-through of the drawer, popovers and modals (a modal must cover the sidebar); no console errors; keyboard tab order and visible focus; every locale, including long labels; and the audit script with `--baseline before.json`.

## Step 7: Report

End with a short report in this shape:

- **Changed:** shell, tokens, primitives; files touched (`git diff --stat`).
- **Left on purpose:** chart data colors and one-offs, listed.
- **Found, not fixed:** pre-existing bugs and oddities.
- **Evidence:** audit before/after numbers; where the screenshots are.
- **Follow-ups:** the Tier 2 work that was deliberately deferred.

## Files in this skill

- `assets/tokens.css`: the token template to copy in Step 1.
- `assets/AppSidebar.vue`: reference sidebar and drawer to adapt in Step 2.
- `references/migration-guide.md`: nearest-token mappings, the pitfalls list, edit order and batch sizes. Read it before Step 4.
- `references/variants.md`: short guidance for Tailwind, UI libraries, no router, Options API and Nuxt. Read it if Step 0 found anything non-default.
- `references/verification.md`: screenshot recipes, interaction checks and the review checklist. Read it before Step 0 (baseline) and Step 6.
- `scripts/audit_styles.py`: the style audit used in Step 0 and Step 6.
