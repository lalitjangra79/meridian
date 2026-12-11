# Assets

All assets are local. No hot-links. Colours come from `src/styles.css`; no new palette.

| File | Size | Use | How it was made |
| --- | --- | --- | --- |
| `public/img/grain-256.png` | 74.9 KB | 256 px tileable paper grain at 5% opacity over the page | Python + Pillow: seeded monochrome noise (96–160), 0.4 px blur, saved as PNG. Used by `body::before`. |
| `public/hero/lineage-light.svg` | 1.9 KB | Static hero when WebGL fails or reduced motion is on, light theme | Hand-written SVG: 7 meridian paths, 4 nodes, one blue decision trail, one ochre pulse. |
| `public/hero/lineage-dark.svg` | 1.9 KB | Same fallback, dark theme | Same paths, dark paper (`#1a1410`) and light ink (`#f3ecdf`). |
| `public/social/og.jpg` | 82.8 KB | 1200×630 social preview | Image model, editorial cream/ink line art; centre-cropped and resized to 1200×630, JPEG quality 84. |
| `src/components/AreaIcon.tsx` | inline | Stroke-only icons for the five product areas and the ledger statuses | Hand-written SVG paths, `stroke="currentColor"`, `fill="none"`. |

Each image is under 150 KB. The hero shader has no external shader, embed or remote URL; its GLSL is inline in `src/app/hero/LineageCanvas.tsx`.
