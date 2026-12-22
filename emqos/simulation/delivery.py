"""Timestamp-ordered signal deliveries between simulation components."""

import heapq
from dataclasses import dataclass
from typing import FrozenSet, Optional, Tuple

from emqos.physics.signals import OpticalSignal

Connection = Tuple[str, str, str, str]


@dataclass(frozen=True)
class Delivery:
    time: float
    connection: Connection
    signal: OpticalSignal
    visited: FrozenSet[Tuple[str, str]]


class DeliveryQueue:
    """A stable min-heap of signals ready to enter a component."""

    def __init__(self):
        self._heap = []
        self._sequence = 0

    def schedule(self, connection: Connection, signal: OpticalSignal,
                 current_time: float, visited: FrozenSet[Tuple[str, str]]) -> None:
        groups = {}
        for pulse in signal.pulses:
            arrival = max(current_time, pulse.timestamp)
            groups.setdefault(arrival, []).append(pulse)
        if not groups:
            groups[current_time] = []

        for arrival, pulses in groups.items():
            if len(groups) == 1:
                grouped_signal = signal
            else:
                grouped_signal = OpticalSignal()
                grouped_signal.pulses = pulses
                grouped_signal.noise_power = signal.noise_power
                grouped_signal.background = signal.background
                grouped_signal.spectrum = signal.spectrum
            delivery = Delivery(arrival, connection, grouped_signal, visited)
            heapq.heappush(self._heap, (arrival, self._sequence, delivery))
            self._sequence += 1

    def pop_due(self, end_time: float) -> Optional[Delivery]:
        if self._heap and self._heap[0][0] <= end_time:
            return heapq.heappop(self._heap)[2]
        return None

    def clear(self) -> None:
        self._heap.clear()

    def is_empty(self) -> bool:
        return not self._heap
