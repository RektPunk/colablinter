import logging
import os
import sys

SUCCESS = 25

CYAN = "\033[36m"
RESET = "\033[0m"
COLORS = {
    logging.DEBUG: "\033[90m",
    SUCCESS: "\033[32m",
    logging.WARNING: "\033[33m",
    logging.ERROR: "\033[31m",
    logging.CRITICAL: "\033[1;31m",
}


class ColabLinterLogger(logging.Logger):
    def success(self, message: str) -> None:
        self.log(SUCCESS, message)


class ColoredFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        color = COLORS.get(record.levelno, "")
        return f"{CYAN}[ColabLinter]{RESET} {color}{super().format(record)}{RESET}"


class _StdoutHandler(logging.StreamHandler):
    def emit(self, record: logging.LogRecord) -> None:
        # Resolve sys.stdout at emit time so IPython's output capture works.
        self.stream = sys.stdout
        super().emit(record)


logger = ColabLinterLogger("colablinter")
logger.setLevel(logging.INFO)
logger.propagate = False

_handler = _StdoutHandler()
_handler.setFormatter(
    logging.Formatter("[ColabLinter] %(message)s")
    if os.environ.get("NO_COLOR")
    else ColoredFormatter()
)
logger.addHandler(_handler)
