"""Pure-python parser for FS20 telegrams as reported by culfw (no HA imports).

culfw reports FS20 as:   F <housecode:4 hex> <address:2 hex> <command:2 hex>
                         [<extension:2 hex>] [<rssi:2 hex>]
The extension byte is present when bit 0x20 of the command is set,
the RSSI byte is appended when reporting mode X21 is active.
"""

from __future__ import annotations

from dataclasses import dataclass

_COMMANDS = {
    0x00: "off",
    0x11: "on",
    0x12: "toggle",
    0x13: "dim_up",
    0x14: "dim_down",
    0x15: "dim_up_down",
}


def to_quaternary(value: int, digits: int) -> str:
    """Convert to the FS20 notation (digits 1-4), e.g. 0x0000 -> 11111111."""
    return "".join(
        str(((value >> (2 * (digits - 1 - i))) & 0x3) + 1) for i in range(digits)
    )


def from_quaternary(text: str) -> int:
    """Inverse of to_quaternary (e.g. '1234' -> 0x1B)."""
    value = 0
    for char in text:
        value = (value << 2) | (int(char) - 1)
    return value


@dataclass(frozen=True)
class Fs20Frame:
    """A decoded FS20 telegram."""

    raw: str
    housecode: str  # 4 hex digits
    address: str  # 2 hex digits
    command: int  # command byte without flag bits (0x00-0x1F)
    extension: int | None
    rssi: float | None  # dBm

    @property
    def device_id(self) -> str:
        return f"{self.housecode}-{self.address}"

    @property
    def housecode_fs20(self) -> str:
        return to_quaternary(int(self.housecode, 16), 8)

    @property
    def address_fs20(self) -> str:
        return to_quaternary(int(self.address, 16), 4)

    @property
    def event_type(self) -> str:
        if self.command in _COMMANDS:
            return _COMMANDS[self.command]
        if 0x01 <= self.command <= 0x10:
            return "dim"
        return "other"

    @property
    def level(self) -> int | None:
        """Dim level in percent for dim commands."""
        if 0x01 <= self.command <= 0x10:
            return round(self.command * 100 / 16)
        return None


def _rssi(byte: int) -> float:
    if byte >= 128:
        return (byte - 256) / 2 - 74
    return byte / 2 - 74


def parse_line(line: str) -> Fs20Frame | None:
    """Parse one line from the CUL. Returns None if it is not an FS20 frame."""
    line = line.strip()
    if len(line) < 9 or line[0] != "F":
        return None
    payload = line[1:]
    try:
        int(payload, 16)
    except ValueError:
        return None
    if len(payload) % 2:
        return None

    housecode = payload[0:4].lower()
    address = payload[4:6].lower()
    cmd_byte = int(payload[6:8], 16)
    pos = 8
    extension = None
    if cmd_byte & 0x20:
        if len(payload) < pos + 2:
            return None
        extension = int(payload[pos : pos + 2], 16)
        pos += 2
    rssi = None
    if len(payload) >= pos + 2:
        rssi = _rssi(int(payload[pos : pos + 2], 16))
        pos += 2
    if len(payload) != pos:
        return None

    return Fs20Frame(
        raw=line,
        housecode=housecode,
        address=address,
        command=cmd_byte & 0x1F,
        extension=extension,
        rssi=rssi,
    )
