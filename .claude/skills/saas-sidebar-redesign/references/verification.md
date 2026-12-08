# Verification

How to capture before/after evidence and what to check. Use approved local tooling only: a build and a headless browser. Do not reach for an MCP browser server unless the project's security policy allows it.

## Contents
- Screenshots with headless Chrome
- Interaction checks
- Review checklist

## Screenshots with headless Chrome

Take every route at three widths: 1440 (desktop), 1024 (the breakpoint) and 390 (phone). Save them outside the repository, in a scratch folder.

```bash
"<path to chrome.exe>" --headless=new --disable-gpu \
  --user-data-dir="<scratch>/chrome-profile" \
  --window-size=1440,1000 --virtual-time-budget=8000 \
  --screenshot="<scratch>/before-orders-1440.png" \
  http://localhost:3000/orders
```

Notes that save time:
- `--virtual-time-budget` gives the app time to fetch data before the capture. Raise it if charts or tables are still empty. The backend must be running.
- The screenshot is exactly the window size. For a full-page capture, make the window tall (for example `1440,2600`).
- Use a throwaway `--user-data-dir` so your own browser profile is untouched.
- On Windows with Git Bash, pass Windows-style paths for `--user-data-dir` and `--screenshot` (`cygpath -w`), and run captures one after another. Starting a new headless run immediately after another can fail silently on the shared profile; if a PNG is missing, rerun that capture alone.
- Headless Chrome follows the operating system's light or dark preference. To check a design in the other mode, test a scratch copy of the page with the color-scheme rule disabled instead of relying on a flag.
- Name files `before-<route>-<width>.png` and `after-<route>-<width>.png` so pairs sort together.

## Interaction checks

A one-shot screenshot cannot click. For the drawer, popovers, hover states and modals, either check by hand against the dev server (hot reload shows changes live) or drive headless Chrome over the DevTools protocol with a short dependency-free script:

1. Start Chrome headless with `--remote-debugging-port=9222` and a throwaway profile.
2. Read `http://localhost:9222/json` for the page's WebSocket URL.
3. In Node 22 or newer, open it with the built-in `WebSocket` and send `Page.navigate`, `Emulation.setDeviceMetricsOverride` (to set the width), `Runtime.evaluate` (to click an element, for example `document.querySelector('[aria-controls]').click()`), and `Page.captureScreenshot`.
4. Capture console errors by enabling `Runtime` and `Log` and collecting `Runtime.exceptionThrown` and `Log.entryAdded` events.

Keep the script in the scratch folder; it is a verification aid, not part of the app. It talks only to localhost.

## Review checklist

- [ ] Build passes after every batch.
- [ ] Every route at 1440, 1024 and 390 px: no horizontal page scroll, nothing clipped, no overlapping elements.
- [ ] Sidebar: active item correct on every route and `aria-current="page"` set; hover and focus visible; footer popovers open fully on screen and are not clipped.
- [ ] Drawer (below 1024px): opens from the hamburger, closes on Escape, backdrop click and route change; focus moves into the drawer and returns to the hamburger; nothing behind it is reachable by keyboard while open.
- [ ] Modals open above the sidebar and the drawer backdrop.
- [ ] Sticky toolbar sticks below the top bar at small widths and at the very top on desktop.
- [ ] Keyboard: logical tab order, visible focus ring on every interactive element.
- [ ] Contrast: sidebar text and muted text readable on the sidebar background; badges readable.
- [ ] Every locale: labels fit (ellipsis where long), nothing hard-coded in one language.
- [ ] No console errors or warnings on any route.
- [ ] `audit_styles.py --baseline before.json` shows fewer distinct colors, radii, shadows and font sizes, fewer literals outside the token file, a higher `var()` share, and one z-index scale.
