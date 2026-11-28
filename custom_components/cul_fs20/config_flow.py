"""Config flow for CUL FS20."""

from __future__ import annotations

import asyncio
from typing import Any

import serial_asyncio_fast
import voluptuous as vol
from serial.tools import list_ports

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
)

from .const import CONF_AUTO_ADD, CONF_PORT, DEFAULT_BAUDRATE, DOMAIN


async def _probe(port: str) -> bool:
    """Open the port, ask for the firmware version and wait for an answer."""
    writer = None
    try:
        reader, writer = await serial_asyncio_fast.open_serial_connection(
            url=port, baudrate=DEFAULT_BAUDRATE
        )
        writer.write(b"V\r\n")
        await writer.drain()
        line = await asyncio.wait_for(reader.readline(), timeout=3)
        return bool(line.strip())
    except Exception:  # noqa: BLE001
        return False
    finally:
        if writer is not None:
            writer.close()


class CulFs20ConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return CulFs20OptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            port = user_input[CONF_PORT]
            await self.async_set_unique_id(port)
            self._abort_if_unique_id_configured()
            if await _probe(port):
                return self.async_create_entry(title=f"CUL ({port})", data={CONF_PORT: port})
            errors["base"] = "cannot_connect"

        ports = await self.hass.async_add_executor_job(list_ports.comports)
        options = [
            SelectOptionDict(value=p.device, label=f"{p.device} - {p.description}")
            for p in ports
        ]
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_PORT): SelectSelector(
                        SelectSelectorConfig(options=options, custom_value=True)
                    )
                }
            ),
            errors=errors,
        )


class CulFs20OptionsFlow(OptionsFlow):
    """Options: switch automatic device creation on/off."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_AUTO_ADD,
                        default=self.config_entry.options.get(CONF_AUTO_ADD, True),
                    ): bool
                }
            ),
        )
