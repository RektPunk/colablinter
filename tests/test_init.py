import pytest
from IPython.core.interactiveshell import InteractiveShell

from colablinter import load_ipython_extension, unload_ipython_extension
from colablinter.magics import ColabLinterMagics


@pytest.fixture
def shell():
    return InteractiveShell()


def test_load_ipython_extension(shell):
    load_ipython_extension(shell)
    magics = shell.magics_manager.registry[ColabLinterMagics.__name__]

    assert isinstance(magics, ColabLinterMagics)
    assert magics._is_autofix_active is True
    assert len(shell.events.callbacks["pre_run_cell"]) == 1


def test_load_ipython_extension_is_idempotent(shell):
    load_ipython_extension(shell)
    load_ipython_extension(shell)

    assert len(shell.events.callbacks["pre_run_cell"]) == 1


def test_unload_ipython_extension(shell):
    load_ipython_extension(shell)

    assert len(shell.events.callbacks["pre_run_cell"]) == 1

    unload_ipython_extension(shell)

    assert len(shell.events.callbacks["pre_run_cell"]) == 0


def test_unload_without_load_is_noop(shell):
    unload_ipython_extension(shell)

    assert len(shell.events.callbacks["pre_run_cell"]) == 0


def test_shells_are_independent():
    first = InteractiveShell()
    second = InteractiveShell()

    load_ipython_extension(first)
    load_ipython_extension(second)
    unload_ipython_extension(first)

    assert len(first.events.callbacks["pre_run_cell"]) == 0
    assert len(second.events.callbacks["pre_run_cell"]) == 1
