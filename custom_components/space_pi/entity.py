"""Common device and chamber identifiers."""

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import DOMAIN, SIDES, device_name


class SpacePiEntity(CoordinatorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator):
        super().__init__(coordinator)
        self.identity = coordinator.config_entry.unique_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self.identity)}, name=device_name(self.identity),
            configuration_url=f"http://{coordinator.panel.host}/",
            model="Space Pi Connect · ESP32-C3", sw_version=coordinator.panel.version,
        )


class ChamberEntity(SpacePiEntity):
    def __init__(self, coordinator, side, metric):
        super().__init__(coordinator)
        self.side = side
        self._attr_unique_id = f"{self.identity}_{SIDES[side]}_{metric}"
        self._attr_translation_key = f"{SIDES[side]}_{metric}"

    @property
    def chamber(self):
        return self.coordinator.data[self.side]

    @property
    def available(self):
        return super().available and not self.chamber.get("offline")
