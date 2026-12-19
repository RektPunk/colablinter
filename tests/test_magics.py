from types import SimpleNamespace

import pytest
from IPython.core.interactiveshell import ExecutionInfo, InteractiveShell

from colablinter.command import RuffError
from colablinter.magics import ColabLinterMagics


@pytest.fixture
def shell():
    return InteractiveShell()


@pytest.fixture
def magics(shell):
    return ColabLinterMagics(shell=shell)


def test_clcheck_integration(magics, monkeypatch):
    cells_run = []

    def run_cell(cell, **kwargs):
        cells_run.append(cell)
        return SimpleNamespace(success=True)

    monkeypatch.setattr(magics.shell, "run_cell", run_cell)

    logs = []
    monkeypatch.setattr("colablinter.magics.logger.info", lambda msg: logs.append(msg))

    magics.clcheck("", "f'test'")

    assert any("F541" in log for log in logs)
    assert "f'test'" in cells_run


def test_clcheck_failure_does_not_report_success(magics, monkeypatch):
    monkeypatch.setattr(
        magics.shell,
        "run_cell",
        lambda cell, **kwargs: SimpleNamespace(success=False),
    )

    infos = []
    warnings = []
    monkeypatch.setattr("colablinter.magics.logger.info", infos.append)
    monkeypatch.setattr("colablinter.magics.logger.warning", warnings.append)

    magics.clcheck("", "1/0")

    assert not any("Check completed" in message for message in infos)
    assert warnings


def test_clcheck_success_reports_success(magics, monkeypatch):
    monkeypatch.setattr(
        magics.shell,
        "run_cell",
        lambda cell, **kwargs: SimpleNamespace(success=True),
    )

    successes = []
    warnings = []
    monkeypatch.setattr("colablinter.magics.logger.success", successes.append)
    monkeypatch.setattr("colablinter.magics.logger.warning", warnings.append)

    magics.clcheck("", "x = 1")

    assert any("No issues found" in message for message in successes)
    assert warnings == []


def test_clunsafefix_success_reports_success(magics, monkeypatch):
    monkeypatch.setattr(
        magics.shell,
        "run_cell",
        lambda cell, **kwargs: SimpleNamespace(success=True),
    )

    successes = []
    warnings = []
    monkeypatch.setattr("colablinter.magics.logger.success", successes.append)
    monkeypatch.setattr("colablinter.magics.logger.warning", warnings.append)

    magics.clunsafefix("", "x is 'a'")

    assert any("Unsafe fixes applied" in message for message in successes)
    assert warnings == []


def test_clcheck_linter_failure_still_executes_cell(magics, monkeypatch):
    def boom(cell):
        raise RuffError("boom")

    monkeypatch.setattr("colablinter.magics.cell_check", boom)

    cells_run = []

    def run_cell(cell, **kwargs):
        cells_run.append(cell)
        return SimpleNamespace(success=True)

    monkeypatch.setattr(magics.shell, "run_cell", run_cell)

    infos = []
    errors = []
    monkeypatch.setattr("colablinter.magics.logger.info", infos.append)
    monkeypatch.setattr("colablinter.magics.logger.error", errors.append)

    magics.clcheck("", "x = 1")

    assert errors
    assert not any("Check completed" in message for message in infos)
    assert not any("No issues found" in message for message in infos)
    assert cells_run == ["x = 1"]


def test_clunsafefix_linter_failure_runs_original_cell(magics, monkeypatch):
    def boom(cell):
        raise RuffError("boom")

    monkeypatch.setattr("colablinter.magics.cell_check_unsafe_fix", boom)

    cells_run = []

    def run_cell(cell, **kwargs):
        cells_run.append(cell)
        return SimpleNamespace(success=True)

    monkeypatch.setattr(magics.shell, "run_cell", run_cell)
    monkeypatch.setattr(magics.shell, "set_next_input", lambda code, replace: None)

    infos = []
    errors = []
    monkeypatch.setattr("colablinter.magics.logger.info", infos.append)
    monkeypatch.setattr("colablinter.magics.logger.error", errors.append)

    magics.clunsafefix("", "x = 1")

    assert errors
    assert not any("fixes" in message.lower() for message in infos)
    assert cells_run == ["x = 1"]


def test_autofix_formatter_failure_does_not_crash(magics, monkeypatch):
    def boom(cell):
        raise RuffError("Failed to parse cell:1:7")

    monkeypatch.setattr("colablinter.magics.cell_format", boom)

    next_inputs = []
    monkeypatch.setattr(
        magics.shell,
        "set_next_input",
        lambda code, replace: next_inputs.append(code),
    )

    errors = []
    monkeypatch.setattr("colablinter.magics.logger.error", errors.append)

    info = ExecutionInfo("x = 1", False, False, True, "cell_id")
    magics._autofix(info)

    assert errors
    assert next_inputs == []


@pytest.mark.parametrize(
    "cell",
    [
        "x = 1\n!ls\n",
        "files = !ls",
        "x = 1\n%time f()",
        "foo?",
        "def f(:",
    ],
)
def test_autofix_skips_non_python_cells(magics, monkeypatch, cell):
    next_inputs = []
    monkeypatch.setattr(
        magics.shell,
        "set_next_input",
        lambda code, replace: next_inputs.append(code),
    )

    errors = []
    monkeypatch.setattr("colablinter.magics.logger.error", errors.append)

    info = ExecutionInfo(cell, False, False, True, "cell_id")
    magics._autofix(info)

    assert errors == []
    assert next_inputs == []


def test_clunsafefix_integration(magics, monkeypatch):
    cells_run = []

    def run_cell(cell, **kwargs):
        cells_run.append(cell)
        return SimpleNamespace(success=True)

    monkeypatch.setattr(magics.shell, "run_cell", run_cell)

    next_inputs = []
    monkeypatch.setattr(
        magics.shell,
        "set_next_input",
        lambda code, replace: next_inputs.append(code),
    )

    magics.clunsafefix("", "x is 'a'")

    assert len(cells_run) == 1
    assert "x == 'a'" in cells_run[0]
    assert "x == 'a'" in next_inputs[0]


def test_clautofix_toggle(magics, monkeypatch):
    magics.clautofix("off")
    assert magics._is_autofix_active is False

    magics.clautofix("on")
    assert magics._is_autofix_active is True


def test_autofix_event_integration(magics, monkeypatch):
    next_inputs = []
    monkeypatch.setattr(
        magics.shell,
        "set_next_input",
        lambda code, replace: next_inputs.append(code),
    )

    magics.clautofix("on")
    info = ExecutionInfo("x=1+2", False, False, True, "cell_id")
    magics._autofix(info)

    assert len(next_inputs) == 1
    assert "x = 1 + 2" in next_inputs[0]


def test_execute_prevents_reentrant_execution(magics, monkeypatch):
    magics._is_processing = True

    result = magics._execute("x = 1")

    assert result is None


def test_execute_resets_processing_after_exception(magics, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("execution failed")

    monkeypatch.setattr(magics.shell, "run_cell", boom)

    with pytest.raises(RuntimeError, match="execution failed"):
        magics._execute("x = 1")

    assert magics._is_processing is False


def test_autofix_returns_early_when_no_fixes(magics, monkeypatch):
    monkeypatch.setattr("colablinter.magics.cell_check_fix", lambda cell: None)
    formatter_called = False

    def format_cell(cell):
        nonlocal formatter_called
        formatter_called = True
        return cell

    monkeypatch.setattr("colablinter.magics.cell_format", format_cell)
    errors = []
    monkeypatch.setattr("colablinter.magics.logger.error", errors.append)
    magics._autofix(ExecutionInfo("x = 1", False, False, True, "cell_id"))

    assert formatter_called is False
    assert errors


def test_execute_restores_autofix_callback(magics, monkeypatch):
    events = magics.shell.events
    registered = []
    unregistered = []

    monkeypatch.setattr(
        events,
        "register",
        lambda event, callback: registered.append((event, callback)),
    )
    monkeypatch.setattr(
        events,
        "unregister",
        lambda event, callback: unregistered.append((event, callback)),
    )
    monkeypatch.setattr(
        magics.shell,
        "run_cell",
        lambda cell, **kwargs: SimpleNamespace(success=True),
    )

    magics._execute("x = 1")
    assert unregistered == [
        ("pre_run_cell", magics._autofix),
        ("pre_run_cell", magics._autofix),
    ]
    assert registered == [("pre_run_cell", magics._autofix)]
    assert magics._is_processing is False


def test_execute_restores_autofix_callback_after_exception(magics, monkeypatch):
    events = magics.shell.events
    registered = []
    unregistered = []

    monkeypatch.setattr(
        events,
        "register",
        lambda event, callback: registered.append(callback),
    )
    monkeypatch.setattr(
        events,
        "unregister",
        lambda event, callback: unregistered.append(callback),
    )

    def boom(*args, **kwargs):
        raise RuntimeError("execution failed")

    monkeypatch.setattr(magics.shell, "run_cell", boom)

    with pytest.raises(RuntimeError):
        magics._execute("x = 1")

    assert unregistered == [magics._autofix, magics._autofix]
    assert registered == [magics._autofix]
    assert magics._is_processing is False


def test_execute_does_not_register_callback_when_disabled(magics, monkeypatch):
    magics.disable_autofix()

    registered = []
    unregistered = []

    monkeypatch.setattr(
        magics.shell.events,
        "register",
        lambda *args: registered.append(args),
    )
    monkeypatch.setattr(
        magics.shell.events,
        "unregister",
        lambda *args: unregistered.append(args),
    )
    monkeypatch.setattr(
        magics.shell,
        "run_cell",
        lambda cell, **kwargs: SimpleNamespace(success=True),
    )

    magics._execute("x = 1")

    assert registered == []
    assert unregistered == []


def test_autofix_does_not_update_unchanged_cell(magics, monkeypatch):
    monkeypatch.setattr(
        "colablinter.magics.cell_check_fix",
        lambda cell: cell,
    )
    monkeypatch.setattr(
        "colablinter.magics.cell_format",
        lambda cell: cell,
    )

    next_inputs = []
    monkeypatch.setattr(
        magics.shell,
        "set_next_input",
        lambda code, replace: next_inputs.append(code),
    )

    magics._autofix(ExecutionInfo("x = 1", False, False, True, "cell_id"))

    assert next_inputs == []


def test_autofix_skips_processing_cell(magics, monkeypatch):
    magics._is_processing = True

    called = False

    def check_fix(cell):
        nonlocal called
        called = True
        return cell

    monkeypatch.setattr("colablinter.magics.cell_check_fix", check_fix)

    magics._autofix(ExecutionInfo("x = 1", False, False, True, "cell_id"))

    assert called is False


@pytest.mark.parametrize("magic", ["clcheck", "clunsafefix"])
def test_magics_skip_empty_cells(magics, monkeypatch, magic):
    monkeypatch.setattr(
        magics.shell,
        "run_cell",
        lambda *args, **kwargs: pytest.fail("run_cell should not be called"),
    )

    getattr(magics, magic)("", "  \n\t")
