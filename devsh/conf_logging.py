import logging
import sys
import time
from colorama import Fore as ANSII
import pathlib

LOGFILE = "devsh.log"

parent_path = pathlib.Path(__file__).parent
log_file = parent_path / LOGFILE

# ----------------------------
# Custom time formatter
# ----------------------------

COLOR_MAP = {
    "DEV":      ANSII.CYAN,  # Cyan
    "DEBUG":    ANSII.BLUE,  # Blue
    "INFO":     ANSII.GREEN,  # Green
    "WARNING":  ANSII.YELLOW,  # Yellow
    "ERROR":    ANSII.RED,  # Red
    "CRITICAL": ANSII.MAGENTA,  # Magenta
}
RESET = __import__("colorama").Style.RESET_ALL
BOLD = __import__("colorama").Style.BRIGHT

class CustomFormatter(logging.Formatter):
    def formatTime(self, record, datefmt=None):
        t = time.localtime(record.created)
        minutes = f"{t.tm_min:02d}"
        seconds = f"{t.tm_sec:02d}"
        millis  = f"{int((record.created % 1) * 1000):03d}"
        return f"{minutes}.{seconds},{millis}"

    def format(self, record):
        # Save original value
        original_levelname = record.levelname

        # Apply color only temporarily
        color = COLOR_MAP.get(original_levelname, "")
        if color:
            record.levelname = f"{BOLD}{color}{original_levelname}{RESET}"

        # Format with the colored version
        formatted = super().format(record)

        # Restore original clean value so other handlers see it
        record.levelname = original_levelname

        return formatted


class PlainFormatter(logging.Formatter):
    def formatTime(self, record, datefmt=None):
        # You can reuse your custom time logic if you want:
        t = time.localtime(record.created)
        minutes = f"{t.tm_min:02d}"
        seconds = f"{t.tm_sec:02d}"
        millis = f"{int((record.created % 1) * 1000):03d}"
        return f"{minutes}.{seconds},{millis}"

    def format(self, record):
        # Ensure levelname is clean
        record.levelname = logging.getLevelName(record.levelno)
        return super().format(record)


# Unified formatter
formatter = CustomFormatter(
    f"[%(asctime)s] %(levelname)s in {BOLD}%(threadName)s{RESET}: %(message)s"
)

plain_formatter = PlainFormatter(
    "[%(asctime)s] %(levelname)s in %(threadName)s: %(message)s"
)

# ----------------------------------------------------
# Logger + custom DEV level
# ----------------------------------------------------
logger = logging.getLogger()
DEV_LEVEL = 5
logging.addLevelName(DEV_LEVEL, "DEV")

def dev(self, msg, *args, **kwargs):
    if self.isEnabledFor(DEV_LEVEL):
        self._log(DEV_LEVEL, msg, args, **kwargs)

logging.Logger.dev = dev
logger.setLevel('DEBUG')


# ----------------------------------------------------
# Handlers
# ----------------------------------------------------

# Console handler (colored)
console = logging.StreamHandler(sys.stdout)
console.setLevel('DEBUG')
console.setFormatter(formatter)

# File handler (no colors)
file = logging.FileHandler(str(log_file))
file.setLevel(DEV_LEVEL)
file.setFormatter(
    plain_formatter
)

logger.addHandler(console)
logger.addHandler(file)

file_logger = logging.getLogger("file_only")
file_logger.setLevel(DEV_LEVEL)
file_logger.addHandler(file)
file_logger.propagate = False
