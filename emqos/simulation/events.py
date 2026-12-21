"""Подписка на события компонентов."""

import logging
from typing import Any, Callable

logger = logging.getLogger(__name__)


class Observable:
    """Реализация паттерна Наблюдатель для событий симуляции"""
    def __init__(self):
        self._observers = []
    
    def add_observer(self, observer: Callable):
        self._observers.append(observer)
    
    def remove_observer(self, observer: Callable):
        if observer in self._observers:
            self._observers.remove(observer)
    
    def notify_observers(self, event_type: str, data: Any = None):
        for observer in self._observers:
            try:
                observer(event_type, data)
            except Exception:
                logger.exception("Ошибка наблюдателя %r на событии %s", observer, event_type)
