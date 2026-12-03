# Free, resumable AI workflow

## Roles
- ChatGPT: planner, coordinator, reviewer and task-state keeper.
- Google Colab: execution, testing, media processing and optional GPU work when the free account makes it available.
- GitHub: canonical source code, skills, documentation, decisions and small checkpoints.
- Google Drive: large inputs, datasets, media and generated outputs.

No Arena dependency. No temporary-email account cycling. No paid upgrades or credit-card assumptions.

## Reliability rules
1. Every task gets an ID: `T-YYYYMMDD-NN`.
2. Before work, read this file, `PROJECT.md` (if present), and the latest task checkpoint.
3. Work in small resumable steps. After each meaningful step, update the checkpoint in GitHub.
4. A checkpoint records: task ID, status, completed steps, next exact action, artifact paths, test results, errors and timestamp.
5. Never repeat a completed step unless its output is missing or invalid.
6. Never claim execution, Drive access, upload, commit or verification unless the corresponding tool confirms it.
7. Keep secrets out of GitHub and chat. Use Colab Secrets or authenticated Drive mount for credentials.
8. Keep large binary files in Drive; keep code and manifests in GitHub.
9. If a runtime or chat ends, resume from the latest checkpoint—not from memory or a guessed state.
10. Prefer one existing Colab runtime; do not create duplicate runtimes unnecessarily.

## Standard task lifecycle
1. Inspect repo and latest checkpoint.
2. Write a short plan and acceptance tests.
3. Execute one bounded stage in Colab.
4. Save outputs to Drive when Drive is mounted; otherwise leave them in the runtime and record that limitation.
5. Record hashes, paths, test output and next step in a checkpoint.
6. Commit source/docs/checkpoint changes to GitHub.
7. Independently verify outputs before marking accepted.

## Storage layout
- `ecosystem/`: workflow, task checkpoints and capability records.
- `skills/`: curated skill files and provenance.
- `src/`, `tests/`, `notebooks/`: project source, tests and notebooks.
- Google Drive: `MyDrive/ahnafalzaeem2k13/outputs/<task-id>/` for large artifacts.

## Free-tier rule
Use only currently available free access. Availability of free GPU, quotas and provider limits can change; check actual account/runtime responses. Never bypass limits with disposable accounts.
