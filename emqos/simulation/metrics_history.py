"""Окно последних значений для анализа и визуализации."""

from collections import deque

HISTORY_LIMIT = 10_000


class RecentMetrics(deque):
    """История метрики с доступом к срезам, используемым графиками."""

    def __init__(self):
        super().__init__(maxlen=HISTORY_LIMIT)

    def __getitem__(self, index):
        if isinstance(index, slice):
            return list(self)[index]
        return super().__getitem__(index)
