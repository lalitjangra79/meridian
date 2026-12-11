# Motion review — Meridian

Checked: 2026-12-11. Framework: Vite 8 + React 19 + Hono Worker, Tailwind 4 tokens in `src/styles.css`, tiny History-API router in `src/lib/router.ts`. Existing micro-motion: `motion/react` (nav rule, drawer/spring, toasts, table layout) and CSS keyframes (paper grain, chart draw).

Screenshots before the change: `docs/motion-review/before/` (7 routes × 1440/768/390 × light/dark = 42 files).

## Product areas → real screens

| Area | Real screen | Notes |
| --- | --- | --- |
| Model registry | `/models` (table, stage filter, search, row drawer) | — |
| Training evidence | `/training` (queue, runs table, run drawer with loss curve) | — |
| Governed data | `/data` (incident panel, domain filter, table, dataset drawer) | No lineage diagram existed; added `LineageFlow`. |
| Agent autonomy | `/agents` (autonomy ladder, per-agent radio group, pause switch) | — |
| Decision ledger | `/` (Decision ledger panel) and `/governance` (audit table) | Both are real; the ledger is the live list, the audit table is the append-only register. |

No area is missing. No route, copy or data flow changed.

## Motion rules

Tokens in `src/lib/motion.ts`: `expo = 0.16,1,0.3,1`, `soft = 0.45,0,0.15,1`. Durations: fast 0.2, base 0.4, slow 0.6, reveal 1.1, wipe 0.6 (seconds). Only `transform`, `opacity`, `clip-path` animate. Reduced motion sets final states, no Lenis, no shader loop.

## Per route

### `/` command center
- Load: the `Meridian` masthead reveals once from a clip mask (1.1 s, expo), then the running head fades in (0.4 s).
- Hero: lineage shader, one full-frame triangle. Meridian lines drift slowly; pulses travel toward nodes; the pointer is an inspection lens; scroll offsets the drift (`uScroll`). Lazy chunk. Static SVG when WebGL fails or reduced motion is on. A script failure leaves the SVG.
- Ledger: new or changed outcomes flash once (0.9 s tint). A row can be traced: `Trace` expands an evidence chain (signal → agent → confidence → policy gate → outcome), steps stagger 0.08 s. Status keeps icon + text.
- KPI numbers ease to their real values (900 ms).
- Charts draw once when first in view (`ScrollTrigger`, once).

### `/models`
- Filter and sort: `Flip` moves rows to their new places (0.4 s, soft); entering rows get no fake entrance.
- Row → drawer: the drawer expands from the right (0.42 s ease-out). Shared object stays the same.
- Drawer close restores focus to the row.

### `/training`
- Loss sparklines draw once on first view. Run rows use the same Flip ordering as the registry.
- Queue panel appears without layout shift (progress uses width only inside a fixed track).

### `/data`
- `LineageFlow`: source → policy gate → model paths draw on first view (SVG stroke, 0.9 s, stagger 0.12 s). A blocked path stops at the gate with a dashed stub, a warning icon and the label “Blocked at policy”. Sample badge on the panel.
- Table and drawer behave as on `/models`.

### `/agents`
- Autonomy: a boundary marker slides (0.3 s transform) to the chosen level on the shared 4-step track. The line below names what is allowed and what needs approval, announced politely. No colour-only status.

### `/governance`
- Audit table uses Flip on sort and filter. Policy sliders and switches keep their existing micro-transitions. No extra page entrance.

### 404
- Same route wipe; content is the existing empty state. No bespoke animation.

## Global
- Route change: a paper wipe covers instantly, then leaves in 0.6 s. URL, back/forward, focus to the page title inside `<main>`, and a polite page announcement are kept.
- Nav: the active hairline slides between items (`layoutId`, existing).
- Primary buttons: magnetic pull up to 6 px on fine pointers only, off for reduced motion.
- Off-screen and hidden tabs pause the shader, ScrollTrigger work and Lenis.

## Conflicts and limits
- The repo had no lint script and no Playwright setup; Playwright was added. There is no ESLint config, so “lint” is type checking plus the Playwright suite.
- The seed data has 8 agents but the masthead says “twelve models, eight agents” in a figure caption; unchanged.
- The ledger has no server-pushed entries, so “new entry” means an outcome changed by an operator in this browser.
- No status is conveyed by colour or motion alone; tags keep text and a dot/icon.

## Working order
1. Inspect + plan (this file, before shots)
2. Tokens + assets (`ASSETS.md`)
3. Motion provider (GSAP, Lenis, ScrollTrigger)
4. Shader hero + fallback
5. Header, route wipe, magnetic buttons
6. Routes one at a time
