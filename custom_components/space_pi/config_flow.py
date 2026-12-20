"""Local configuration through Settings > Devices and services."""

try:
    import probatio as vol
except ImportError:
    import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, SOURCE_RECONFIGURE
from homeassistant.const import CONF_HOST, CONF_PASSWORD
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .api import DOMAIN, InvalidKey, Panel, PanelError, local_host


class SpacePiConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_reconfigure(self, user_input=None):
        return await self.async_step_user(user_input)

    async def async_step_user(self, user_input=None):
        errors = {}
        entry = self._get_reconfigure_entry() if self.source == SOURCE_RECONFIGURE else None
        if user_input is not None:
            try:
                host = local_host(user_input[CONF_HOST])
                key = user_input[CONF_PASSWORD].strip()
                if not key.isascii() or not key.isalnum() or not 12 <= len(key) <= 48:
                    raise InvalidKey
                panel = Panel(async_get_clientsession(self.hass), host, key)
                identity = await panel.identify()
                await panel.read()
            except ValueError:
                errors[CONF_HOST] = "invalid_host"
            except InvalidKey:
                errors["base"] = "invalid_auth"
            except PanelError:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(identity, raise_on_progress=False)
                data = {**user_input, CONF_HOST: host, CONF_PASSWORD: key}
                if entry is not None:
                    self._abort_if_unique_id_mismatch()
                    return self.async_update_reload_and_abort(entry, data_updates=data)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"{identity} · Demo",
                    data=data,
                )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required(CONF_HOST, default=entry.data[CONF_HOST] if entry else "spacepi.local"): str,
                vol.Required(CONF_PASSWORD): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
                vol.Required("control", default=entry.data["control"] if entry else False): bool,
            }),
            errors=errors,
        )
