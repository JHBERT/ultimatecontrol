"""Constants for the UltimateControl integration."""

DOMAIN = "ultimatecontrol"

# Config entry keys
CONF_HOST = "host"
CONF_PORT = "port"
CONF_PASSWORD = "password"
CONF_NAME = "name"
CONF_SCAN_INTERVAL = "scan_interval"
# Folder on the Home Assistant host whose SIDs become the favourites folder.
CONF_FAVORITES_FOLDER = "favorites_folder"
# Folder under the library that receives a flat copy of every favourite.
CONF_FAVORITES_COPY = "favorites_copy"
# Kind of device (see device_type.py): stored in the config entry.
CONF_DEVICE_TYPE = "device_type"
# Unique id of the one virtual SID player (no hardware behind it).
SID_PLAYER_UNIQUE_ID = "ultimatecontrol_virtual_sid_player"
DEFAULT_SID_PLAYER_NAME = "SID Player"

DEFAULT_PORT = 80
DEFAULT_NAME = "Ultimate II+"
DEFAULT_FAVORITES_FOLDER = ""
DEFAULT_SCAN_INTERVAL = 30  # seconds between /v1/info polls
DEFAULT_TIMEOUT = 10  # seconds for ordinary REST calls

# Runners (sidplay, run_prg, run_crt) hold the HTTP response until the device
# has reset and DMA-loaded the file, which takes several seconds.
RUNNER_TIMEOUT = 30

# The SID player reads at most 512 bytes of a song length file: two packed BCD
# bytes (minutes, seconds) per sub tune, 256 sub tunes at most.
MAX_SSL_BYTES = 512

# Sub-directory of the Home Assistant config dir: the local library
# (``DATA``), the favourites (``favorites``) and the song length database.
SID_CACHE_DIR = "ultimatecontrol"

# File extensions the media browser exposes.
SID_EXTENSIONS = {".sid"}
DISK_EXTENSIONS = {".d64", ".d71", ".d81", ".g64", ".g71"}
PROGRAM_EXTENSIONS = {".prg", ".crt"}

SID_MIME_TYPE = "audio/x-sid"

# Extensions the device can start on its own (SID player, program runner, disk
# drive). Everything else is hidden in the media browser.
RUNNABLE_EXTENSIONS = (
    SID_EXTENSIONS | DISK_EXTENSIONS | PROGRAM_EXTENSIONS | {".d64", ".d71", ".d81"}
)

# Separator between a device path and the sub tune number in a media id.
SONG_SEPARATOR = "#"

MANUFACTURER = "Gideon Zweijtzer / Ultimate"

# Nach einem Reset dauert es einen Moment, bis der C64 am READY-Prompt steht und
# die Tastaturpuffer-Zeichen annimmt.
KEYBOARD_DELAY = 2.0
# Pause between two pieces of a longer line in the keyboard buffer.
KEYBOARD_CHUNK_DELAY = 0.15
# The KERNAL's keyboard buffer and its length byte.
KEYBOARD_BUFFER = 0x0277
KEYBOARD_LENGTH = 0x00C6
