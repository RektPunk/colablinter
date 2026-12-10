import importlib

from loguru import logger as global_logger

logger_module = importlib.import_module("colablinter.logger")
logger = logger_module.logger


def test_logger_prints_message_once(capsys):
    logger.info("hello once")

    captured = capsys.readouterr()
    assert captured.out.count("hello once") == 1
    assert "hello once" not in captured.err


def test_reload_does_not_duplicate_output(capsys):
    importlib.reload(logger_module)

    logger.info("hello after reload")

    captured = capsys.readouterr()
    assert captured.out.count("hello after reload") == 1
    assert "hello after reload" not in captured.err


def test_multiple_reloads_do_not_duplicate_output(capsys):
    for _ in range(3):
        importlib.reload(logger_module)

    logger.info("multiple reloads")

    captured = capsys.readouterr()
    assert captured.out.count("multiple reloads") == 1
    assert "multiple reloads" not in captured.err


def test_user_handlers_are_not_removed():
    messages = []
    handler_id = global_logger.add(
        lambda message: messages.append(str(message)),
        format="{message}",
        level="INFO",
    )

    try:
        importlib.reload(logger_module)
        global_logger.info("user message")

        assert sum("user message" in msg for msg in messages) == 1
    finally:
        global_logger.remove(handler_id)


def test_user_messages_are_redirected_to_stderr(capsys):
    importlib.reload(logger_module)

    global_logger.info("default output survives")

    captured = capsys.readouterr()
    assert "default output survives" in captured.err
    assert "default output survives" not in captured.out


def test_colablinter_messages_are_not_printed_to_stderr(capsys):
    logger.info("only stdout")

    captured = capsys.readouterr()
    assert captured.out.count("only stdout") == 1
    assert "only stdout" not in captured.err


def test_custom_handlers_receive_colablinter_messages():
    messages = []
    handler_id = global_logger.add(
        lambda message: messages.append(str(message)),
        format="{message}",
        level="INFO",
    )

    try:
        logger.info("colablinter message")

        assert len(messages) == 1
        assert "colablinter message" in messages[0]
    finally:
        global_logger.remove(handler_id)
