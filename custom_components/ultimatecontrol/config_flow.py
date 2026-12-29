"""Config flow for UltimateControl."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_SCAN_INTERVAL
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
    SelectSelector,
    SelectSelectorConfig,
    TextSelectorType,
)
from .api import (
    UltimateApi,
    UltimateApiError,
    UltimateAuthError,
    UltimateConnectionError,
)
from .device_type import (
    DEVICE_TYPES,
    TYPE_SID_PLAYER,
    detect_device_type,
    resolve_device_type,
)
from .const import (
    DEFAULT_FAVORITES_FOLDER,
    CONF_DEVICE_TYPE,
    CONF_FAVORITES_COPY,
    CONF_FAVORITES_FOLDER,
    CONF_HOST,
    CONF_NAME,
    CONF_PASSWORD,
    CONF_PORT,
    DEFAULT_NAME,
    DEFAULT_SID_PLAYER_NAME,
    SID_PLAYER_UNIQUE_ID,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)

MIN_SCAN_INTERVAL = 5
MAX_SCAN_INTERVAL = 3600

STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): TextSelector(
            TextSelectorConfig(type=TextSelectorType.TEXT)
        ),
        vol.Optional(CONF_PORT, default=DEFAULT_PORT): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=65535)
        ),
        vol.Optional(CONF_PASSWORD): TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        ),
        vol.Optional(CONF_NAME, default=DEFAULT_NAME): TextSelector(
            TextSelectorConfig(type=TextSelectorType.TEXT)
        ),
    }
)

OPTIONS_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): vol.All(
            vol.Coerce(int), vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL)
        ),
        vol.Optional(CONF_PASSWORD): TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        ),
    }
)


def _schema_with_defaults(schema: vol.Schema, defaults: dict[str, Any]) -> vol.Schema:
    """Return a schema with the given default values applied."""
    return schema.extend(defaults) if defaults else schema


class UltimateControlConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for UltimateControl."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Offer the two kinds of entry: a real Ultimate or the virtual player."""
        return self.async_show_menu(
            step_id="user", menu_options=["ultimate", "sid_player"]
        )

    async def async_step_sid_player(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Add the virtual SID player (one per installation, no hardware)."""
        await self.async_set_unique_id(SID_PLAYER_UNIQUE_ID)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            return self.async_create_entry(
                title=user_input.get(CONF_NAME) or DEFAULT_SID_PLAYER_NAME,
                data={CONF_DEVICE_TYPE: TYPE_SID_PLAYER},
            )
        return self.async_show_form(
            step_id="sid_player",
            data_schema=vol.Schema(
                {
                    vol.Optional(
                        CONF_NAME, default=DEFAULT_SID_PLAYER_NAME
                    ): TextSelector(TextSelectorConfig(type=TextSelectorType.TEXT))
                }
            ),
        )

    async def async_step_ultimate(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the device address and verify the device answers."""
        errors: dict[str, str] = {}

        if user_input is not None:
            api = UltimateApi(
                async_get_clientsession(self.hass),
                host=user_input[CONF_HOST].strip(),
                port=user_input.get(CONF_PORT, DEFAULT_PORT),
                password=user_input.get(CONF_PASSWORD) or None,
            )
            try:
                info = await api.async_test_connection()
            except UltimateAuthError:
                errors["base"] = "invalid_auth"
            except UltimateConnectionError:
                errors["base"] = "cannot_connect"
            except UltimateApiError:
                errors["base"] = "not_an_ultimate"
            else:
                await self.async_set_unique_id(
                    info.get("unique_id") or user_input[CONF_HOST],
                    raise_on_progress=False,
                )
                self._abort_if_unique_id_configured()

                name = user_input.get(CONF_NAME) or info.get("hostname") or DEFAULT_NAME
                self._pending = {
                    "title": name,
                    "data": {
                        CONF_HOST: user_input[CONF_HOST].strip(),
                        CONF_PORT: user_input.get(CONF_PORT, DEFAULT_PORT),
                        CONF_PASSWORD: user_input.get(CONF_PASSWORD) or None,
                    },
                }
                detected = detect_device_type(info)
                if detected is not None:
                    return self._create(detected)
                # /v1/info did not name a known product: let the user say.
                return await self.async_step_device_type()

        return self.async_show_form(
            step_id="ultimate",
            data_schema=_schema_with_defaults(
                STEP_USER_SCHEMA, user_input or {}
            ),
            errors=errors,
        )

    def _create(self, device_type: str) -> ConfigFlowResult:
        """Create the entry with the device type stored in its data."""
        data = {**self._pending["data"], CONF_DEVICE_TYPE: device_type}
        return self.async_create_entry(title=self._pending["title"], data=data)

    async def async_step_device_type(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask which kind of Ultimate this is, when it could not be detected."""
        if user_input is not None:
            return self._create(user_input[CONF_DEVICE_TYPE])
        return self.async_show_form(
            step_id="device_type",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_DEVICE_TYPE): SelectSelector(
                        SelectSelectorConfig(
                            options=list(DEVICE_TYPES),
                            translation_key="device_type",
                            mode="dropdown",
                        )
                    )
                }
            ),
        )

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> ConfigFlowResult:
        """Start re-authentication when the network password is wrong."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for a new network password."""
        entry: ConfigEntry | None = self._get_reauth_entry()
        errors: dict[str, str] = {}

        if user_input is not None and entry is not None:
            api = UltimateApi(
                async_get_clientsession(self.hass),
                host=entry.data[CONF_HOST],
                port=entry.data.get(CONF_PORT, DEFAULT_PORT),
                password=user_input.get(CONF_PASSWORD) or None,
            )
            try:
                await api.async_test_connection()
            except UltimateAuthError:
                errors["base"] = "invalid_auth"
            except UltimateConnectionError:
                errors["base"] = "cannot_connect"
            except UltimateApiError:
                errors["base"] = "not_an_ultimate"
            else:
                return self.async_update_reload_and_abort(
                    entry,
                    data_updates={CONF_PASSWORD: user_input.get(CONF_PASSWORD) or None},
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_PASSWORD): TextSelector(
                        TextSelectorConfig(type=TextSelectorType.PASSWORD)
                    )
                }
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: ConfigEntry,
    ) -> UltimateControlOptionsFlow:
        """Return the options flow."""
        return UltimateControlOptionsFlow()


class UltimateControlOptionsFlow(OptionsFlow):
    """Options: poll interval and network password."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options."""
        if self.config_entry.data.get(CONF_DEVICE_TYPE) == TYPE_SID_PLAYER:
            return self.async_abort(reason="no_options")
        errors: dict[str, str] = {}

        if user_input is not None:
            new_password = user_input.get(CONF_PASSWORD)
            entry = self.config_entry
            api = UltimateApi(
                async_get_clientsession(self.hass),
                host=entry.data[CONF_HOST],
                port=entry.data.get(CONF_PORT, DEFAULT_PORT),
                password=new_password or None,
            )
            try:
                await api.async_get_info()
            except UltimateAuthError:
                errors["base"] = "invalid_auth"
            except (UltimateConnectionError, UltimateApiError):
                errors["base"] = "cannot_connect"
            else:
                updated = dict(entry.data)
                if new_password is not None:
                    updated[CONF_PASSWORD] = new_password or None
                if user_input.get(CONF_DEVICE_TYPE) in DEVICE_TYPES:
                    updated[CONF_DEVICE_TYPE] = user_input[CONF_DEVICE_TYPE]
                if updated != dict(entry.data):
                    self.hass.config_entries.async_update_entry(entry, data=updated)
                # The favourites settings live in the dashboard (gear page);
                # keep whatever they stored.
                return self.async_create_entry(
                    data={
                        **dict(self.config_entry.options),
                        CONF_SCAN_INTERVAL: user_input[CONF_SCAN_INTERVAL],
                    }
                )

        current = {
            CONF_SCAN_INTERVAL: self.config_entry.options.get(
                CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
            ),
        }
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_SCAN_INTERVAL,
                    description={"suggested_value": current[CONF_SCAN_INTERVAL]},
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_SCAN_INTERVAL,
                        max=MAX_SCAN_INTERVAL,
                        step=1,
                        mode=NumberSelectorMode.BOX,
                        unit_of_measurement="s",
                    )
                ),
                vol.Optional(CONF_PASSWORD): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
                vol.Optional(
                    CONF_DEVICE_TYPE,
                    default=resolve_device_type(
                        self.config_entry.data.get(CONF_DEVICE_TYPE),
                        (getattr(self.config_entry, "runtime_data", None) or None)
                        and self.config_entry.runtime_data.info,
                    ),
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=list(DEVICE_TYPES),
                        translation_key="device_type",
                        mode="dropdown",
                    )
                ),
            }
        )
        return self.async_show_form(
            step_id="init", data_schema=schema, errors=errors
        )
