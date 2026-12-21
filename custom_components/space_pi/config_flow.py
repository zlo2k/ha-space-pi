"""Ask for credentials only when a Space Pi explicitly requires them."""

try:
    import probatio as vol
except ImportError:
    import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, SOURCE_REAUTH, SOURCE_RECONFIGURE
from homeassistant.const import CONF_HOST, CONF_PASSWORD
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .api import DOMAIN, InvalidKey, Panel, PanelError, device_name, local_host


class ReadOnly(PanelError):
    """The selected panel only supports monitoring."""


class SpacePiConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1
    MINOR_VERSION = 2

    async def async_step_reconfigure(self, user_input=None):
        return await self.async_step_user(user_input)

    async def async_step_reauth(self, entry_data):
        self._host = entry_data[CONF_HOST]
        self._control = entry_data.get("control", False)
        self._rx_control = entry_data.get("rx_control", False)
        return await self.async_step_panel_key()

    async def _connect(self, key):
        panel = Panel(async_get_clientsession(self.hass), self._host, key)
        identity = await panel.identify()
        chambers = await panel.read()
        live = chambers[0].get("demo") is False
        enable_rx = self._rx_control if self.source == SOURCE_REAUTH else self._control
        if live and enable_rx and not chambers[0]["rx1"]:
            raise ReadOnly
        if live and enable_rx and panel.version == "0.5.0-rx1" and not panel.admin:
            raise InvalidKey
        await self.async_set_unique_id(identity, raise_on_progress=False)
        data = {CONF_HOST: self._host, "control": self._control and not live,
                "rx_control": live and enable_rx}
        if key:
            data[CONF_PASSWORD] = key
        if self.source in (SOURCE_RECONFIGURE, SOURCE_REAUTH):
            entry = (self._get_reconfigure_entry() if self.source == SOURCE_RECONFIGURE
                     else self._get_reauth_entry())
            self._abort_if_unique_id_mismatch()
            return self.async_update_reload_and_abort(entry, data=data)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=device_name(identity), data=data)

    async def async_step_user(self, user_input=None):
        errors = {}
        entry = self._get_reconfigure_entry() if self.source == SOURCE_RECONFIGURE else None
        if user_input is not None:
            try:
                self._host = local_host(user_input[CONF_HOST])
                self._control = user_input["control"]
                return await self._connect("")
            except ValueError:
                errors[CONF_HOST] = "invalid_host"
            except InvalidKey:
                return await self.async_step_panel_key()
            except ReadOnly:
                errors["base"] = "read_only"
            except PanelError:
                errors["base"] = "cannot_connect"
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required(CONF_HOST, default=entry.data[CONF_HOST] if entry else "spacepi.local"): str,
                vol.Required("control", default=entry.data.get("rx_control", False) if entry else False): bool,
            }),
            errors=errors,
        )

    async def async_step_panel_key(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                key = user_input[CONF_PASSWORD].strip()
                if not key.isascii() or not key.isalnum() or not 12 <= len(key) <= 48:
                    raise InvalidKey
                return await self._connect(key)
            except InvalidKey:
                errors["base"] = "invalid_auth"
            except ReadOnly:
                return self.async_abort(reason="read_only")
            except PanelError:
                errors["base"] = "cannot_connect"
        return self.async_show_form(
            step_id="panel_key",
            description_placeholders={"host": self._host},
            data_schema=vol.Schema({
                vol.Required(CONF_PASSWORD): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
            }),
            errors=errors,
        )
