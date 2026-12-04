# ZAEEM TOWER — Visual Quality Recovery Plan

**Goal:** Make the existing Blender tower a polished, bright architectural showcase.

**Architecture:** Blender owns geometry/materials and exports GLB; a static Three.js viewer loads the GLB; Playwright in Colab tests the deployed URL and captures screenshots.

**Research:** SOM Taipei Twins (twin-tower composition, public podium and planted terraces); BIG The Spiral (integrated greenery); BIG Qianhai Supertall Towers (tapered forms and sky gardens); KPF Sequis Tower (layered structure and sky gardens).

**Current diagnosis:** Live page and GLB return HTTP 200; 45 meshes load; no console/page errors. Bounds are 64 × 161 × 57.3. The desktop screenshot shows the crown clipped and podium at the bottom edge because the camera fit is too tight.

**Plan:** (1) Increase camera breathing room while framing building bounds. (2) Capture deployed desktop 1440×900, tablet 768×1024, mobile 390×844. (3) Open and inspect every screenshot; log silhouette, framing, brightness, materials, overlap and loading defects. (4) Fix defects and recapture. (5) Test orbit/reset/auto-rotate, GLB response and browser errors. (6) Verify deployment separately from visual QA.

**Acceptance:** Full crown and podium visible at all three viewports; tower is prominent but not cramped; glass and champagne metal are distinct; no page/console errors; GLB loads; orbit/reset work; screenshots are genuinely inspected.

**Constraints:** Preserve VYBE and unrelated folders; preserve Blender source and separate GLB export; use free Colab/GitHub/browser tooling; never infer visual quality from build logs.