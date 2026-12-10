import subprocess

CELL_CHECK_OPTIONS = [
    "--quiet",
    "--select=B,E,F,I,UP,SIM",
    "--ignore=F401,F821,E501",
    "--stdin-filename=cell",
    "-",
]
CELL_CHECK_COMMAND = ["ruff", "check", *CELL_CHECK_OPTIONS]
CELL_CHECK_FIX_COMMAND = ["ruff", "check", "--fix", *CELL_CHECK_OPTIONS]
CELL_CHECK_UNSAFE_FIX_COMMAND = [
    "ruff",
    "check",
    "--fix",
    "--unsafe-fixes",
    *CELL_CHECK_OPTIONS,
]
CELL_FORMAT_COMMAND = [
    "ruff",
    "format",
    "--stdin-filename=cell",
    "-",
]


class RuffError(RuntimeError):
    """Raised when ruff cannot run or exits with an unexpected error."""


def execute_command(command: list[str], input_data: str) -> str:
    try:
        result = subprocess.run(
            command,
            input=input_data,
            shell=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=10,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuffError(f"{command[0]} timed out after 10 seconds.") from exc
    except OSError as exc:
        raise RuffError(f"Failed to run {command[0]}: {exc}") from exc

    # ruff exits with 0 (no issues/fixes) or 1 (issues found/fixed).
    # Anything else means ruff could not do its job, e.g. a configuration error.
    if result.returncode not in (0, 1):
        detail = (result.stderr or result.stdout).strip()
        raise RuffError(detail or f"{command[0]} exited with code {result.returncode}.")

    return result.stdout


def cell_check(cell: str) -> str | None:
    return execute_command(CELL_CHECK_COMMAND, input_data=cell).strip() or None


def cell_check_fix(cell: str) -> str | None:
    return execute_command(CELL_CHECK_FIX_COMMAND, input_data=cell).strip() or None


def cell_check_unsafe_fix(cell: str) -> str | None:
    return (
        execute_command(CELL_CHECK_UNSAFE_FIX_COMMAND, input_data=cell).strip() or None
    )


def cell_format(cell: str) -> str | None:
    return execute_command(CELL_FORMAT_COMMAND, input_data=cell).strip() or None
