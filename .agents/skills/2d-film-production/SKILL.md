---
name: 2d-film-production
description: >
  Produces short original 2D animated films using a storyboard-first pipeline:
  narrative beats, locked character and environment design, layered scene art,
  deterministic animation, voice, music, sound effects, editing, and export QA.
  Use for short films, animated trailers, story sequences, and motion-picture
  deliverables that need an actual video file rather than a static concept image.
---

# 2D Film Production

## Mission
Deliver a coherent, watchable 2D film—not a slideshow, still-image montage, or
unverified render. Use the simplest pipeline that can meet the visual brief and
the available compute budget. Keep the story, character identity, shot grammar,
motion, sound, and export quality aligned.

## Required workflow

1. **Inspect the project first.** Review the brief, existing film, character sheets,
   art direction, assets, runtime, output location, and any previous QA. Preserve
   established story facts unless asked to change them.
2. **Write a beat sheet.** Define the logline, emotional arc, beginning/middle/end,
   scene transitions, and approximate duration. Every shot must change information,
   emotion, or action.
3. **Storyboard the edit.** For each shot record duration, shot size, camera angle,
   subject placement, action, camera movement, lighting, transition, and sound cue.
   Avoid repetitive wide shots. Use close-ups for emotion and inserts for important
   props or clues.
4. **Lock art direction.** Specify palette roles, line quality, shape language,
   lighting logic, texture, and background depth. Establish one approved character
   reference and preserve face, hair, costume, proportions, and props across shots.
5. **Build layered scenes.** Separate foreground, character, effects, midground,
   distant architecture, and sky where useful. Use restrained parallax and atmospheric
   depth. Never stretch a single flat image to fake all camera movement.
6. **Animate with intent.** Use anticipation, readable silhouettes, clear poses,
   follow-through, secondary motion, easing, and deliberate holds. Keep character
   registration stable; do not let independent frame crops cause jitter. Avoid
   excessive identical frames or arbitrary motion.
7. **Compose audio.** Keep dialogue intelligible; duck music under speech; use
   ambience and motivated effects; preserve headroom. Do not let narration simply
   describe every visible action. Record source/provenance for generated or sourced
   audio.
8. **Edit for rhythm.** Vary shot scale, use motivated cuts and transitions, hold
   emotional moments long enough, and remove dead air. Titles and captions must be
   legible and correctly spelled.
9. **Render reproducibly.** Use a fixed frame rate, explicit dimensions, known
   codecs, and stable audio sample rate. Keep source code, assets, and render logs.
10. **Verify the actual output.** Probe duration, dimensions, frame rate, codecs,
    audio presence, and file size. Extract a contact sheet and inspect beginning,
    middle, climax, and ending. Check for black frames, frozen sections, clipping,
    text errors, identity drift, and audio peaks before claiming completion.

## Shot plan template

| Field | Required content |
|---|---|
| ID / duration | Unique shot ID and seconds |
| Framing | Extreme wide, wide, medium, close-up, insert |
| Camera | Angle, movement, and focus |
| Action | One clear visual action or emotional beat |
| Continuity | Character pose, costume, screen direction, prop state |
| Light / palette | Key, fill, rim, and palette role |
| Audio | Dialogue, music, ambience, effects |
| Transition | Cut, dissolve, match cut, or motivated wipe |

## Acceptance gates

- Character identity and costume remain consistent from shot to shot.
- Each scene has deliberate composition and readable action.
- Motion includes meaningful changes in pose or camera, not only zooming stills.
- Audio is balanced; dialogue is clear; no accidental clipping or silence.
- The final video is playable and its metadata matches the requested export.
- A visual contact sheet and technical probe were inspected; unresolved defects are
  disclosed rather than hidden.

## Lightweight implementation guidance

For a CPU-only or constrained environment, prefer Python/Pillow or vector drawing
for layered 2D scenes, NumPy for compositing, and FFmpeg for encoding and audio mix.
Keep scene functions deterministic and time-based so a frame can be regenerated.
For a richer pipeline, use a 2D engine or compositor only when it materially improves
the film. Never claim a still-image generation tool produced a finished animation.
