import json
from pathlib import Path


TRANSLATION_DIR = (
    Path(__file__).parent.parent / "custom_components" / "lueften" / "translations"
)
LANGUAGES = ("en", "de", "da", "es", "fr", "pl")
WIZARD_STEPS = {"areas", "sensor_types", "visibility", "detections", "room_overrides"}
SENSOR_TYPE_FIELDS = {
    "enable_temperature",
    "enable_humidity",
    "include_generic",
    "enable_additional_info",
    "default_temperature_delta_c",
    "default_humidity_delta_gm3",
    "floor_threshold_temperature",
    "floor_threshold_humidity",
    "floor_threshold_generic",
    "rescan_interval_minutes",
    "outdoor_temperature_entity_id",
    "outdoor_humidity_entity_id",
    "room_threshold_overrides",
}


def test_all_supported_translations_include_wizard_and_detection_strings() -> None:
    for language in LANGUAGES:
        with (TRANSLATION_DIR / f"{language}.json").open(encoding="utf-8") as file:
            translation = json.load(file)

        for flow_name in ("config", "options"):
            flow = translation[flow_name]
            assert WIZARD_STEPS <= set(flow["step"])
            assert SENSOR_TYPE_FIELDS <= set(flow["step"]["sensor_types"]["data"])
            assert "invalid_selected_entity" in flow["error"]

        entities = translation["entity"]["binary_sensor"]
        assert "room_showering" in entities
        assert "room_ventilating" in entities