# Codex import notes for legacy PP-v1 artifacts

Read `README.md` and `experiment_index.json` before working with historical Predictive Pulse results.

This import is metadata-only. The ZIP archive and individual raw source files remain in the user's Library; the current file service exposed the OPS bundle ZIP bytes, but did not authorize raw materialization of the separate source CSV/XLSX files. Do not claim the source datasets were copied into this workspace.

## How to use this archive

- Use the index to understand previous experiment design and provenance.
- Treat the three bundle statuses as `needs_review`.
- Do not use archived test slices or prediction arrays as training inputs.
- Do not use multi-step PP-v1 horizons as validated evidence.
- When full source series are made available, create new versioned raw files under `data/raw/`, verify their licence and units, calculate their source hashes, then run the current v0.1 validation and fresh walk-forward experiment.
- Keep the new experiments independent from these historical test windows. The legacy records should remain an audit reference, not a tuning target.
