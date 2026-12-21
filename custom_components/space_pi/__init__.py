"""Space Pi Connect: local chamber telemetry and explicit, revision-checked actions."""

import asyncio
from datetime import timedelta
import logging
from pathlib import Path

try:
    import probatio as vol
except ImportError:
    import voluptuous as vol

from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import CONF_HOST, CONF_PASSWORD, Platform
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers import config_validation as cv, service
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.loader import async_get_integration

from .api import DOMAIN, Conflict, InvalidKey, Panel, PanelError, device_name

PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
CARD_PATH = "/space_pi/space-pi-card.js"


class SpacePiCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        super().__init__(hass, logging.getLogger(__name__), name=DOMAIN,
                         config_entry=entry, update_interval=timedelta(seconds=5),
                         always_update=False)
        self.panel = Panel(async_get_clientsession(hass), entry.data[CONF_HOST], entry.data.get(CONF_PASSWORD, ""))
        self.demo_control = entry.data.get("control", False)
        self.rx_control = entry.data.get("rx_control", False)
        self.lock = asyncio.Lock()

    async def _async_setup(self):
        try:
            if await self.panel.identify() != self.config_entry.unique_id:
                raise UpdateFailed("Unexpected Space Pi device")
        except InvalidKey as err:
            raise ConfigEntryAuthFailed("Panel key required") from err
        except PanelError as err:
            raise UpdateFailed("Check Space Pi address and panel key") from err

    async def _async_update_data(self):
        async with self.lock:
            try:
                return await self.panel.read(allow_offline=True)
            except InvalidKey as err:
                raise ConfigEntryAuthFailed("Panel key required") from err
            except PanelError as err:
                raise UpdateFailed("Cannot read Space Pi chamber data") from err

    def can_control(self, c):
        if c.get("demo") is False:
            return self.rx_control and c["rx1"]
        return self.demo_control

    async def action(self, side, op, revision, *, physical=False, **params):
        # A legacy grant or service can never select an RX1 endpoint.
        if not (self.rx_control if physical else self.demo_control):
            raise HomeAssistantError("Chamber control is disabled")
        async with self.lock:
            try:
                if await self.panel.identify() != self.config_entry.unique_id:
                    raise PanelError("Unexpected device")
                before = await self.panel.read()
                c = before[side]
                running = c.get("running", bool(c["remaining"]))
                if ((c.get("demo") is False) != physical or not self.can_control(c)
                        or (revision is not None and revision != c["revision"])
                        or running is not (op == "stop")):
                    self.async_set_updated_data(before)
                    raise Conflict
                try:
                    if physical:
                        after = await self.panel.drying(side, c, op == "start", params)
                    else:
                        payload = dict(op=op, side=side, revision=c["revision"], **params)
                        after = await self.panel.command(payload)
                except PanelError:
                    # An ambiguous write may already have succeeded. Refresh once, never replay.
                    self.async_set_updated_data(await self.panel.read())
                    raise
                self.async_set_updated_data(after)
                if physical:
                    return
                confirmed = after[side]
                if (confirmed["revision"] != c["revision"]+1 or
                        bool(confirmed["remaining"]) != (op == "start") or
                        any(confirmed[k] != v for k,v in params.items())):
                    raise Conflict
            except Conflict as err:
                raise HomeAssistantError("Check current chamber state") from err
            except PanelError as err:
                raise HomeAssistantError("No confirmation from Space Pi") from err


async def async_setup(hass, config):
    # Register exactly one public JS file, never the component directory.
    # Headless Core instances still support the entities and actions.
    if "frontend" in hass.config.components:
        version = (await async_get_integration(hass, DOMAIN)).version
        card = Path(__file__).parent / "frontend" / "space-pi-card.js"
        await hass.http.async_register_static_paths([
            StaticPathConfig(CARD_PATH, str(card), cache_headers=True)
        ])
        hass.data[DOMAIN] = {"url": f"{CARD_PATH}?v={version}", "registered": False}

    for action in ("start_drying", "stop_drying", "start_demo", "stop_demo"):
        schema = {vol.Optional("revision"): cv.positive_int}
        if action == "start_demo":
            schema[vol.Required("material")] = vol.In(list(range(7)))
        if action.startswith("start_"):
            schema.update({
                vol.Required("target"): vol.In(list(range(45,76))),
                vol.Required("minutes"): vol.In(list(range(30,2881,30))),
            })
        service.async_register_platform_entity_service(
            hass, DOMAIN, action, entity_domain="binary_sensor",
            schema=schema, func="async_"+action,
        )
    return True


async def async_migrate_entry(hass, entry):
    """Rename only the former generated entry title. Keep all user overrides."""
    if entry.version != 1:
        return False
    if entry.minor_version < 2:
        title = entry.title
        if entry.unique_id and title == f"{entry.unique_id} · Demo":
            title = device_name(entry.unique_id)
        hass.config_entries.async_update_entry(entry, title=title, minor_version=2)
    return True


async def async_setup_entry(hass, entry):
    # Keep the card available during a reload or if the ESP is offline at startup.
    if (card := hass.data.get(DOMAIN)) and not card["registered"]:
        frontend.add_extra_js_url(hass, card["url"])
        card["registered"] = True
    entry.runtime_data = SpacePiCoordinator(hass, entry)
    await entry.runtime_data.async_config_entry_first_refresh()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass, entry):
    """Keep the shared module until the last Space Pi has been removed."""
    if not (card := hass.data.get(DOMAIN)) or not card["registered"]:
        return
    if any(other.entry_id != entry.entry_id for other in hass.config_entries.async_entries(DOMAIN)):
        return
    frontend.remove_extra_js_url(hass, card["url"])
    card["registered"] = False
