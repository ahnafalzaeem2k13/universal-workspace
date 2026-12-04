# ZAEEM TOWER — Visual Quality Recovery Plan

**Goal:** Turn the existing ZAEEM TOWER Blender asset and GitHub Pages viewer into a polished, clearly framed, bright architectural showcase.

**Architecture:** Blender remains the source of truth for geometry and materials; export one web-ready GLB. The static GitHub Pages viewer loads that GLB with Three.js, frames the actual building bounds (not the plaza), and provides orbit/reset controls. QA runs in headless Chromium through Playwright from Colab.

**References reviewed:**
- SOM, Taipei Twins: twin-tower composition, public podium, landscaped terraces, climate-aware double-skin facade.
- BIG, The Spiral: greenery integrated as a continuous architectural element.
- BIG, Qianhai Supertall Towers: tapering silhouettes, sky gardens, open public realm.
- KPF, Sequis Tower: layered structural expression and sky gardens.

## Art direction
A distinctive twin-tower landmark: confident sculpted crowns, elegant champagne-metal structure, rich but readable blue glazing, legible sky gardens, a strong shared podium, and a reflective water court. Daylight must reveal the architecture without washing out the materials. The building—not oversized ground geometry—must dominate the frame.

## Current diagnosis (real live Chromium capture)
- Live URL returns HTTP 200.
- GLB returns HTTP 200 and loads; 45 mesh objects detected.
- No browser console or page errors.
- The model bounds are 64 × 161 × 57.3 world units.
- The current fit factor is too tight for a landscape hero: the crown and base are clipped/near the viewport edges. This is the first defect to fix.
- A previous desktop screenshot was visually inspected; the tower was too tall in frame and composition had excessive empty sky around a narrow silhouette.

## Implementation sequence
1. Fix camera framing with deliberate breathing room, keeping the entire crown and podium visible on desktop and portrait screens.
2. Re-capture desktop 1440×900, tablet 768×1024, and mobile 390×844 from the deployed URL.
3. Inspect each screenshot; record silhouette, framing, brightness, material readability, text overlap, and loading state. Fix actual defects and repeat.
4. Test orbit, zoom, reset, and auto-rotate; verify GLB response, loaded mesh count, and absence of console/page errors.
5. Verify GitHub Pages deployment separately from browser visual QA.
6. Keep source, Blender asset, screenshots, and this ledger in the repository. Never claim visual approval from a build log alone.

## Acceptance gates
- Full tower crown and full podium visible without clipping at all three viewports.
- Main tower occupies a strong but not cramped portion of the screen.
- Glass and champagne-metal details remain distinguishable in daylight.
- No page/console errors; GLB loads successfully.
- Orbit and reset work; mobile controls remain reachable.
- Fresh screenshots are opened and visually reviewed before any quality claim.

## Constraints
- Preserve the VYBE homepage and all unrelated project folders.
- Preserve editable Blender source and export GLB separately.
- Keep hosting and tools at $0; use existing Colab, GitHub, and browser tooling.
- Report build, runtime, visual review, deployment, and user acceptance as separate states.
