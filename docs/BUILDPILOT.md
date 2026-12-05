# BuildPilot Colab v1

BuildPilot is a $0-first build-cockpit prototype, separate from VYBE. It demonstrates runtime inspection, app scaffolding, automated checks, live HTTP smoke testing, optional Playwright browser QA, and Drive checkpoints.

[Open the notebook in Google Colab](https://colab.research.google.com/github/ahnafalzaeem2k13/universal-workspace/blob/buildpilot-colab-v1/notebooks/BuildPilot_Colab.ipynb)

Run the notebook cells in order. No API key is required. Drive mount is optional but required for persistence across runtime resets. Playwright/Chromium installation depends on the Colab runtime; if unavailable, browser QA must be reported BLOCKED, not PASS.

This v1 creates a small static demo app; it is not yet an autonomous AI coding agent and does not generate arbitrary projects from prompts. It does not automatically push commits from Colab or store GitHub credentials.
