# ZAEEM TOWER — Rebuild plan

## Goal
Turn the current basic tower preview into a distinctive, premium architectural landmark that is bright, readable, detailed, and convincing in Blender renders and the live mobile-friendly 3D viewer.

## Working art direction
A contemporary 35–40-storey signature tower with a recognisable silhouette rather than a plain glass box: a softly tapered main volume, sculpted crown, vertical champagne-metal fins, clear sky-blue curtain wall, carefully placed sky terraces/green atria, and a tall transparent public podium. Surround it with a designed arrival plaza, planted landscape, human-scale elements, and a reflecting pool. The primary presentation is clean daylight with a legible sky and controlled reflections; a blue-hour view may be secondary, never the only view.

These are the working defaults, not a claim that this design has already been modelled. Refine the exact massing and façade from researched architectural precedents before detailed construction.

## Build path
1. **Inspect and research** — inspect the existing Blender scripts, model, and deployed viewer; research credible architectural precedents and current Blender/glTF/Three.js documentation; record selected references and the design brief in the repository.
2. **Concept and acceptance brief** — define silhouette, proportions, floor count, podium, crown, façade rhythm, materials, landscape, cameras, lighting, and constraints. Keep the target fixed during review and record mismatches instead of quietly lowering the standard.
3. **Blender construction** — build using deterministic numbered stages and save a `.blend` checkpoint at each major stage. Use efficient mesh data construction and instancing for repeated façade parts instead of thousands of context-heavy operators.
4. **Preview gate** — render inexpensive previews from front, three-quarter hero, and elevated/rear angles. Open and inspect those exact renders; log problems with silhouette, proportions, façade, lighting, text, shadows, and reflections; revise before final rendering.
5. **Final asset and export checks** — create the high-resolution daylight hero render and preserve the editable `.blend`. Export the web GLB separately, re-import it in a clean Blender process, and verify dimensions, mesh/triangle counts, materials, textures, and file size.
6. **Web viewer integration** — make the published page load the actual Blender GLB. Keep controls obvious and touch-friendly; provide a bright initial camera, reset, orbit, zoom, clear loading state, and useful failure state.
7. **Browser QA** — run Playwright on the local and live site. Capture and inspect desktop (1440x900), tablet (768x1024), and phone (390x844) screenshots. Confirm the GLB request succeeds, loaded geometry is non-empty and in frame, no blank/dark/overexposed rendering, no console/page errors, and controls work on touch-sized viewports.
8. **Deploy and prove** — deploy through the existing GitHub Pages workflow, then test the actual deployed URL and inspect fresh screenshots after deployment. CI success is not a substitute for visual verification.

## Definition of done
- A distinctive, well-proportioned tower with a designed base, body, crown, façade, and surrounding site.
- Bright, balanced daylight presentation; glass and metal read as different materials; reflections are visible without swallowing the building.
- Editable Blender `.blend`, verified GLB, high-quality hero render, and concise validation metadata.
- The website loads that exact GLB and has usable mobile orbit/zoom/reset controls.
- Local and deployed Playwright checks pass, and screenshots from all three viewports have been opened and visually reviewed.
- A visual-review ledger lists what was actually inspected, fixed, and still limited.

## Evidence policy
A render is not visually verified until it has been opened and reviewed. A test report from an earlier commit is historical, not evidence for a new build. A successful deploy means the files were published; it does not mean the result looks good in the browser.


## Architectural references reviewed
These are precedent studies for design principles, not models to copy:

- [KPF — OCT Tower](https://www.kpf.com/project/oct-tower): faceted crystalline massing, graduated external fins, triple-height atria, and an open landscaped plaza. Translate the lesson into a more legible ZAEEM silhouette and a façade with purposeful depth.
- [BIG — Qianhai Supertall Towers](https://cdn.big.dk/projects/qianhai-prisma-towers-14924): tapered, gently leaning volumes, planted ledges, and an open public realm. Translate the lesson into planted sky terraces and an inviting ground plane.
- [KPF — North Bund (Lot 91)](https://www.kpf.com/project/north-bund-lot-91): deep vertical recesses and a distinctive triple-arched crown. Use the idea of a memorable crown, but design a different ZAEEM form.
- [HOK — PIF Tower](https://www.hok.com/projects/view/pif-tower-cma-riyadh/): layered fins and façade shading that preserve daylight. Use fins as both a design signature and a believable façade system.

**Design synthesis:** create an original, tapered glass landmark with a sculpted split/arched crown, three planted sky-garden breaks, strong vertical champagne-metal fins, and a transparent multi-level podium. The building must read clearly from street level and on a narrow phone screen.
