"""Event entities: one per FS20 button (house code + address)."""

from __future__ import annotations

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import CulConfigEntry
from .const import CONF_AUTO_ADD, DOMAIN, EVENT_TYPES, signal_device, signal_frame
from .protocol import Fs20Frame, to_quaternary


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CulConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    known: set[str] = set()
    prefix = f"{entry.entry_id}_"

    # Restore buttons discovered earlier from the entity registry
    restored = []
    registry = er.async_get(hass)
    for ent in er.async_entries_for_config_entry(registry, entry.entry_id):
        if ent.domain == "event" and ent.unique_id.startswith(prefix):
            device_id = ent.unique_id[len(prefix) :]
            known.add(device_id)
            restored.append(CulFs20Button(entry, device_id))
    async_add_entities(restored)

    @callback
    def _new_frame(frame: Fs20Frame) -> None:
        if frame.device_id in known:
            return
        if not entry.options.get(CONF_AUTO_ADD, True):
            # Auto-add disabled: unknown buttons are ignored (bus event still fires)
            return
        known.add(frame.device_id)
        async_add_entities([CulFs20Button(entry, frame.device_id, frame)])

    entry.async_on_unload(
        async_dispatcher_connect(hass, signal_frame(entry.entry_id), _new_frame)
    )


class CulFs20Button(EventEntity):
    """An FS20 transmitter button."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_should_poll = False
    _attr_event_types = EVENT_TYPES

    def __init__(
        self,
        entry: CulConfigEntry,
        device_id: str,
        initial_frame: Fs20Frame | None = None,
    ) -> None:
        self._entry_id = entry.entry_id
        self._device_id = device_id
        self._initial_frame = initial_frame
        housecode, address = device_id.split("-")
        self._attr_unique_id = f"{entry.entry_id}_{device_id}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self._attr_unique_id)},
            name=(
                f"FS20 {to_quaternary(int(housecode, 16), 8)} / "
                f"{to_quaternary(int(address, 16), 4)}"
            ),
            manufacturer="ELV / eQ-3",
            model="FS20 Sender",
        )

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                signal_device(self._entry_id, self._device_id),
                self._handle_frame,
            )
        )
        if self._initial_frame is not None:
            self._handle_frame(self._initial_frame)
            self._initial_frame = None

    @callback
    def _handle_frame(self, frame: Fs20Frame) -> None:
        self._trigger_event(
            frame.event_type,
            {
                "command": frame.command,
                "level": frame.level,
                "rssi": frame.rssi,
                "housecode": frame.housecode_fs20,
                "address": frame.address_fs20,
            },
        )
        self.async_write_ha_state()
