"""Running status and chamber-targeted actions for the dashboard card."""

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity

from .api import SIDES
from .entity import ChamberEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(Running(entry.runtime_data, side, "running") for side in range(2))


class Running(ChamberEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.RUNNING

    @property
    def is_on(self):
        if self.chamber.get("demo") is False:
            return self.chamber["running"]
        return self.chamber["remaining"] > 0

    @property
    def extra_state_attributes(self):
        attrs = dict(self.chamber, chamber=SIDES[self.side], space_pi_device=self.identity,
                     control=self.coordinator.can_control(self.chamber))
        attrs.pop("_diagnostics", None)
        if attrs.pop("demo", True):
            attrs["demo"] = True
        return attrs

    async def async_start_demo(self, material, target, minutes, revision=None):
        await self.coordinator.action(self.side, "start", revision,
                                      material=material, target=target, minutes=minutes)

    async def async_stop_demo(self, revision=None):
        await self.coordinator.action(self.side, "stop", revision)

    async def async_start_drying(self, target, minutes, revision=None):
        await self.coordinator.action(self.side, "start", revision, physical=True,
                                      target=target, minutes=minutes)

    async def async_stop_drying(self, revision=None):
        await self.coordinator.action(self.side, "stop", revision, physical=True)
