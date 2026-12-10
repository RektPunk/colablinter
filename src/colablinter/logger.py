import contextlib
import sys

from loguru import logger as _logger

_DEFAULT_HANDLER_ID = globals().get("_DEFAULT_HANDLER_ID")
_HANDLER_ID = globals().get("_HANDLER_ID")


def _is_colablinter(record: dict) -> bool:
    return record["extra"].get("_colablinter", False)


def _write_to_stdout(message: object) -> None:
    sys.stdout.write(str(message))


def _write_to_stderr(message: object) -> None:
    sys.stderr.write(str(message))


if _DEFAULT_HANDLER_ID is None:
    try:
        _logger.remove(0)
    except ValueError:
        pass  # The user already replaced the default handler.
    else:
        _DEFAULT_HANDLER_ID = _logger.add(
            _write_to_stderr, filter=lambda record: not _is_colablinter(record)
        )

if _HANDLER_ID is not None:
    with contextlib.suppress(ValueError):
        _logger.remove(_HANDLER_ID)

_HANDLER_ID = _logger.add(
    _write_to_stdout,
    format="<cyan><bold>[ColabLinter]</bold></cyan> <level>{message}</level>",
    level="INFO",
    colorize=True,
    filter=_is_colablinter,
)

logger = _logger.bind(_colablinter=True)
