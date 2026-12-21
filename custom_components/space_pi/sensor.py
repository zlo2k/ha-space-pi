"""Native sensors for history, graphs and automations."""

from time import monotonic

from homeassistant.components.logbook import async_log_entry
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import EntityCategory, PERCENTAGE, UnitOfTemperature, UnitOfTime
from homeassistant.core import callback

from .api import DOMAIN, MATERIALS, RESET_REASONS, device_name
from .entity import ChamberEntity, SpacePiEntity

PARALLEL_UPDATES = 0
METRICS = {
    "temperature": (SensorDeviceClass.TEMPERATURE, UnitOfTemperature.CELSIUS),
    "humidity": (SensorDeviceClass.HUMIDITY, PERCENTAGE),
    "remaining": (SensorDeviceClass.DURATION, UnitOfTime.SECONDS),
    "target": (SensorDeviceClass.TEMPERATURE, UnitOfTemperature.CELSIUS),
    "material": (None, None),
}


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    entities = [ChamberSensor(coordinator, side, key) for side in range(2) for key in METRICS]
    if "_diagnostics" in coordinator.data[0]:
        entities.extend(DiagnosticSensor(coordinator, key)
                        for key in ("esp_uptime", "gd32_uptime", "reset_reason"))
    async_add_entities(entities)


class DiagnosticSensor(SpacePiEntity, SensorEntity):
    """Track reboots between successful samples, including across outages."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, metric):
        super().__init__(coordinator)
        self.metric = self._attr_translation_key = metric
        self._attr_unique_id = f"{self.identity}_{metric}"
        if metric == "reset_reason":
            self._attr_device_class = SensorDeviceClass.ENUM
            self._attr_options = list(RESET_REASONS)
            self._attr_icon = "mdi:restart-alert"
        else:
            self._attr_device_class = SensorDeviceClass.DURATION
            self._attr_native_unit_of_measurement = UnitOfTime.SECONDS
        self._previous = self.diag
        self._sampled = monotonic()
        self._wraps = 0

    @property
    def diag(self):
        return self.coordinator.data[0].get("_diagnostics", {})

    @property
    def native_value(self):
        if self.metric == "gd32_uptime":
            tick = self.diag.get("board_ms")
            return None if tick is None else (tick + self._wraps * 2**32) // 1000
        return self.diag.get(self.metric)

    @property
    def available(self):
        return super().available and self.native_value is not None

    @callback
    def _handle_coordinator_update(self):
        if self.available and self.metric != "reset_reason":
            last, current, now = self._previous, self.diag, monotonic()
            esp = self.metric == "esp_uptime"
            key = "esp_uptime" if esp else "board_ms"
            reboot = last.get(key) is not None and current[key] < last[key]
            if esp and last.get("boot_id") is not None and current["boot_id"] is not None:
                reboot |= last["boot_id"] != current["boot_id"]
            if reboot and not esp:
                # The GD32 counter wraps every 49.7 days. Allow for frame age.
                delta = (current[key] - last[key]) % 2**32
                if abs(delta/1000 - (now-self._sampled)) <= 6:
                    self._wraps += 1
                    reboot = False
                else:
                    self._wraps = 0
            if reboot:
                chip = "ESP32" if esp else "GD32"
                ru = self.hass.config.language == "ru"
                msg = f"Обнаружен перезапуск {chip}" if ru else f"{chip} restart detected"
                if esp and current["reset_reason"]:
                    msg += f" ({current['reset_reason']})"
                async_log_entry(self.hass, device_name(self.identity), msg, DOMAIN, self.entity_id)
            self._previous, self._sampled = current, now
        super()._handle_coordinator_update()


class ChamberSensor(ChamberEntity, SensorEntity):
    def __init__(self, coordinator, side, metric):
        super().__init__(coordinator, side, metric)
        self.metric = metric
        self._attr_device_class, self._attr_native_unit_of_measurement = METRICS[metric]
        if metric in ("temperature", "humidity"):
            self._attr_state_class = SensorStateClass.MEASUREMENT
        if metric == "material":
            self._attr_icon = "mdi:printer-3d-nozzle-outline"

    @property
    def available(self):
        return super().available and self.native_value is not None

    @property
    def native_value(self):
        if self.metric == "material" and self.chamber.get("demo") is False:
            return self.chamber["material_name"]
        value = self.chamber[self.metric]
        return MATERIALS[value] if self.metric == "material" else value
