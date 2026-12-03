# Universal Video Production Standard

**Status:** Official default workflow  
**Applies to:** Every new video/clip unless the user explicitly chooses another method  
**Principle:** Plan first, build shots, review early, render safely, verify the actual deliverable.

Adapted from the public Blender Studio production workflow. This is our practical solo/AI-assisted pipeline, not a claim that we are Blender Studio.

## 1. Production rules

1. Never start a full render before the story, shot plan, visual direction, and technical settings are settled.
2. A contact sheet, storyboard, still image, or render preview is never the finished video.
3. Choose the medium that suits the project: 3D, 2D, motion graphics, procedural animation, compositing, or hybrid. Use 3D by default for cinematic scenes when it materially improves the result; it is not mandatory for every video.
4. Prefer free/open-source tools and a $0 workflow. Never assume a free GPU or unlimited cloud runtime.
5. Make short previews and review them before expensive final renders.
6. Render long work as image sequences or separate shots so failed renders can resume without restarting.
7. Preserve editable source files and assets. Never overwrite the only original.
8. Do not claim completion until the final video has been encoded, probed, decoded, and its audio/video checked.
9. Deliver the actual playable MP4 as the primary output. A ZIP is only a fallback container.
10. Keep compact project checkpoints so work can resume after a chat or runtime ends.

## 2. Standard pipeline

### Phase A — Brief and creative direction
- Define purpose, audience, platform, duration, aspect ratio, tone, language, and content restrictions.
- Write a one-sentence concept, synopsis, and beginning/middle/end.
- Establish visual references and consistent art direction: palette, lighting, materials, camera language, typography.
- Choose 3D, 2D, motion graphics, procedural, composited, or hybrid.
- Deliverable: BRIEF.md and visual direction notes.

### Phase B — Script, storyboard, and animatic
- Write narration/dialogue and sound cues where needed.
- Break the story into numbered shots with purpose, action, framing/movement, and approximate duration.
- Create storyboard frames or a rough shot preview.
- Assemble a rough animatic with temporary timing/audio.
- Review story clarity, pacing, and runtime before asset production.
- Deliverables: script, shot list, storyboard, animatic.

### Phase C — Asset production
- Create or obtain original/licensed models, characters, environments, props, textures, fonts, and audio.
- For 3D: model, UV, texture/shade, rig characters/objects, and organize reusable assets.
- For 2D: prepare layered artwork, vector shapes, backgrounds, and rigs where appropriate.
- Track source/license/attribution for external assets; do not use assets with unclear rights.
- Deliverables: reusable assets and editable source files.

### Phase D — Layout and blocking
- Build each shot with required assets and camera.
- Establish composition, scale, screen direction, and rough movement.
- Use proxy geometry/low-quality previews first.
- Review every shot in sequence against the animatic.
- Deliverable: approved blocking/playblast.

### Phase E — Animation and effects
- Animate characters, props, cameras, and environmental motion.
- Work in two passes: blocking first, then polish (timing, arcs, secondary motion, contacts, intersections).
- Add simulations/effects only where they improve the story and are practical to render.
- Deliverable: approved animation preview per shot.

### Phase F — Look development, lighting, and compositing
- Lock materials, palette, lighting, atmosphere, depth, and render style.
- Test representative frames before rendering whole shots.
- Composite glow, haze, depth, color correction, particles, and finishing effects.
- Deliverable: approved look-dev frame and compositing setup.

### Phase G — Render
- Render shots separately, preferably to numbered PNG/EXR frames for recoverability.
- Use low samples/proxy resolution for previews; raise quality only for final.
- Keep render settings consistent across shots.
- Save render logs and frame ranges. Resume only missing frames after interruption.
- Deliverable: verified image sequences or shot renders.

### Phase H — Edit, sound, and finishing
- Assemble approved shots in the edit.
- Add original or properly licensed music, ambience, Foley, dialogue, and sound effects.
- Mix levels; check sync, transitions, pacing, titles, captions, and credits.
- Apply final color consistency and export settings.
- Deliverable: locked edit and final audio mix.

### Phase I — Quality control and delivery
- Verify duration, dimensions, frame rate, codec, audio stream, and file size with media inspection tools.
- Decode the entire file to detect corruption.
- Watch the beginning, middle, and end; inspect sample frames throughout.
- Listen to audio and check sync, clipping, and silence.
- Confirm no missing frames, black flashes, unwanted overlays, broken titles, or watermarks.
- Fix failed checks before delivery.
- Deliver: playable MP4, thumbnail/preview, and editable project/source package.

## 3. Default technical profile

Use project-specific settings when the brief requires them. Otherwise:

| Setting | Default |
|---|---|
| Social short | Vertical 9:16 |
| Landscape film | 16:9 |
| Social short resolution | 1080 × 1920 |
| Landscape resolution | 1920 × 1080 |
| Frame rate | 24 fps cinematic; 30 fps motion-heavy/social when suitable |
| Master video | MP4, H.264, yuv420p |
| Audio | AAC, 48 kHz where supported |
| Render intermediate | PNG sequence; EXR when higher dynamic range is needed |
| Preview | Reduced resolution and render quality |
| Final | Full approved resolution and quality |

Do not upscale a weak render and call it native detail. Choose the actual render resolution before final rendering.

## 4. Our tools and storage architecture

- **Blender:** primary 3D creation, animation, lighting, rendering, compositing, and (when useful) editing.
- **Other free tools:** use only when they materially improve a task; FFmpeg is the standard encode/inspect/mux utility.
- **Google Colab:** optional cloud execution/rendering and automation. Reuse an existing runtime where possible. GPU availability is not guaranteed; plan a CPU fallback or another render route.
- **GitHub (ahnafalzaeem2k13/universal-workspace):** scripts, notebooks, workflow definitions, documentation, small configuration files, and version history.
- **Google Drive:** large binary assets, .blend files, textures, audio, frame sequences, caches, previews, and final exports. Do not put large render sequences in ordinary Git history.
- **Checkpoints:** save a small PROGRESS.md with completed phases, current shot/frame, exact output paths, last verified result, next action, and blockers.

## 5. Required review gates

A phase is not complete until its output exists and has been checked.

1. **Creative approval:** brief, story, shot list, and animatic make sense.
2. **Visual approval:** representative frames match the intended art direction.
3. **Motion approval:** shot previews have correct timing and believable movement.
4. **Picture lock:** all shots are approved before final render.
5. **Sound approval:** mix, sync, and levels are checked.
6. **Technical QC:** encoded MP4 passes metadata inspection and full decode.
7. **Delivery confirmation:** exact MP4 path/link is verified and opens.

## 6. Project folder template

```text
project-name/
  BRIEF.md
  PROGRESS.md
  script/
  storyboard/
  animatic/
  assets/
    characters/
    environments/
    props/
    textures/
    audio/
  shots/
    SH001/
      scene.blend
      preview/
      frames/
      logs/
    SH002/
  edit/
  sound/
  output/
    preview/
    final/
  source/
  README.md
```

## 7. Completion report format

Every delivery reports only verified facts:
- What was produced.
- Duration, dimensions, frame rate, video/audio codecs.
- Actual playable MP4 link.
- Editable source/project location.
- QC checks passed and known limitations.

Never report a render as complete while it is queued, running, failed, or represented only by still frames.
