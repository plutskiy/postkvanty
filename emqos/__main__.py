"""Точка входа EMQOS для запуска через python -m emqos."""

import logging

from emqos.logging_config import setup_logging


def main() -> None:
    log_path = setup_logging()
    logger = logging.getLogger("emqos.main")
    try:
        from emqos.ui.application import MainApplication
    except ModuleNotFoundError as exc:
        if exc.name not in {"numpy", "matplotlib"}:
            raise
        logger.error("Не найдена обязательная библиотека: %s", exc.name)
        raise SystemExit(
            "Необходимые библиотеки не найдены. Установите их командой: python -m pip install ."
        ) from exc

    logger.info("Запуск EMQOS (лог: %s)", log_path)
    try:
        MainApplication().run()
    except Exception:
        logger.exception("Приложение завершилось с ошибкой")
        raise
    logger.info("EMQOS завершён штатно")


if __name__ == "__main__":
    main()
