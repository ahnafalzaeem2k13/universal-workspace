# Flower in a Hurricane

A new 18-second vertical short film, built from zero with original procedural illustration and an original synthesized score.

## Render
Open the notebook in Google Colab:
[FLOWER_IN_A_HURRICANE.ipynb](https://colab.research.google.com/github/ahnafalzaeem2k13/universal-workspace/blob/main/projects/flower-in-a-hurricane/FLOWER_IN_A_HURRICANE.ipynb)

Run the cells in order. The notebook mounts Drive, installs the small open-source Python dependencies, previews the six key beats, renders the final MP4, performs technical QA and copies the output plus source archive into:

`MyDrive/ahnafalzaeem2k13/outputs/Flower_in_a_Hurricane/`

## Main files
- `ART_DIRECTION.md` — creative brief and visual language
- `STORYBOARD.md` — director's book, shot list and continuity bible
- `timeline.json` — exact picture/sound beat map
- `skills/PRODUCTION_NOTES.md` — upstream skill research and applied methods
- `render.py` — deterministic 720×1280 frame renderer
- `score.py` — original 48 kHz stereo score and storm soundscape
- `build.py` — encoding, muxing and QA
- `out/` — generated media and reports (created by render)

## Technical target
18 s · 720×1280 · 30 fps · H.264 · AAC stereo · 48 kHz.

No stock footage, no downloaded social video, no third-party music. Random elements use a fixed seed for reproducibility.
