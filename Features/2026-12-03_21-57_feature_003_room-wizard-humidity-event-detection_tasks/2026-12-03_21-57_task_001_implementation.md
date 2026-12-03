# Technical Task Instructions — Room Wizard & Humidity Event Detection

- Created: `2026-12-03_21-57`
- Status: `Finalized`
- Source Feature: `../2026-12-03_21-57_feature_003_room-wizard-humidity-event-detection.md`
- GitHub Issue: `Dwarfex/Lueften-HomeAssistant#2`

## Goal

Implement the finalized v0.3.0 feature spec, preserve installed-entry behavior, validate it in Docker, and submit a PR whose body closes Issue #2.

## Technical Clarifications — Resolved

1. **Settings persistence:** wizard configuration is stored in config-entry options; only bounded runtime humidity samples and active event timestamps are stored in HA `Store`.
2. **Legacy room selection:** absent selection key is `None` and means all discovered rooms; an explicitly saved list is authoritative, including an empty list.
3. **Detection defaults:** shower `+0.8 g/m³/min`, ventilation `-1.0 g/m³/min`, two-minute slope window, minimum outdoor gap `0.5 g/m³`; user-facing per-room overrides include enable switches and hold/window/rate thresholds.

## Implementation Sequence

1. Add normalized option constants/defaults and preserve legacy key absence.
2. Implement the Areas → Sensor Types → Visibility → Detections → Room Outdoor Overrides flow in both setup and Options Flow, validating selected entity IDs and retaining current settings.
3. Add a dependency-free core detector/state model with finite-number checks, bounded sample history, smoothed rates, plausibility statuses, plateau/timeout clear behavior, out-of-order rejection, and JSON-safe restore validation.
4. Integrate detection entities and attributes into the binary-sensor runtime; filter selected areas before floor aggregation, reconcile registry entries, and update the visibility marker for current and future room entities without disabling them.
5. Persist detector state safely and schedule refreshes without fabricating sensor samples.
6. Add complete translations for `en`, `de`, `da`, `es`, `fr`, and `pl`; update README and keep manifest version aligned only with an actual release tag.
7. Add core tests for telemetry replay, boundaries, invalid/missing values, stale/future restore data, and option migration/selection. Run tests only with Docker, per repository policy.
8. Evaluate each acceptance criterion, inspect the final diff, create a focused branch/commit/PR with `Closes #2`, and preserve unrelated working-tree content.

## Risk Controls

- Do not overwrite or stage existing user changes (`.github/workflows/release-version-guard.yml`, `.junie/`).
- Do not change current global/outdoor precedence or convert a missing legacy room key into an empty selection.
- Never call a hidden entity disabled; hidden status and enabled status are distinct registry properties.
- Ignore invalid, out-of-order, future, stale, and source-mismatched history; cap retained sample count and persistence frequency.
- Keep tests proportional and do not weaken existing assertions to accommodate regressions.