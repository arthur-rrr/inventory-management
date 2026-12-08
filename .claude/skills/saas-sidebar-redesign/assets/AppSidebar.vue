<!--
  AppSidebar.vue - REFERENCE TEMPLATE from the saas-sidebar-redesign skill. Adapt it, do not use it in place.

  Expects: vue-router 4 (RouterLink, useRoute) and the design tokens from assets/tokens.css,
  imported once from the app entry. Copy to <app>/src/components/AppSidebar.vue.

  Adapt three things:
    1. Nav items: the `items` prop passed by the parent, plus the ICONS map in <script setup>.
    2. The translate function: pass the app's i18n `t` as :translate when items use `labelKey`.
    3. Brand: the `brand` prop ({ label, to, subtitle }) or the #brand slot for a logo.
-->

<template>
  <!-- Mobile top bar, hidden on desktop by CSS. The app shell must add padding-top: var(--topbar-h). -->
  <header class="topbar">
    <!-- Labelled with navLabel so the text follows the app's language without an extra prop -->
    <button ref="menuBtn" type="button" class="menu-btn" :aria-label="navLabel" :aria-expanded="open" :aria-controls="SIDEBAR_ID" @click="open = !open">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">
        <path d="M4 6h16M4 12h16M4 18h16" />
      </svg>
    </button>
    <slot name="brand">
      <RouterLink :to="brand.to || '/'" class="brand" @click="closeOnMobile">
        <span class="brand-mark" aria-hidden="true">{{ brandInitial }}</span>
        <span class="brand-label">{{ brand.label }}</span>
      </RouterLink>
    </slot>
  </header>

  <div class="backdrop" :class="{ 'is-visible': open }" aria-hidden="true" @click="close(true)" />

  <aside :id="SIDEBAR_ID" class="sidebar" :class="{ 'is-open': open }" :inert="inertValue">
    <div class="sidebar-brand">
      <slot name="brand">
        <RouterLink :to="brand.to || '/'" class="brand" @click="closeOnMobile">
          <span class="brand-mark" aria-hidden="true">{{ brandInitial }}</span>
          <span class="brand-text">
            <span class="brand-label">{{ brand.label }}</span>
            <span v-if="brand.subtitle" class="brand-subtitle">{{ brand.subtitle }}</span>
          </span>
        </RouterLink>
      </slot>
    </div>

    <!-- The only scrolling region of the sidebar -->
    <nav ref="navEl" class="sidebar-nav" :aria-label="navLabel">
      <ul class="nav-list">
        <li v-for="item in items" :key="item.to">
          <RouterLink v-slot="{ href, navigate, isActive, isExactActive }" :to="item.to" custom>
            <a
              :href="href"
              class="nav-link"
              :class="{ 'is-active': isCurrent(item, isActive, isExactActive) }"
              :aria-current="isCurrent(item, isActive, isExactActive) ? 'page' : undefined"
              :title="labelOf(item)"
              @click="onLinkClick($event, item, navigate)"
            >
              <slot name="item" :item="item" :active="isCurrent(item, isActive, isExactActive)">
                <span class="nav-icon" aria-hidden="true">
                  <slot name="icon" :item="item">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" focusable="false">
                      <path v-for="d in iconPaths(item.icon)" :key="d" :d="d" />
                    </svg>
                  </slot>
                </span>
                <span class="nav-label">{{ labelOf(item) }}</span>
                <span v-if="item.badge != null && item.badge !== ''" class="nav-badge">{{ item.badge }}</span>
              </slot>
            </a>
          </RouterLink>
        </li>
      </ul>
    </nav>

    <!--
      PITFALL: the footer sits OUTSIDE the scrolling <nav>. Any ancestor with overflow other than
      "visible" clips absolutely positioned descendants, so a language or profile popover opened from
      here would be cut off if the footer lived inside the scroller. Give such popovers
      z-index: var(--z-dropdown) and position them from this region, not from the aside edge.
    -->
    <div v-if="$slots.footer" class="sidebar-footer">
      <slot name="footer" />
    </div>
  </aside>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'

const props = defineProps({
  // { to, label?, labelKey?, icon?, badge?, exact? }
  items: { type: Array, required: true },
  brand: { type: Object, default: () => ({ label: 'App', to: '/', subtitle: '' }) },
  navLabel: { type: String, default: 'Main navigation' },
  // Resolves item.labelKey; the real app passes its i18n `t`
  translate: { type: Function, default: (key) => key },
})
const emit = defineEmits(['navigate'])
const open = defineModel('open', { default: false })

const SIDEBAR_ID = 'app-sidebar'
const MOBILE_QUERY = '(max-width: 1023.98px)' // keep in sync with the @media rule in <style>

// 24x24 stroke icons keyed by item.icon. Add or rename entries to match the app's sections.
const ICONS = {
  overview: ['M4 4h6v6H4z', 'M14 4h6v6h-6z', 'M4 14h6v6H4z', 'M14 14h6v6h-6z'],
  inventory: ['M12 3 3 7.5v9L12 21l9-4.5v-9z', 'M3 7.5 12 12l9-4.5', 'M12 12v9'],
  orders: ['M9 3h6a1 1 0 0 1 1 1v2a1 1 0 0 1-1 1H9a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1z', 'M16 5h2a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h2', 'M9 12h6', 'M9 16h6'],
  finance: ['M5 6h14a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2z', 'M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z', 'M6.5 12h.01', 'M17.5 12h.01'],
  demand: ['M3 17l6-6 4 4 8-8', 'M15 7h6v6'],
  reports: ['M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z', 'M14 3v5h5', 'M9 17v-3', 'M12 17v-5', 'M15 17v-2'],
  fallback: ['M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16z'],
}

const route = useRoute()
const menuBtn = ref(null)
const navEl = ref(null)
const isMobile = ref(false)

const brandInitial = computed(() => (props.brand.label || '').trim().charAt(0).toUpperCase())

// `inert` is a boolean DOM property: '' switches it on, undefined removes it (a "false" string would
// still count as present). It keeps the closed off-canvas drawer out of the tab order and the
// accessibility tree, which a transform alone does not do.
const inertValue = computed(() => (isMobile.value && !open.value ? '' : undefined))

const iconPaths = (name) => (Object.prototype.hasOwnProperty.call(ICONS, name) ? ICONS[name] : ICONS.fallback)
const labelOf = (item) => (item.labelKey ? props.translate(item.labelKey) : item.label ?? '')

// Exact matching by default: with prefix matching an item for '/' would be active on every page.
// Set `exact: false` on section items that own sub-routes (for example '/orders/123').
const isCurrent = (item, isActive, isExactActive) => (item.exact === false ? isActive : isExactActive)

function close(restoreFocus = false) {
  if (!open.value) return
  open.value = false
  if (restoreFocus) nextTick(() => menuBtn.value?.focus())
}

const closeOnMobile = () => isMobile.value && close(true)

function onLinkClick(event, item, navigate) {
  navigate(event)
  emit('navigate', item)
  closeOnMobile()
}

const onKeydown = (event) => event.key === 'Escape' && close(true)

let mql = null
function onMediaChange(event) {
  isMobile.value = event.matches
  if (!event.matches) open.value = false // a drawer left open must not survive a resize to desktop
}

let previousOverflow = null
function setScrollLock(locked) {
  if (typeof document === 'undefined') return
  if (locked && previousOverflow === null) {
    previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
  } else if (!locked && previousOverflow !== null) {
    document.body.style.overflow = previousOverflow
    previousOverflow = null
  }
}

watch([open, isMobile], ([isOpen, mobile]) => {
  setScrollLock(isOpen && mobile)
  if (isOpen && mobile) nextTick(() => navEl.value?.querySelector('a[href]')?.focus({ preventScroll: true }))
})

watch(() => route.fullPath, () => close())

onMounted(() => {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return
  mql = window.matchMedia(MOBILE_QUERY)
  isMobile.value = mql.matches
  mql.addEventListener('change', onMediaChange)
  document.addEventListener('keydown', onKeydown)
})

onBeforeUnmount(() => {
  mql?.removeEventListener('change', onMediaChange)
  if (typeof document !== 'undefined') document.removeEventListener('keydown', onKeydown)
  setScrollLock(false)
})
</script>

<style scoped>
/* Desktop: a sticky full-height column. Only .sidebar-nav scrolls, never the aside itself. */
.sidebar {
  position: sticky; top: 0; z-index: var(--z-sidebar);
  display: flex; flex-direction: column; flex-shrink: 0; box-sizing: border-box;
  width: var(--sidebar-w); height: 100vh; height: 100dvh;
  background: var(--sidebar-bg); color: var(--sidebar-fg);
  border-right: 1px solid var(--sidebar-border); font-family: var(--font-sans);
}
.topbar, .backdrop { display: none; }

.sidebar-brand {
  display: flex; flex: none; align-items: center; min-height: var(--space-12);
  padding: var(--space-4); border-bottom: 1px solid var(--sidebar-border);
}
.brand {
  display: flex; min-width: 0; align-items: center; gap: var(--space-3);
  border-radius: var(--radius-md); color: var(--sidebar-active-fg); text-decoration: none;
}
.brand-mark {
  display: inline-flex; flex: none; align-items: center; justify-content: center;
  width: var(--space-8); height: var(--space-8); border-radius: var(--radius-md);
  background: var(--color-primary); color: var(--color-primary-contrast);
  font-size: var(--text-base); font-weight: var(--weight-bold);
}
.brand-text { display: flex; min-width: 0; flex-direction: column; }
.brand-label { font-size: var(--text-lg); font-weight: var(--weight-bold); line-height: var(--leading-tight); }
.brand-subtitle { color: var(--sidebar-fg-muted); font-size: var(--text-xs); line-height: var(--leading-normal); }
.brand-label, .brand-subtitle, .nav-label { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

/* min-height: 0 lets this flex child shrink below its content height, otherwise it never scrolls */
.sidebar-nav {
  flex: 1 1 auto; min-height: 0; padding: var(--space-3);
  overflow-y: auto; overscroll-behavior: contain;
}
.nav-list { display: flex; flex-direction: column; gap: var(--space-1); margin: 0; padding: 0; list-style: none; }

.nav-link {
  position: relative; display: flex; min-width: 0; align-items: center; gap: var(--space-3);
  padding: var(--space-2) var(--space-3); border-radius: var(--radius-md);
  color: var(--sidebar-fg); text-decoration: none;
  font-size: var(--text-sm); font-weight: var(--weight-medium); line-height: var(--leading-normal);
  transition: background-color var(--duration-fast) var(--ease), color var(--duration-fast) var(--ease);
}
.nav-link:hover { background: var(--sidebar-hover); color: var(--sidebar-active-fg); }
.nav-link.is-active { background: var(--sidebar-active-bg); color: var(--sidebar-active-fg); }
.nav-link.is-active::before {
  content: ''; position: absolute; inset: var(--space-2) auto var(--space-2) 0;
  width: 3px; border-radius: var(--radius-full); background: var(--color-primary);
}
.nav-icon { display: inline-flex; flex: none; width: var(--space-5); height: var(--space-5); }
.nav-icon :deep(svg) { width: 100%; height: 100%; }
.nav-label { flex: 1 1 auto; min-width: 0; }
.nav-badge {
  flex: none; min-width: var(--space-5); padding: 0 var(--space-2); border-radius: var(--radius-full);
  background: var(--color-primary); color: var(--color-primary-contrast); text-align: center;
  font-size: var(--text-xs); font-weight: var(--weight-semibold); line-height: var(--leading-normal);
}

/* Outside the scroller, so popovers opened from here are not clipped */
.sidebar-footer {
  position: relative; display: flex; flex: none; flex-direction: column; gap: var(--space-2);
  padding: var(--space-3); border-top: 1px solid var(--sidebar-border);
}

/* The ring is a box-shadow token; the transparent outline keeps a focus cue in forced-colors mode */
.nav-link:focus-visible, .brand:focus-visible, .menu-btn:focus-visible {
  outline: 1px solid transparent; box-shadow: var(--ring);
}

/* Mobile: top bar plus an off-canvas drawer. The 1023.98px value must match MOBILE_QUERY. */
@media (max-width: 1023.98px) {
  .topbar {
    position: fixed; inset: 0 0 auto 0; z-index: var(--z-sticky);
    display: flex; align-items: center; gap: var(--space-3); box-sizing: border-box;
    height: var(--topbar-h); padding: 0 var(--space-4);
    background: var(--sidebar-bg); color: var(--sidebar-fg);
    border-bottom: 1px solid var(--sidebar-border); font-family: var(--font-sans);
  }
  .menu-btn {
    display: inline-flex; flex: none; align-items: center; justify-content: center;
    width: var(--space-10); height: var(--space-10); padding: 0; border: 0;
    border-radius: var(--radius-md); background: transparent; color: var(--sidebar-active-fg);
    cursor: pointer; transition: background-color var(--duration-fast) var(--ease);
  }
  .menu-btn:hover { background: var(--sidebar-hover); }
  .menu-btn svg { width: var(--space-6); height: var(--space-6); }

  .backdrop {
    position: fixed; inset: 0; z-index: var(--z-overlay); display: block;
    background: var(--overlay-bg); opacity: 0; pointer-events: none;
    transition: opacity var(--duration-base) var(--ease);
  }
  .backdrop.is-visible { opacity: 1; pointer-events: auto; }

  .sidebar {
    position: fixed; inset: 0 auto 0 0; z-index: var(--z-drawer);
    height: auto; max-width: 100%; transform: translateX(-100%);
    transition: transform var(--duration-base) var(--ease);
  }
  .sidebar.is-open { transform: translateX(0); box-shadow: var(--shadow-lg); }
}

@media (prefers-reduced-motion: reduce) {
  .sidebar, .backdrop, .nav-link, .menu-btn { transition: none; }
}
</style>
