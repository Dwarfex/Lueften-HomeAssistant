from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import selector

from .outdoor_candidates import (
    DEVICE_CLASS_HUMIDITY,
    DEVICE_CLASS_TEMPERATURE,
    discover_outdoor_candidates,
)

from . import build_default_options, merge_entry_options
from .const import (
    CONF_ACTIVE_AREAS,
    CONF_DEFAULT_HUMIDITY_DELTA_GM3,
    CONF_DEFAULT_TEMPERATURE_DELTA_C,
    CONF_ENABLE_ADDITIONAL_INFO,
    CONF_ENABLE_HUMIDITY,
    CONF_ENABLE_TEMPERATURE,
    CONF_DETECTION_WINDOW_SECONDS,
    CONF_FLOOR_THRESHOLD_GENERIC,
    CONF_FLOOR_THRESHOLD_HUMIDITY,
    CONF_FLOOR_THRESHOLD_TEMPERATURE,
    CONF_INCLUDE_GENERIC,
    CONF_OUTDOOR_HUMIDITY_ENTITY_ID,
    CONF_OUTDOOR_TEMPERATURE_ENTITY_ID,
    CONF_RESCAN_INTERVAL_MINUTES,
    CONF_ROOM_OUTDOOR_OVERRIDES,
    CONF_ROOM_THRESHOLD_OVERRIDES,
    CONF_ROOM_VISIBILITY,
    CONF_ROOM_DETECTION_SETTINGS,
    CONF_SHOWER_DETECTION_ENABLED,
    CONF_VENTILATION_DETECTION_ENABLED,
    CONF_SHOWER_RATE_GM3_PER_MIN,
    CONF_VENTILATION_RATE_GM3_PER_MIN,
    CONF_MINIMUM_SHOWER_RISE_GM3,
    CONF_MINIMUM_OUTDOOR_GAP_GM3,
    CONF_SHOWER_MAX_HOLD_SECONDS,
    CONF_VENTILATION_MAX_HOLD_SECONDS,
    DEFAULT_SHOWER_RATE_GM3_PER_MIN,
    DEFAULT_VENTILATION_RATE_GM3_PER_MIN,
    DEFAULT_DETECTION_WINDOW_SECONDS,
    DEFAULT_MINIMUM_SHOWER_RISE_GM3,
    DEFAULT_MINIMUM_OUTDOOR_GAP_GM3,
    DEFAULT_SHOWER_MAX_HOLD_SECONDS,
    DEFAULT_VENTILATION_MAX_HOLD_SECONDS,
    DOMAIN,
)

_SENSOR_DOMAIN = "sensor"

_ROOM_FIELD_LABELS: dict[str, dict[str, str]] = {
    "en": {
        "hide": "hide entities by default",
        "shower": "shower detection",
        "ventilation": "ventilation detection",
        "shower_rate": "shower rate (g/m³/min)",
        "ventilation_rate": "ventilation rate (g/m³/min)",
        "window": "smoothing window (minutes)",
        "shower_rise": "minimum shower rise (g/m³)",
        "outdoor_gap": "minimum outdoor gap (g/m³)",
        "shower_hold": "shower maximum hold (minutes)",
        "ventilation_hold": "ventilation maximum hold (minutes)",
        "outdoor_temperature": "outdoor temperature",
        "outdoor_humidity": "outdoor humidity",
    },
    "de": {
        "hide": "Entitäten standardmäßig ausblenden",
        "shower": "Duscherkennung",
        "ventilation": "Lüftungserkennung",
        "shower_rate": "Anstiegsrate Dusche (g/m³/min)",
        "ventilation_rate": "Abfallrate Lüftung (g/m³/min)",
        "window": "Glättungsfenster (Minuten)",
        "shower_rise": "Mindestanstieg Dusche (g/m³)",
        "outdoor_gap": "Mindestabstand Außenluft (g/m³)",
        "shower_hold": "Maximale Dauer Dusche (Minuten)",
        "ventilation_hold": "Maximale Dauer Lüftung (Minuten)",
        "outdoor_temperature": "Außentemperatur",
        "outdoor_humidity": "Außenfeuchtigkeit",
    },
    "da": {
        "hide": "Skjul entiteter som standard",
        "shower": "Registrering af brusebad",
        "ventilation": "Registrering af udluftning",
        "shower_rate": "Stigningshastighed for brusebad (g/m³/min)",
        "ventilation_rate": "Faldhastighed for udluftning (g/m³/min)",
        "window": "Udjævningsvindue (minutter)",
        "shower_rise": "Mindste stigning for brusebad (g/m³)",
        "outdoor_gap": "Mindste forskel til udendørs luft (g/m³)",
        "shower_hold": "Maksimal varighed for brusebad (minutter)",
        "ventilation_hold": "Maksimal varighed for udluftning (minutter)",
        "outdoor_temperature": "Udendørstemperatur",
        "outdoor_humidity": "Udendørs fugtighed",
    },
    "es": {
        "hide": "Ocultar entidades de forma predeterminada",
        "shower": "Detección de ducha",
        "ventilation": "Detección de ventilación",
        "shower_rate": "Tasa de aumento de ducha (g/m³/min)",
        "ventilation_rate": "Tasa de descenso de ventilación (g/m³/min)",
        "window": "Ventana de suavizado (minutos)",
        "shower_rise": "Aumento mínimo de ducha (g/m³)",
        "outdoor_gap": "Diferencia exterior mínima (g/m³)",
        "shower_hold": "Duración máxima de ducha (minutos)",
        "ventilation_hold": "Duración máxima de ventilación (minutos)",
        "outdoor_temperature": "temperatura exterior",
        "outdoor_humidity": "humedad exterior",
    },
    "fr": {
        "hide": "Masquer les entités par défaut",
        "shower": "Détection de douche",
        "ventilation": "Détection de ventilation",
        "shower_rate": "Taux de hausse de douche (g/m³/min)",
        "ventilation_rate": "Taux de baisse de ventilation (g/m³/min)",
        "window": "Fenêtre de lissage (minutes)",
        "shower_rise": "Hausse minimale de douche (g/m³)",
        "outdoor_gap": "Écart extérieur minimal (g/m³)",
        "shower_hold": "Durée maximale de douche (minutes)",
        "ventilation_hold": "Durée maximale de ventilation (minutes)",
        "outdoor_temperature": "température extérieure",
        "outdoor_humidity": "humidité extérieure",
    },
    "pl": {
        "hide": "Domyślnie ukryj encje",
        "shower": "Wykrywanie prysznica",
        "ventilation": "Wykrywanie wietrzenia",
        "shower_rate": "Tempo wzrostu podczas prysznica (g/m³/min)",
        "ventilation_rate": "Tempo spadku podczas wietrzenia (g/m³/min)",
        "window": "Okno wygładzania (minuty)",
        "shower_rise": "Minimalny wzrost podczas prysznica (g/m³)",
        "outdoor_gap": "Minimalna różnica względem powietrza zewnętrznego (g/m³)",
        "shower_hold": "Maksymalny czas prysznica (minuty)",
        "ventilation_hold": "Maksymalny czas wietrzenia (minuty)",
        "outdoor_temperature": "temperatura zewnętrzna",
        "outdoor_humidity": "wilgotność zewnętrzna",
    },
}


def _localized_field_labels(hass) -> Mapping[str, str]:
    language = str(getattr(hass.config, "language", "en")).lower().split("-")[0]
    return _ROOM_FIELD_LABELS.get(language, _ROOM_FIELD_LABELS["en"])


def _state_device_classes(hass) -> dict[str, object]:
    return {
        state.entity_id: state.attributes.get("device_class")
        for state in hass.states.async_all(_SENSOR_DOMAIN)
    }


def _available_sensor_entity_ids(hass) -> set[str]:
    entity_registry = er.async_get(hass)
    registry_entity_ids = {
        entry.entity_id
        for entry in entity_registry.entities.values()
        if entry.domain == _SENSOR_DOMAIN
    }
    state_entity_ids = {state.entity_id for state in hass.states.async_all(_SENSOR_DOMAIN)}
    return registry_entity_ids | state_entity_ids


def _discover_outdoor_candidates(hass) -> tuple[list[str], list[str]]:
    entity_registry = er.async_get(hass)

    registry_sensor_entity_ids = {
        entry.entity_id
        for entry in entity_registry.entities.values()
        if entry.domain == _SENSOR_DOMAIN
    }
    state_device_classes = _state_device_classes(hass)
    all_sensor_entity_ids = registry_sensor_entity_ids | set(state_device_classes)

    registry_device_classes = {
        entity_id: (
            entity_registry.entities[entity_id].device_class
            if entity_id in entity_registry.entities
            else None
        )
        for entity_id in all_sensor_entity_ids
    }
    return discover_outdoor_candidates(
        entity_ids=all_sensor_entity_ids,
        registry_device_classes=registry_device_classes,
        state_device_classes=state_device_classes,
    )


def _resolve_area_id(
    entity_entry: er.RegistryEntry,
    device_registry: dr.DeviceRegistry,
) -> str | None:
    if entity_entry.area_id:
        return entity_entry.area_id

    if entity_entry.device_id:
        device_entry = device_registry.devices.get(entity_entry.device_id)
        if device_entry and device_entry.area_id:
            return device_entry.area_id

    return None


def _discover_room_sources(hass) -> list[tuple[str, str]]:
    area_registry = ar.async_get(hass)
    entity_registry = er.async_get(hass)
    device_registry = dr.async_get(hass)

    room_area_ids: set[str] = set()
    for entry in entity_registry.entities.values():
        if entry.domain != _SENSOR_DOMAIN:
            continue
        if str(entry.device_class or "").strip().lower() not in {
            DEVICE_CLASS_TEMPERATURE,
            DEVICE_CLASS_HUMIDITY,
        }:
            continue

        area_id = _resolve_area_id(entry, device_registry)
        if area_id:
            room_area_ids.add(area_id)

    rooms: list[tuple[str, str]] = []
    for area_id in sorted(room_area_ids):
        area_entry = area_registry.areas.get(area_id)
        if area_entry is None:
            continue
        rooms.append((area_id, area_entry.name or area_id))

    return rooms


def _entity_selector(candidates: list[str]) -> selector.EntitySelector:
    return selector.EntitySelector(
        selector.EntitySelectorConfig(
            include_entities=candidates,
            multiple=False,
        )
    )


def _pick_default_required_entity(
    current_value: Any,
    candidates: list[str],
) -> str:
    current = str(current_value or "").strip()
    if current and current in candidates:
        return current
    if candidates:
        return candidates[0]
    return ""


def _build_options_schema(
    current: Mapping[str, Any],
    temperature_candidates: list[str],
    humidity_candidates: list[str],
) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(
                CONF_ENABLE_TEMPERATURE,
                default=current[CONF_ENABLE_TEMPERATURE],
            ): bool,
            vol.Required(
                CONF_ENABLE_HUMIDITY,
                default=current[CONF_ENABLE_HUMIDITY],
            ): bool,
            vol.Required(
                CONF_INCLUDE_GENERIC,
                default=current[CONF_INCLUDE_GENERIC],
            ): bool,
            vol.Required(
                CONF_ENABLE_ADDITIONAL_INFO,
                default=current[CONF_ENABLE_ADDITIONAL_INFO],
            ): bool,
            vol.Required(
                CONF_DEFAULT_TEMPERATURE_DELTA_C,
                default=current[CONF_DEFAULT_TEMPERATURE_DELTA_C],
            ): vol.All(vol.Coerce(float), vol.Range(min=0.0)),
            vol.Required(
                CONF_DEFAULT_HUMIDITY_DELTA_GM3,
                default=current[CONF_DEFAULT_HUMIDITY_DELTA_GM3],
            ): vol.All(vol.Coerce(float), vol.Range(min=0.0)),
            vol.Required(
                CONF_FLOOR_THRESHOLD_TEMPERATURE,
                default=current[CONF_FLOOR_THRESHOLD_TEMPERATURE],
            ): vol.All(vol.Coerce(int), vol.Range(min=1)),
            vol.Required(
                CONF_FLOOR_THRESHOLD_HUMIDITY,
                default=current[CONF_FLOOR_THRESHOLD_HUMIDITY],
            ): vol.All(vol.Coerce(int), vol.Range(min=1)),
            vol.Required(
                CONF_FLOOR_THRESHOLD_GENERIC,
                default=current[CONF_FLOOR_THRESHOLD_GENERIC],
            ): vol.All(vol.Coerce(int), vol.Range(min=1)),
            vol.Required(
                CONF_RESCAN_INTERVAL_MINUTES,
                default=current[CONF_RESCAN_INTERVAL_MINUTES],
            ): vol.All(vol.Coerce(int), vol.Range(min=1)),
            vol.Required(
                CONF_OUTDOOR_TEMPERATURE_ENTITY_ID,
                default=_pick_default_required_entity(
                    current.get(CONF_OUTDOOR_TEMPERATURE_ENTITY_ID),
                    temperature_candidates,
                ),
            ): _entity_selector(temperature_candidates),
            vol.Optional(
                CONF_OUTDOOR_HUMIDITY_ENTITY_ID,
                default=str(current.get(CONF_OUTDOOR_HUMIDITY_ENTITY_ID, "")).strip(),
            ): _entity_selector(humidity_candidates),
            vol.Required(
                CONF_ROOM_THRESHOLD_OVERRIDES,
                default=_as_json_default(current[CONF_ROOM_THRESHOLD_OVERRIDES]),
            ): str,
        }
    )


def _build_room_override_schema(
    room_sources: list[tuple[str, str]],
    temperature_candidates: list[str],
    humidity_candidates: list[str],
    current_overrides: Mapping[str, Any],
    labels: Mapping[str, str],
) -> tuple[vol.Schema, dict[str, tuple[str, str]]]:
    fields: dict[Any, Any] = {}
    field_mapping: dict[str, tuple[str, str]] = {}

    for area_id, area_name in room_sources:
        room_override = current_overrides.get(area_id)
        if not isinstance(room_override, Mapping):
            room_override = {}

        temperature_key = f"{area_name} ({area_id}) → {labels['outdoor_temperature']}"
        humidity_key = f"{area_name} ({area_id}) → {labels['outdoor_humidity']}"

        field_mapping[temperature_key] = (area_id, CONF_OUTDOOR_TEMPERATURE_ENTITY_ID)
        field_mapping[humidity_key] = (area_id, CONF_OUTDOOR_HUMIDITY_ENTITY_ID)

        fields[
            vol.Optional(
                temperature_key,
                default=str(room_override.get(CONF_OUTDOOR_TEMPERATURE_ENTITY_ID, "")).strip(),
            )
        ] = _entity_selector(temperature_candidates)
        fields[
            vol.Optional(
                humidity_key,
                default=str(room_override.get(CONF_OUTDOOR_HUMIDITY_ENTITY_ID, "")).strip(),
            )
        ] = _entity_selector(humidity_candidates)

    return vol.Schema(fields), field_mapping


def _build_area_selection_schema(
    room_sources: list[tuple[str, str]],
    selected_area_ids: set[str] | None,
) -> tuple[vol.Schema, dict[str, str]]:
    fields: dict[Any, Any] = {}
    field_mapping: dict[str, str] = {}
    selected = selected_area_ids if selected_area_ids is not None else {
        area_id for area_id, _area_name in room_sources
    }
    for area_id, area_name in room_sources:
        field_name = f"{area_name} ({area_id})"
        fields[vol.Optional(field_name, default=area_id in selected)] = bool
        field_mapping[field_name] = area_id
    return vol.Schema(fields), field_mapping


def _build_visibility_schema(
    room_sources: list[tuple[str, str]],
    current_visibility: Mapping[str, Any],
    labels: Mapping[str, str],
) -> tuple[vol.Schema, dict[str, str]]:
    fields: dict[Any, Any] = {}
    field_mapping: dict[str, str] = {}
    for area_id, area_name in room_sources:
        field_name = f"{area_name} ({area_id}) — {labels['hide']}"
        fields[vol.Optional(field_name, default=bool(current_visibility.get(area_id, False)))] = bool
        field_mapping[field_name] = area_id
    return vol.Schema(fields), field_mapping


def _build_detection_schema(
    room_sources: list[tuple[str, str]],
    current_settings: Mapping[str, Any],
    labels: Mapping[str, str],
) -> tuple[vol.Schema, dict[str, tuple[str, str, float]]]:
    fields: dict[Any, Any] = {}
    field_mapping: dict[str, tuple[str, str, float]] = {}

    definitions = (
        (CONF_SHOWER_DETECTION_ENABLED, "shower", True, bool, 1.0),
        (CONF_VENTILATION_DETECTION_ENABLED, "ventilation", True, bool, 1.0),
        (
            CONF_SHOWER_RATE_GM3_PER_MIN,
            "shower_rate",
            DEFAULT_SHOWER_RATE_GM3_PER_MIN,
            vol.All(vol.Coerce(float), vol.Range(min=0.05, max=20.0)),
            1.0,
        ),
        (
            CONF_VENTILATION_RATE_GM3_PER_MIN,
            "ventilation_rate",
            DEFAULT_VENTILATION_RATE_GM3_PER_MIN,
            vol.All(vol.Coerce(float), vol.Range(min=-20.0, max=-0.05)),
            1.0,
        ),
        (
            CONF_DETECTION_WINDOW_SECONDS,
            "window",
            DEFAULT_DETECTION_WINDOW_SECONDS / 60.0,
            vol.All(vol.Coerce(float), vol.Range(min=0.5, max=15.0)),
            60.0,
        ),
        (
            CONF_MINIMUM_SHOWER_RISE_GM3,
            "shower_rise",
            DEFAULT_MINIMUM_SHOWER_RISE_GM3,
            vol.All(vol.Coerce(float), vol.Range(min=0.0, max=20.0)),
            1.0,
        ),
        (
            CONF_MINIMUM_OUTDOOR_GAP_GM3,
            "outdoor_gap",
            DEFAULT_MINIMUM_OUTDOOR_GAP_GM3,
            vol.All(vol.Coerce(float), vol.Range(min=0.0, max=20.0)),
            1.0,
        ),
        (
            CONF_SHOWER_MAX_HOLD_SECONDS,
            "shower_hold",
            DEFAULT_SHOWER_MAX_HOLD_SECONDS / 60.0,
            vol.All(vol.Coerce(float), vol.Range(min=1.0, max=60.0)),
            60.0,
        ),
        (
            CONF_VENTILATION_MAX_HOLD_SECONDS,
            "ventilation_hold",
            DEFAULT_VENTILATION_MAX_HOLD_SECONDS / 60.0,
            vol.All(vol.Coerce(float), vol.Range(min=1.0, max=60.0)),
            60.0,
        ),
    )
    for area_id, area_name in room_sources:
        current = current_settings.get(area_id)
        if not isinstance(current, Mapping):
            current = {}
        for key, label_key, default, validator, scale in definitions:
            current_default = current.get(key, default if scale == 1.0 else default)
            if scale != 1.0:
                try:
                    current_default = float(current.get(key, default * scale)) / scale
                except (TypeError, ValueError):
                    current_default = default
            field_name = f"{area_name} ({area_id}) — {labels[label_key]}"
            fields[vol.Optional(field_name, default=current_default)] = validator
            field_mapping[field_name] = (area_id, key, scale)

    return vol.Schema(fields), field_mapping


def _selected_room_sources(
    room_sources: list[tuple[str, str]],
    options: Mapping[str, Any],
) -> list[tuple[str, str]]:
    selected = options.get(CONF_ACTIVE_AREAS)
    if selected is None:
        return room_sources
    selected_ids = {str(area_id) for area_id in selected}
    return [(area_id, name) for area_id, name in room_sources if area_id in selected_ids]


def _as_json_default(value: Any) -> str:
    if isinstance(value, Mapping):
        return json.dumps(value, indent=2, sort_keys=True)
    if isinstance(value, str):
        return value
    return ""


def _normalize_options(options: Mapping[str, Any]) -> dict[str, Any]:
    normalized = dict(options)
    normalized[CONF_ENABLE_ADDITIONAL_INFO] = bool(
        options.get(CONF_ENABLE_ADDITIONAL_INFO, False)
    )
    normalized[CONF_OUTDOOR_TEMPERATURE_ENTITY_ID] = str(
        options.get(CONF_OUTDOOR_TEMPERATURE_ENTITY_ID, "")
    ).strip()
    normalized[CONF_OUTDOOR_HUMIDITY_ENTITY_ID] = str(
        options.get(CONF_OUTDOOR_HUMIDITY_ENTITY_ID, "")
    ).strip()
    normalized[CONF_ROOM_THRESHOLD_OVERRIDES] = str(
        options.get(CONF_ROOM_THRESHOLD_OVERRIDES, "")
    ).strip()
    return normalized


class _LueftenWizardSteps:
    _wizard_options: dict[str, Any]
    _area_field_mapping: dict[str, str]
    _visibility_field_mapping: dict[str, str]
    _detection_field_mapping: dict[str, tuple[str, str, float]]
    _room_override_field_mapping: dict[str, tuple[str, str]]

    def _initialize_wizard(self, options: Mapping[str, Any]) -> None:
        self._wizard_options = merge_entry_options(options)
        self._area_field_mapping = {}
        self._visibility_field_mapping = {}
        self._detection_field_mapping = {}
        self._room_override_field_mapping = {}

    def _current_rooms(self) -> list[tuple[str, str]]:
        return _selected_room_sources(
            _discover_room_sources(self.hass),
            self._wizard_options,
        )

    async def async_step_areas(self, user_input: dict[str, Any] | None = None):
        room_sources = _discover_room_sources(self.hass)
        if not room_sources:
            return await self.async_step_sensor_types()

        current_areas = self._wizard_options.get(CONF_ACTIVE_AREAS)
        selected = set(current_areas) if current_areas is not None else None
        schema, self._area_field_mapping = _build_area_selection_schema(room_sources, selected)

        if user_input is not None:
            self._wizard_options[CONF_ACTIVE_AREAS] = sorted(
                area_id
                for field_name, area_id in self._area_field_mapping.items()
                if user_input.get(field_name, False)
            )
            return await self.async_step_sensor_types()

        return self.async_show_form(step_id="areas", data_schema=schema)

    async def async_step_sensor_types(self, user_input: dict[str, Any] | None = None):
        temperature_candidates, humidity_candidates = _discover_outdoor_candidates(self.hass)
        schema = _build_options_schema(
            merge_entry_options(self._wizard_options),
            temperature_candidates,
            humidity_candidates,
        )
        if user_input is not None:
            self._wizard_options = merge_entry_options(
                {
                    **self._wizard_options,
                    **_normalize_options(user_input),
                }
            )
            return await self.async_step_visibility()
        return self.async_show_form(step_id="sensor_types", data_schema=schema)

    async def async_step_visibility(self, user_input: dict[str, Any] | None = None):
        rooms = self._current_rooms()
        current_visibility = self._wizard_options.get(CONF_ROOM_VISIBILITY, {})
        if not isinstance(current_visibility, Mapping):
            current_visibility = {}
        schema, self._visibility_field_mapping = _build_visibility_schema(
            rooms,
            current_visibility,
            _localized_field_labels(self.hass),
        )
        if user_input is not None:
            visibility = dict(current_visibility)
            for field_name, area_id in self._visibility_field_mapping.items():
                visibility[area_id] = bool(user_input.get(field_name, False))
            self._wizard_options[CONF_ROOM_VISIBILITY] = visibility
            return await self.async_step_detections()
        if not rooms:
            return await self.async_step_detections()
        return self.async_show_form(step_id="visibility", data_schema=schema)

    async def async_step_detections(self, user_input: dict[str, Any] | None = None):
        rooms = self._current_rooms()
        current_settings = self._wizard_options.get(CONF_ROOM_DETECTION_SETTINGS, {})
        if not isinstance(current_settings, Mapping):
            current_settings = {}
        schema, self._detection_field_mapping = _build_detection_schema(
            rooms,
            current_settings,
            _localized_field_labels(self.hass),
        )
        if user_input is not None:
            detection_settings = {
                area_id: dict(settings)
                for area_id, settings in current_settings.items()
                if isinstance(settings, Mapping)
            }
            for field_name, (area_id, setting_key, scale) in self._detection_field_mapping.items():
                value = user_input.get(field_name)
                detection_settings.setdefault(area_id, {})[setting_key] = (
                    value * scale if scale != 1.0 else value
                )
            self._wizard_options[CONF_ROOM_DETECTION_SETTINGS] = detection_settings
            return await self.async_step_room_overrides()
        if not rooms:
            return await self.async_step_room_overrides()
        return self.async_show_form(step_id="detections", data_schema=schema)

    async def async_step_room_overrides(self, user_input: dict[str, Any] | None = None):
        pending_options = merge_entry_options(self._wizard_options)
        room_sources = self._current_rooms()
        if not room_sources:
            return self._create_wizard_entry(pending_options)

        temperature_candidates, humidity_candidates = _discover_outdoor_candidates(self.hass)
        current_overrides = pending_options.get(CONF_ROOM_OUTDOOR_OVERRIDES, {})
        if not isinstance(current_overrides, Mapping):
            current_overrides = {}

        schema, self._room_override_field_mapping = _build_room_override_schema(
            room_sources,
            temperature_candidates,
            humidity_candidates,
            current_overrides,
            _localized_field_labels(self.hass),
        )
        errors: dict[str, str] = {}
        if user_input is not None:
            available_entity_ids = _available_sensor_entity_ids(self.hass)
            room_overrides = {
                str(area_id): dict(override)
                for area_id, override in current_overrides.items()
                if isinstance(override, Mapping)
            }
            for area_id, _area_name in room_sources:
                room_overrides.pop(area_id, None)

            for field_name, (area_id, override_key) in self._room_override_field_mapping.items():
                entity_id = str(user_input.get(field_name, "")).strip()
                if not entity_id:
                    continue
                if entity_id not in available_entity_ids:
                    errors["base"] = "invalid_selected_entity"
                    break
                room_overrides.setdefault(area_id, {})[override_key] = entity_id

            if not errors:
                self._wizard_options[CONF_ROOM_OUTDOOR_OVERRIDES] = room_overrides
                return self._create_wizard_entry(merge_entry_options(self._wizard_options))

        return self.async_show_form(
            step_id="room_overrides",
            data_schema=schema,
            errors=errors,
        )

    def _create_wizard_entry(self, options: Mapping[str, Any]):
        raise NotImplementedError


class LueftenConfigFlow(_LueftenWizardSteps, config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        self._initialize_wizard(build_default_options())
        return await self.async_step_areas()

    def _create_wizard_entry(self, options: Mapping[str, Any]):
        return self.async_create_entry(title="Lüften", data={}, options=dict(options))

    @staticmethod
    def async_get_options_flow(config_entry: ConfigEntry):
        return LueftenOptionsFlow(config_entry)


class LueftenOptionsFlow(_LueftenWizardSteps, config_entries.OptionsFlow):
    def __init__(self, config_entry: ConfigEntry) -> None:
        self._config_entry = config_entry

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        self._initialize_wizard(self._config_entry.options)
        return await self.async_step_areas()

    def _create_wizard_entry(self, options: Mapping[str, Any]):
        return self.async_create_entry(title="", data=dict(options))
