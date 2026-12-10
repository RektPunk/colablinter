import contextlib
import sys

import loguru
from loguru import logger as _logger

# Preserve handler IDs across module reloads to avoid duplicate handlers.
_DEFAULT_HANDLER_ID = globals().get("_DEFAULT_HANDLER_ID")
_HANDLER_ID = globals().get("_HANDLER_ID")


def _is_colablinter(record: loguru.Record) -> bool:
    """Check whether a log record belongs to ColabLinter."""
    return record["extra"].get("_colablinter", False)


def _write_to_stdout(message: str) -> None:
    sys.stdout.write(message)


def _write_to_stderr(message: str) -> None:
    sys.stderr.write(message)


# Separate application logs from ColabLinter logs to prevent duplicate output.
if _DEFAULT_HANDLER_ID is None:
    try:
        _logger.remove(0)
    except ValueError:
        # The user already replaced the default handler.
        pass
    else:
        _DEFAULT_HANDLER_ID = _logger.add(
            _write_to_stderr, filter=lambda record: not _is_colablinter(record)
        )

# Remove the previous ColabLinter handler when the module is reloaded.
if _HANDLER_ID is not None:
    with contextlib.suppress(ValueError):
        _logger.remove(_HANDLER_ID)

# Route ColabLinter logs to stdout with a dedicated prefix and formatting.
_HANDLER_ID = _logger.add(
    _write_to_stdout,
    format="<cyan><bold>[ColabLinter]</bold></cyan> <level>{message}</level>",
    level="INFO",
    colorize=True,
    filter=_is_colablinter,
)

# Bind a marker so ColabLinter logs can be distinguished from application logs.
logger = _logger.bind(_colablinter=True)
