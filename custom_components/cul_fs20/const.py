"""Constants for the CUL FS20 integration."""

DOMAIN = "cul_fs20"

CONF_PORT = "port"
CONF_AUTO_ADD = "auto_add"  # option: create devices for unknown buttons automatically
DEFAULT_BAUDRATE = 9600
RECONNECT_DELAY = 10  # seconds
DEDUP_WINDOW = 0.3  # seconds, identical raw frames inside this window are ignored

# Bus event fired for every received FS20 frame (usable in automations)
EVENT_FRAME = "cul_fs20_event"

EVENT_TYPES = [
    "off",
    "on",
    "toggle",
    "dim_up",
    "dim_down",
    "dim_up_down",
    "dim",
    "other",
]


def signal_frame(entry_id: str) -> str:
    """Dispatcher signal: any frame received (used for device discovery)."""
    return f"{DOMAIN}_{entry_id}_frame"


def signal_device(entry_id: str, device_id: str) -> str:
    """Dispatcher signal: frame for one specific button."""
    return f"{DOMAIN}_{entry_id}_{device_id}"
