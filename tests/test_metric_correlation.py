import math

import pytest

from emqos.analysis.metrics import DataAnalyzer


class Engine:
    def __init__(self, samples):
        self.samples = samples

    def get_metric_samples(self, metric_name):
        assert metric_name == "power"
        return self.samples


def test_correlates_only_matching_timestamps_in_sorted_order():
    samples = {
        "a": {3: 3, 1: 1, 2: 2, 4: 99},
        "b": {2: 20, 3: 30, 1: 10, 5: -99},
    }
    result = DataAnalyzer(Engine(samples)).analyze_correlation_matrix("power")
    assert result["metric"] == "power"
    assert result["component_ids"] == ["a", "b"]
    assert result["matrix"] == [[1.0, 1.0], [1.0, 1.0]]


def test_insufficient_or_constant_overlap_is_none():
    samples = {
        "a": {1: 1, 2: 2, 3: 3},
        "b": {1: 1, 2: 2, 3: 3, 4: 4},
        "c": {1: 5, 2: 5, 3: 5},
    }
    matrix = DataAnalyzer(Engine(samples)).analyze_correlation_matrix("power")["matrix"]
    assert matrix[0][1] == pytest.approx(1.0)
    assert matrix[0][2] is None
    assert matrix[1][2] is None

