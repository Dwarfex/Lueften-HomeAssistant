# Lüften

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Dwarfex&repository=Lueften-HomeAssistant&category=integration)

> **Lüften** *(noun)*: A uniquely German cultural ritual involving the simultaneous opening of every window in a building, usually during the least convenient weather imaginable, to combat the existential threat known as *stale air*. Failure to participate may result in judgment from nearby Germans.

**Lüften** brings this sacred German tradition to Home Assistant.

The integration analyzes your indoor climate and creates binary sensors that tell you **when you should air out a room or an entire floor** based on temperature and/or humidity.

## Features

- Automatically creates sensors for selected rooms and eligible floors that have the required climate sensors.
- Detect when airing out would reduce **temperature**.
- Detect when airing out would reduce **absolute humidity**.
- Provides a generic **"Should Lüften"** sensor that combines all enabled conditions.
- Aggregates room recommendations into floor-level recommendations.
- Configure exactly which sensor types should be created.
- Select which rooms get entities and hide generated room entities by default without disabling them.
- Detect showering and window-open ventilation from changes in room absolute humidity.

## Generated Sensors

Depending on your configuration, the integration can create the following binary sensors for each room:

- **Should Lüften** (generic)
- **Lüften to reduce temperature**
- **Lüften to reduce absolute humidity**
- **Showering detected**
- **Ventilating / window open detected**

The generic **Should Lüften** sensor is `on` whenever **any enabled Lüften condition** for that room is `on`.

For each floor, the same sensor types can be created:

- **Should Lüften**
- **Lüften to reduce temperature**
- **Lüften to reduce absolute humidity**

Floor sensors aggregate the state of selected rooms on that floor.
The integration automatically discovers Home Assistant **floors** and **areas (rooms)**; all eligible areas are selected by default during setup, and saved room selection controls which room entities and floor aggregates are created.
## Configuration

The integration allows you to choose which sensor types should be created.

For example, you can enable only:

- Temperature-based Lüften sensors
- Humidity-based Lüften sensors
- Both

If a sensor type is disabled, it will not be created.

### Room setup and humidity event detection

The setup wizard first lets you select the areas that should receive Lüften entities. All discovered eligible areas are selected by default. After saving an explicit selection, newly discovered areas remain excluded until selected in **Settings → Devices & Services → Lüften → Configure**.

The wizard and Options Flow use the same settings, so room selection, global sensor types, per-room default visibility, shower detection, ventilation detection, and room-specific outdoor references can all be changed later. Hiding an entity marks it hidden in Home Assistant but leaves it enabled and available to automations.

Shower detection uses a rising indoor absolute-humidity trend; ventilation detection uses a falling trend and reports whether outdoor absolute humidity supports the event. The defaults are `+0.8 g/m³/min` for showering, `-1.0 g/m³/min` for ventilation, and a two-minute trend window. Each selected room can disable either detection or adjust its rate, window, and hold limits. If outdoor humidity is unavailable or the indoor/outdoor gap is below `0.5 g/m³`, ventilation falls back to the indoor trend and exposes the reason in diagnostic attributes.

### Floor Threshold

You can define how many rooms on a floor must recommend Lüften before the floor-level sensor becomes `on`.

Default:

```yaml
floor_threshold: 1
```

This means that if **at least one room** recommends Lüften, the floor sensor will also recommend Lüften.

## Requirements

The integration automatically detects rooms and floors that contain supported sensors.

Depending on the enabled features, a room should provide:

- Air temperature sensor
- Relative humidity sensor

Rooms without the required sensors for a given feature are simply ignored.

## Installation

### HACS (Recommended)

1. Open **HACS**.
2. Navigate to **Integrations**.
3. Search for **Lüften**.
4. Install the integration.
5. Restart Home Assistant.
6. Add the integration from **Settings → Devices & Services**.

## Philosophy

Lüften doesn't try to automate your windows.

It simply tells you, with stereotypical German confidence, when it's time to open them.

