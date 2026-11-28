"""Serial connection to the CUL."""

from __future__ import annotations

import asyncio
import logging
import time

import serial_asyncio_fast

from homeassistant.core import HomeAssistant
from homeassistant.helpers.dispatcher import async_dispatcher_send

from .const import (
    DEDUP_WINDOW,
    DEFAULT_BAUDRATE,
    EVENT_FRAME,
    RECONNECT_DELAY,
    signal_device,
    signal_frame,
)
from .protocol import Fs20Frame, parse_line

_LOGGER = logging.getLogger(__name__)


class CulHub:
    """Reads FS20 telegrams from a CUL and dispatches them inside HA."""

    def __init__(self, hass: HomeAssistant, entry_id: str, port: str) -> None:
        self.hass = hass
        self.entry_id = entry_id
        self.port = port
        self._task: asyncio.Task | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._last_raw: str | None = None
        self._last_time = 0.0

    async def async_start(self) -> None:
        self._task = self.hass.async_create_background_task(
            self._run(), name=f"cul_fs20 reader {self.port}"
        )

    async def async_stop(self) -> None:
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

    async def _run(self) -> None:
        while True:
            writer = None
            try:
                reader, writer = await serial_asyncio_fast.open_serial_connection(
                    url=self.port, baudrate=DEFAULT_BAUDRATE
                )
                self._writer = writer
                # X21 = report received telegrams incl. RSSI
                writer.write(b"X21\r\n")
                await writer.drain()
                _LOGGER.info("Connected to CUL on %s", self.port)
                while True:
                    data = await reader.readline()
                    if not data:
                        raise ConnectionError("serial port closed")
                    self._handle_line(data.decode("ascii", errors="ignore"))
            except asyncio.CancelledError:
                raise
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning(
                    "CUL connection on %s lost (%s), retrying in %s s",
                    self.port,
                    err,
                    RECONNECT_DELAY,
                )
            finally:
                self._writer = None
                if writer is not None:
                    writer.close()
            await asyncio.sleep(RECONNECT_DELAY)

    def _handle_line(self, line: str) -> None:
        line = line.strip()
        if not line:
            return
        frame = parse_line(line)
        if frame is None:
            _LOGGER.debug("Ignoring non-FS20 line: %s", line)
            return

        # Drop identical frames arriving in quick succession (sender repeats)
        now = time.monotonic()
        if frame.raw == self._last_raw and now - self._last_time < DEDUP_WINDOW:
            return
        self._last_raw, self._last_time = frame.raw, now

        _LOGGER.debug("FS20 frame: %s", frame)
        self._publish(frame)

    def _publish(self, frame: Fs20Frame) -> None:
        self.hass.bus.async_fire(
            EVENT_FRAME,
            {
                "device_id": frame.device_id,
                "housecode": frame.housecode_fs20,
                "address": frame.address_fs20,
                "event_type": frame.event_type,
                "command": frame.command,
                "level": frame.level,
                "rssi": frame.rssi,
                "raw": frame.raw,
            },
        )
        async_dispatcher_send(self.hass, signal_frame(self.entry_id), frame)
        async_dispatcher_send(
            self.hass, signal_device(self.entry_id, frame.device_id), frame
        )
