# Feature Spec — Room Wizard & Humidity Event Detection

- Created: `2026-12-03_21-57`
- Status: `Finalized`
- Priority: `Highest (newest feature decisions override older ones)`
- Semantic Version Tag: `v0.3.0`
- GitHub Issue: [#2](https://github.com/Dwarfex/Lueften-HomeAssistant/issues/2)

## 1) Goal

Add granular room selection, per-room entity visibility, and humidity-derivative shower/ventilation detection to initial setup and the editable Options Flow.

## 2) Resolved Product Decisions

1. The setup and Options Flow use the same sequence: areas, global sensor types and climate thresholds, per-area hidden status, per-area detection settings, then outdoor overrides.
2. Newly discovered rooms are selected by default during initial setup. Once a user saves an explicit room list, future rooms remain excluded until selected.
3. Existing entries without a saved room list retain the current behavior of selecting every discovered compatible room; the migration must not silently remove current entities.
4. Existing global sensor-type, outdoor-reference, floor-threshold, and additional-diagnostic settings remain available and are not lost when saving a later wizard step.
5. Hidden-by-default applies to generated entities assigned to each room (including room diagnostic entities); it does not disable them. Floor aggregates remain independently visible.
6. Shower and ventilation detection are enabled by default for selected rooms, and each can be turned off independently per room.
7. Detection uses the discovered indoor temperature and relative-humidity sensors to calculate absolute humidity. No external detection entity or heating control is added in this feature.
8. Detection thresholds and timing are configurable per room, initialized from stable defaults, and editable in Options Flow.
9. Outdoor absolute humidity is a plausibility check for ventilation: lower outdoor AH with at least a `0.5 g/m³` indoor/outdoor gap is plausible; missing or too-close outdoor AH does not suppress derivative-based detection and is reported diagnostically.
10. Detector state may be restored after restart only when timestamps and values are valid and recent; stale, future-dated, malformed, or source-mismatched history is discarded.

## 3) Wizard Behavior

1. **Areas** — list every discovered area having supported temperature and/or humidity sensors, default all to selected, and save explicit selected area IDs.
2. **Sensor types** — preserve current global generic, temperature, humidity, additional diagnostic, threshold, rescan, and mandatory/optional outdoor selector settings.
3. **Visibility** — dynamically show only selected areas and store the hidden-by-default choice by area ID.
4. **Detection** — dynamically show only selected areas, with independent shower/ventilation toggles and room-specific threshold/window/timeout controls.
5. **Outdoor overrides** — retain the existing per-room outdoor override selector behavior and validation.

Options changes must apply through the existing config-entry reload path. Removing an area from the active list removes its generated room entities and excludes it from floor aggregation; adding an area creates its currently enabled entities.

## 4) Detection Behavior

- Showering is a binary sensor driven by a positive smoothed indoor absolute-humidity slope. Defaults are a `+0.8 g/m³/min` trigger, a two-minute trend window, and a bounded active hold; a flattened trend or strong ventilation event clears showering.
- Ventilating is a binary sensor driven by a negative smoothed indoor absolute-humidity slope. Its default trigger is `-1.0 g/m³/min` over the same trend window.
- Ventilation exposes `ah_rate_of_change_gm3_per_min`, `indoor_ah_gm3`, `outdoor_ah_gm3`, `plausibility_status`, and `detection_source` attributes.
- Plausibility status is `plausible`, `outdoor_unavailable`, or `gap_too_small`. The final two cases use the derivative fallback and remain visible in diagnostics.
- Flat trends clear an active ventilation event; all events have a configurable maximum hold time. Missing/unavailable climate samples never synthesize a measurement or create a trigger.
- Samples are bounded by count and age, survive restart through HA storage, and are validated against the current source area and configured window before reuse.

## 5) Compatibility and Migration

- Existing option keys and room/floor outdoor override precedence remain unchanged.
- Missing room-selection option means legacy all-discovered behavior until the user completes the new Areas step.
- Missing visibility values default to visible; missing detection values use the documented detection defaults for eligible active rooms.
- Existing registry entries stay enabled; hidden status is set through `hidden_by=RegistryEntryHider.USER` and remains independent from the registry enabled flag.

## 6) Acceptance Criteria

- Config and Options Flow both expose the ordered multi-step wizard and preserve existing settings.
- Visibility and detection forms contain only areas selected in the Areas step.
- Explicit room selection controls room entities, floor aggregates, and dynamic add/remove behavior.
- Hidden room entities remain enabled and functional, including pre-existing registry entries.
- Detector logic handles positive/negative slopes, smoothing, outdoor plausibility fallback, gaps, stale data, maximum hold, and restart restore validation.
- English, German, Danish, Spanish, French, and Polish translations cover every new flow field and sensor.
- Tests cover core detector replay and migration/normalization paths; Docker test target passes.
- README explains wizard configuration, editability, hidden entities, and the two detections.