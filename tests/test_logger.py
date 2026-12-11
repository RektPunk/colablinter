import importlib
import logging

import colablinter.logger as logger_module


def reload_logger():
    importlib.reload(logger_module)
    return logger_module.logger


def test_logger_prints_message_once(capsys):
    logger = reload_logger()

    logger.info("hello once")
    logger.success("done once")

    captured = capsys.readouterr()
    assert captured.out.count("hello once") == 1
    assert captured.out.count("done once") == 1
    assert "hello once" not in captured.err
    assert "done once" not in captured.err


def test_reload_does_not_duplicate_output(capsys):
    reload_logger()
    logger = reload_logger()

    logger.info("hello after reload")

    captured = capsys.readouterr()
    assert captured.out.count("hello after reload") == 1
    assert "hello after reload" not in captured.err


def test_multiple_reloads_do_not_duplicate_output(capsys):
    for _ in range(3):
        reload_logger()
    logger = reload_logger()

    logger.info("multiple reloads")

    captured = capsys.readouterr()
    assert captured.out.count("multiple reloads") == 1
    assert "multiple reloads" not in captured.err


def test_logger_class_is_not_changed_globally():
    reload_logger()

    other = logging.getLogger("some.other.logger")
    assert not isinstance(other, logger_module.ColabLinterLogger)
