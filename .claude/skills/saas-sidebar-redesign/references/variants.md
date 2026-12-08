# Variants for non-default stacks

SKILL.md assumes Vue 3, vue-router and plain or scoped CSS. If Step 0 found something else, apply the matching note and then continue with the same steps.

## Tailwind CSS
Put the tokens in the Tailwind theme (`@theme` in Tailwind 4, or `theme.extend` in the config) instead of a separate `tokens.css`, using the same names so the audit and the mappings still apply. Build the shell and primitives with utility classes rather than scoped CSS, and extract repeated combinations into components, not `@apply` piles. Do not add a second styling system next to it.

## UI component libraries (Vuetify, Element Plus, PrimeVue, Quasar, Naive UI)
Theme the library's own tokens or theme object to the palette instead of overriding its component CSS. Prefer the library's layout components (a navigation drawer or sider, an app bar) for the sidebar and drawer, and restyle them through theme variables. Fighting the library with high-specificity overrides produces the inconsistency this skill is meant to remove. `assets/AppSidebar.vue` is then only a guide to the structure and accessibility behavior.

## No router
Pass the current location as a `current` prop and render plain `<a href>` links (or emit a `navigate` event). Compute active state by comparing `current` to each item's path with exact matching for the root. Everything else is unchanged.

## Options API components
Leave them as they are. Only new components use `<script setup>`. Converting existing components is a separate, behavior-adjacent change and does not belong in a redesign.

## Nuxt
Put the shell in `layouts/default.vue` (or `app.vue` when no layouts are used), use `NuxtLink` in place of `RouterLink`, and import the token file through the `css` array in `nuxt.config`. Page components live under `pages/` and render into the layout's slot where `<router-view />` would be.

## Existing dark mode
Express it as an override of the color tokens under the project's existing switch (a class or a `data-theme` attribute). Components should not need to know the mode if they only use tokens.
