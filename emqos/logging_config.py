"""Настройка логирования EMQOS.

Файл лога (по умолчанию ``logs/emqos.log``) получает записи уровня DEBUG и выше
с именем потока, модулем и номером строки. В консоль выводится INFO и выше.
Необработанные исключения (главный поток, рабочие потоки, callback'и Tkinter)
пишутся в лог вместе с полным traceback.

Переменные окружения:
    EMQOS_LOG_DIR    каталог логов (по умолчанию ``./logs``)
    EMQOS_LOG_LEVEL  уровень файла: DEBUG, INFO, WARNING, ERROR (по умолчанию DEBUG)
"""

from __future__ import annotations

import logging
import logging.handlers
import os
import platform
import sys
import threading
from pathlib import Path

ROOT_LOGGER_NAME = "emqos"
LOG_FILE_NAME = "emqos.log"
MAX_LOG_BYTES = 5 * 1024 * 1024
BACKUP_COUNT = 5
FILE_FORMAT = (
    "%(asctime)s.%(msecs)03d %(levelname)-8s [%(threadName)s] "
    "%(name)s:%(funcName)s:%(lineno)d - %(message)s"
)
CONSOLE_FORMAT = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

_HANDLER_TAG = "_emqos_handler"
_configured_path: Path | None = None
_lock = threading.Lock()


def get_logger(name: str) -> logging.Logger:
    """Вернуть логгер внутри пространства имён ``emqos``."""
    return logging.getLogger(name)


def _resolve_level(value: str | None, default: int) -> int:
    if not value:
        return default
    level = logging.getLevelName(value.strip().upper())
    return level if isinstance(level, int) else default


def setup_logging(log_dir: str | os.PathLike | None = None,
                  level: int | str | None = None,
                  console: bool = True) -> Path:
    """Настроить логирование. Повторный вызов безопасен и возвращает путь к файлу."""
    global _configured_path
    with _lock:
        if _configured_path is not None:
            return _configured_path

        directory = Path(log_dir or os.environ.get("EMQOS_LOG_DIR") or "logs")
        directory.mkdir(parents=True, exist_ok=True)
        log_path = directory / LOG_FILE_NAME

        if isinstance(level, str):
            file_level = _resolve_level(level, logging.DEBUG)
        elif isinstance(level, int):
            file_level = level
        else:
            file_level = _resolve_level(os.environ.get("EMQOS_LOG_LEVEL"), logging.DEBUG)

        root = logging.getLogger()
        root.setLevel(logging.DEBUG)

        file_handler = logging.handlers.RotatingFileHandler(
            log_path, maxBytes=MAX_LOG_BYTES, backupCount=BACKUP_COUNT, encoding="utf-8",
        )
        file_handler.setLevel(file_level)
        file_handler.setFormatter(logging.Formatter(FILE_FORMAT, DATE_FORMAT))
        setattr(file_handler, _HANDLER_TAG, True)
        root.addHandler(file_handler)

        if console:
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            console_handler.setFormatter(logging.Formatter(CONSOLE_FORMAT, DATE_FORMAT))
            setattr(console_handler, _HANDLER_TAG, True)
            root.addHandler(console_handler)

        # Шумные сторонние библиотеки не должны забивать лог.
        for noisy in ("matplotlib", "PIL"):
            logging.getLogger(noisy).setLevel(logging.WARNING)

        logging.captureWarnings(True)
        _install_exception_hooks()
        _configured_path = log_path
        _log_environment(log_path)
        return log_path


def shutdown_logging() -> None:
    """Снять обработчики EMQOS (нужно в тестах и при перезапуске)."""
    global _configured_path
    with _lock:
        root = logging.getLogger()
        for handler in list(root.handlers):
            if getattr(handler, _HANDLER_TAG, False):
                root.removeHandler(handler)
                handler.close()
        _configured_path = None


def _install_exception_hooks() -> None:
    log = logging.getLogger(f"{ROOT_LOGGER_NAME}.crash")
    previous_excepthook = sys.excepthook

    def excepthook(exc_type, exc, tb):
        if issubclass(exc_type, KeyboardInterrupt):
            previous_excepthook(exc_type, exc, tb)
            return
        log.critical("Необработанное исключение в главном потоке", exc_info=(exc_type, exc, tb))
        previous_excepthook(exc_type, exc, tb)

    def thread_hook(args):
        if args.exc_type is SystemExit:
            return
        name = args.thread.name if args.thread else "unknown"
        log.critical("Необработанное исключение в потоке %s", name,
                     exc_info=(args.exc_type, args.exc_value, args.exc_traceback))

    def unraisable_hook(args):
        log.error("Неперехваченное исключение (%s) в %r", args.err_msg or "unraisable", args.object,
                  exc_info=(args.exc_type, args.exc_value, args.exc_traceback))

    sys.excepthook = excepthook
    threading.excepthook = thread_hook
    sys.unraisablehook = unraisable_hook


def _log_environment(log_path: Path) -> None:
    log = logging.getLogger(f"{ROOT_LOGGER_NAME}.startup")
    log.info("Логирование включено, файл: %s", log_path.resolve())
    log.debug("Python %s, платформа %s, pid %s",
              sys.version.replace("\n", " "), platform.platform(), os.getpid())
    for module_name in ("numpy", "matplotlib", "pandas", "openpyxl", "psutil"):
        module = sys.modules.get(module_name)
        if module is not None:
            log.debug("%s %s", module_name, getattr(module, "__version__", "?"))


def install_tk_exception_logging(root) -> None:
    """Перенаправить исключения callback'ов Tkinter в лог."""
    log = logging.getLogger(f"{ROOT_LOGGER_NAME}.tk")

    def report_callback_exception(exc_type, exc, tb):
        log.error("Исключение в callback Tkinter", exc_info=(exc_type, exc, tb))

    root.report_callback_exception = report_callback_exception
