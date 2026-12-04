from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from math import isfinite
from typing import Any


MAX_HISTORY_SECONDS = 600.0
MAX_SAMPLES = 120


@dataclass(frozen=True)
class HumidityDetectionConfig:
    shower_enabled: bool = True
    ventilation_enabled: bool = True
    shower_rate_gm3_per_min: float = 0.8
    ventilation_rate_gm3_per_min: float = -1.0
    window_seconds: float = 120.0
    minimum_shower_rise_gm3: float = 1.0
    minimum_outdoor_gap_gm3: float = 0.5
    shower_max_hold_seconds: float = 900.0
    ventilation_max_hold_seconds: float = 600.0
    ventilation_clear_rate_gm3_per_min: float = -0.15
    max_sample_age_seconds: float = 600.0


@dataclass(frozen=True)
class HumiditySample:
    timestamp: float
    absolute_humidity_gm3: float


@dataclass(frozen=True)
class HumidityDetectionResult:
    showering: bool
    ventilating: bool
    rate_of_change_gm3_per_min: float | None
    indoor_absolute_humidity_gm3: float | None
    outdoor_absolute_humidity_gm3: float | None
    plausibility_status: str
    detection_source: str = "automatic_ah_derivative"


@dataclass(frozen=True)
class HumidityDetectionState:
    source_id: str | None = None
    samples: tuple[HumiditySample, ...] = ()
    shower_started_at: float | None = None
    ventilation_started_at: float | None = None

    def observe(
        self,
        *,
        timestamp: float,
        indoor_absolute_humidity_gm3: float,
        outdoor_absolute_humidity_gm3: float | None,
        source_id: str,
        config: HumidityDetectionConfig,
    ) -> HumidityDetectionState:
        if (
            not _valid_number(timestamp)
            or not _valid_number(indoor_absolute_humidity_gm3)
            or indoor_absolute_humidity_gm3 < 0.0
            or not source_id
        ):
            if (
                _valid_number(timestamp)
                and (not self.samples or timestamp >= self.samples[-1].timestamp)
            ):
                return self.advance(timestamp, config)
            return self

        state = self if self.source_id == source_id else HumidityDetectionState(source_id=source_id)
        if state.samples and timestamp <= state.samples[-1].timestamp:
            return state
        if state.samples and timestamp - state.samples[-1].timestamp > config.max_sample_age_seconds:
            state = state.advance(timestamp, config)

        samples = _prune_samples(
            (*state.samples, HumiditySample(timestamp, indoor_absolute_humidity_gm3)),
            timestamp,
        )
        rate = _smoothed_rate(samples, timestamp, config.window_seconds)
        delta = _trend_delta(samples, timestamp, config.window_seconds)
        shower_started_at = state.shower_started_at
        ventilation_started_at = state.ventilation_started_at

        if (
            config.ventilation_enabled
            and rate is not None
            and rate <= config.ventilation_rate_gm3_per_min
        ):
            shower_started_at = None
            if ventilation_started_at is None:
                ventilation_started_at = timestamp
        elif (
            config.shower_enabled
            and rate is not None
            and delta is not None
            and rate >= config.shower_rate_gm3_per_min
            and delta >= config.minimum_shower_rise_gm3
        ):
            ventilation_started_at = None
            if shower_started_at is None:
                shower_started_at = timestamp

        return HumidityDetectionState(
            source_id=source_id,
            samples=samples,
            shower_started_at=shower_started_at,
            ventilation_started_at=ventilation_started_at,
        ).advance(timestamp, config)

    def advance(
        self,
        timestamp: float,
        config: HumidityDetectionConfig,
    ) -> HumidityDetectionState:
        if not _valid_number(timestamp):
            return self
        samples = _prune_samples(self.samples, timestamp)
        latest = samples[-1] if samples else None
        if latest is None or timestamp - latest.timestamp > config.max_sample_age_seconds:
            shower_started_at = None
            ventilation_started_at = None
        else:
            shower_started_at = self.shower_started_at
            ventilation_started_at = self.ventilation_started_at

        if not config.shower_enabled or (
            shower_started_at is not None
            and (
                not _valid_number(shower_started_at)
                or timestamp - shower_started_at >= config.shower_max_hold_seconds
            )
        ):
            shower_started_at = None
        elif shower_started_at is not None:
            rate = _smoothed_rate(samples, timestamp, config.window_seconds)
            if rate is not None and rate < config.shower_rate_gm3_per_min:
                shower_started_at = None
        if not config.ventilation_enabled:
            ventilation_started_at = None
        elif ventilation_started_at is not None:
            rate = _smoothed_rate(samples, timestamp, config.window_seconds)
            if (
                not _valid_number(ventilation_started_at)
                or timestamp - ventilation_started_at >= config.ventilation_max_hold_seconds
                or (rate is not None and rate >= config.ventilation_clear_rate_gm3_per_min)
            ):
                ventilation_started_at = None

        return HumidityDetectionState(
            source_id=self.source_id,
            samples=samples,
            shower_started_at=shower_started_at,
            ventilation_started_at=ventilation_started_at,
        )

    def result(
        self,
        *,
        timestamp: float,
        outdoor_absolute_humidity_gm3: float | None,
        config: HumidityDetectionConfig,
    ) -> HumidityDetectionResult:
        state = self.advance(timestamp, config)
        latest = state.samples[-1] if state.samples else None
        fresh = (
            latest is not None
            and timestamp >= latest.timestamp
            and timestamp - latest.timestamp <= config.max_sample_age_seconds
        )
        indoor = latest.absolute_humidity_gm3 if fresh and latest else None
        rate = _smoothed_rate(state.samples, timestamp, config.window_seconds) if fresh else None
        if not _valid_number(indoor) or not _valid_number(outdoor_absolute_humidity_gm3):
            plausibility = "outdoor_unavailable"
        elif indoor - outdoor_absolute_humidity_gm3 < config.minimum_outdoor_gap_gm3:
            plausibility = "gap_too_small"
        else:
            plausibility = "plausible"
        return HumidityDetectionResult(
            showering=state.shower_started_at is not None,
            ventilating=state.ventilation_started_at is not None,
            rate_of_change_gm3_per_min=rate,
            indoor_absolute_humidity_gm3=indoor,
            outdoor_absolute_humidity_gm3=(
                outdoor_absolute_humidity_gm3
                if _valid_number(outdoor_absolute_humidity_gm3)
                else None
            ),
            plausibility_status=plausibility,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "samples": [
                {
                    "timestamp": sample.timestamp,
                    "absolute_humidity_gm3": sample.absolute_humidity_gm3,
                }
                for sample in self.samples
            ],
            "shower_started_at": self.shower_started_at,
            "ventilation_started_at": self.ventilation_started_at,
        }

    @classmethod
    def from_dict(
        cls,
        value: object,
        *,
        now: float,
        source_id: str,
        config: HumidityDetectionConfig,
    ) -> HumidityDetectionState:
        if not isinstance(value, Mapping) or value.get("source_id") != source_id:
            return cls(source_id=source_id)
        if not _valid_number(now):
            return cls(source_id=source_id)
        raw_samples = value.get("samples")
        if not isinstance(raw_samples, Sequence) or isinstance(raw_samples, (str, bytes)):
            return cls(source_id=source_id)
        samples: list[HumiditySample] = []
        for raw in raw_samples[-MAX_SAMPLES:]:
            if not isinstance(raw, Mapping):
                return cls(source_id=source_id)
            sample_time = raw.get("timestamp")
            humidity = raw.get("absolute_humidity_gm3")
            if (
                not _valid_number(sample_time)
                or not _valid_number(humidity)
                or humidity < 0.0
                or sample_time > now
                or now - sample_time > MAX_HISTORY_SECONDS
                or (samples and sample_time <= samples[-1].timestamp)
            ):
                return cls(source_id=source_id)
            samples.append(HumiditySample(sample_time, humidity))
        shower_started_at = _restore_event_time(
            value.get("shower_started_at"), now, config.shower_max_hold_seconds
        )
        ventilation_started_at = _restore_event_time(
            value.get("ventilation_started_at"), now, config.ventilation_max_hold_seconds
        )
        if shower_started_at is False or ventilation_started_at is False:
            return cls(source_id=source_id)
        return cls(
            source_id=source_id,
            samples=tuple(samples),
            shower_started_at=shower_started_at,
            ventilation_started_at=ventilation_started_at,
        ).advance(now, config)


def _restore_event_time(value: object, now: float, max_age: float) -> float | None | bool:
    if value is None:
        return None
    if not _valid_number(value) or value > now or now - value > max_age:
        return False
    return value


def _valid_number(value: object) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float)) and isfinite(value)


def _prune_samples(samples: Sequence[HumiditySample], now: float) -> tuple[HumiditySample, ...]:
    return tuple(
        [sample for sample in samples if now >= sample.timestamp and now - sample.timestamp <= MAX_HISTORY_SECONDS][
            -MAX_SAMPLES:
        ]
    )


def _smoothed_rate(
    samples: Sequence[HumiditySample],
    timestamp: float,
    window_seconds: float,
) -> float | None:
    window = _samples_in_window(samples, timestamp, window_seconds)
    if len(window) < 2:
        return None
    elapsed = window[-1].timestamp - window[0].timestamp
    if elapsed < min(window_seconds / 4.0, 30.0):
        return None
    return (window[-1].absolute_humidity_gm3 - window[0].absolute_humidity_gm3) * 60.0 / elapsed


def _trend_delta(
    samples: Sequence[HumiditySample],
    timestamp: float,
    window_seconds: float,
) -> float | None:
    window = _samples_in_window(samples, timestamp, window_seconds)
    if len(window) < 2:
        return None
    return window[-1].absolute_humidity_gm3 - window[0].absolute_humidity_gm3


def _samples_in_window(
    samples: Sequence[HumiditySample],
    timestamp: float,
    window_seconds: float,
) -> list[HumiditySample]:
    if not _valid_number(window_seconds) or window_seconds <= 0.0:
        return []
    return [
        sample
        for sample in samples
        if timestamp - window_seconds <= sample.timestamp <= timestamp
    ]
