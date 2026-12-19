import ast
import contextlib
import time

from IPython.core.interactiveshell import ExecutionInfo, ExecutionResult
from IPython.core.magic import Magics, cell_magic, line_magic, magics_class

from colablinter.command import (
    RuffError,
    cell_check,
    cell_check_fix,
    cell_check_unsafe_fix,
    cell_format,
)
from colablinter.logger import logger


@magics_class
class ColabLinterMagics(Magics):
    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._is_autofix_active = True
        self._is_processing = False

    @cell_magic
    def clcheck(self, line: str, cell: str) -> None:
        """Check a cell and execute the original code."""
        if self._is_processing:
            return

        if self.shell is None:
            raise RuntimeError("IPython shell is not initialized.")

        start_time = time.perf_counter()
        stripped_cell = cell.strip()
        if not stripped_cell:
            return

        msg = None
        try:
            report = cell_check(stripped_cell)
        except RuffError as exc:
            logger.error(f"Linter check failed: {exc}")
        else:
            if report:
                logger.info(report)
                msg = "Check completed"
            else:
                msg = "No issues found"

        result = self._execute(stripped_cell)
        duration = time.perf_counter() - start_time
        self._log_execution_result(result, msg, duration)

    @cell_magic
    def clunsafefix(self, line: str, cell: str) -> None:
        """Apply unsafe fixes and execute the updated code."""
        if self._is_processing:
            return

        if self.shell is None:
            raise RuntimeError("IPython shell is not initialized.")

        start_time = time.perf_counter()
        stripped_cell = cell.strip()
        if not stripped_cell:
            return

        code = stripped_cell
        msg = None
        try:
            fixed_code = cell_check_unsafe_fix(stripped_cell)
        except RuffError as exc:
            logger.error(f"Linter check failed: {exc}")
        else:
            if fixed_code and fixed_code != stripped_cell:
                code = fixed_code
                msg = "Unsafe fixes applied"
            else:
                msg = "No fixes needed"

        result = self._execute(code)
        self.shell.set_next_input(code, replace=True)
        duration = time.perf_counter() - start_time
        self._log_execution_result(result, msg, duration)

    @line_magic
    def clautofix(self, line: str) -> None:
        """Enable or disable automatic formatting before cell execution."""
        action = line.strip().lower()
        if action == "on":
            self.enable_autofix()
            logger.info("Auto-fix activated for pre-run cells.")
        elif action == "off":
            self.disable_autofix()
            logger.info("Auto-fix deactivated.")
        else:
            logger.info("Usage: %clautofix on or %clautofix off.")

    def enable_autofix(self) -> None:
        self._is_autofix_active = True
        self._register()

    def disable_autofix(self) -> None:
        self._is_autofix_active = False
        self._unregister()

    def _execute(self, cell: str) -> ExecutionResult | None:
        if self._is_processing:
            return None

        if self.shell is None:
            raise RuntimeError("IPython shell is not initialized.")

        self._is_processing = True
        # Temporarily unregister the callback to prevent recursive auto-fixing.
        if self._is_autofix_active:
            self._unregister()

        try:
            return self.shell.run_cell(cell, silent=False, store_history=False)
        finally:
            self._is_processing = False
            if self._is_autofix_active:
                self._register()

    def _autofix(self, info: ExecutionInfo) -> None:
        if (
            self._is_processing
            or not self._is_autofix_active
            or self.shell is None
            or info.raw_cell is None
            or not isinstance(info.raw_cell, str)
            or (stripped_cell := info.raw_cell.strip()) == ""
        ):
            return

        # Skip cells containing syntax that cannot be parsed as Python.
        try:
            ast.parse(stripped_cell)
        except SyntaxError:
            return

        start_time = time.perf_counter()
        try:
            fixed_code = cell_check_fix(stripped_cell)
            if fixed_code is None:
                logger.error("Linter check failed during auto-format.")
                return

            formatted_code = cell_format(fixed_code)
        except RuffError as exc:
            logger.error(f"Auto-format failed: {exc}")
            return

        if formatted_code is None:
            logger.error("Formatter failed during auto-format.")
            return

        if stripped_cell == formatted_code:
            return

        self.shell.set_next_input(formatted_code, replace=True)
        duration = time.perf_counter() - start_time
        logger.success(f"✔ Auto-format completed ({duration:.3f}s)")

    def _register(self) -> None:
        if self.shell is None:
            raise RuntimeError("IPython shell is not initialized.")

        # Remove existing registrations first to prevent duplicate callbacks.
        self._unregister()
        self.shell.events.register("pre_run_cell", self._autofix)

    def _unregister(self) -> None:
        if self.shell is None:
            raise RuntimeError("IPython shell is not initialized.")

        # Ignore errors when the callback is not currently registered.
        with contextlib.suppress(ValueError):
            self.shell.events.unregister("pre_run_cell", self._autofix)

    def _log_execution_result(
        self,
        result: ExecutionResult | None,
        message: str | None,
        duration: float,
    ) -> None:
        if result is None or not result.success:
            logger.warning("Cell execution failed; see the traceback above.")
        elif message is not None:
            logger.success(f"✔ {message} ({duration:.3f}s)")
