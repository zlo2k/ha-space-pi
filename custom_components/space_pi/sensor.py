"""Native sensors for history, graphs and automations."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE, UnitOfTemperature, UnitOfTime

from .api import MATERIALS
from .entity import ChamberEntity

PARALLEL_UPDATES = 0
METRICS = {
    "temperature": (SensorDeviceClass.TEMPERATURE, UnitOfTemperature.CELSIUS),
    "humidity": (SensorDeviceClass.HUMIDITY, PERCENTAGE),
    "remaining": (SensorDeviceClass.DURATION, UnitOfTime.SECONDS),
    "target": (SensorDeviceClass.TEMPERATURE, UnitOfTemperature.CELSIUS),
    "material": (None, None),
}


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(ChamberSensor(entry.runtime_data, side, key)
                       for side in range(2) for key in METRICS)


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
