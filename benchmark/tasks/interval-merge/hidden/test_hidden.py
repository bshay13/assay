import copy

from calendarkit.intervals import merge, subtract


def test_basic_subtract():
    assert subtract([(0, 10)], [(3, 5)]) == [(0, 3), (5, 10)]


def test_no_busy_returns_free_intervals():
    assert subtract([(0, 10), (20, 30)], []) == [(0, 10), (20, 30)]


def test_empty_intervals():
    assert subtract([], [(1, 2)]) == []
    assert subtract([], []) == []


def test_unsorted_and_overlapping_inputs():
    result = subtract([(20, 30), (0, 10), (5, 15)], [(12, 14), (2, 3), (2, 4)])
    assert result == [(0, 2), (4, 12), (14, 15), (20, 30)]


def test_unsorted_busy():
    assert subtract([(0, 20)], [(15, 18), (1, 3), (5, 7)]) == [
        (0, 1), (3, 5), (7, 15), (18, 20)
    ]


def test_inputs_not_mutated_lists():
    intervals = [(20, 30), (0, 10)]
    busy = [(25, 28), (3, 4)]
    i_copy, b_copy = copy.deepcopy(intervals), copy.deepcopy(busy)
    subtract(intervals, busy)
    assert intervals == i_copy
    assert busy == b_copy


def test_inputs_not_mutated_inner_lists():
    intervals = [[20, 30], [0, 10]]
    busy = [[25, 28], [3, 4]]
    i_copy, b_copy = copy.deepcopy(intervals), copy.deepcopy(busy)
    subtract(intervals, busy)
    assert intervals == i_copy
    assert busy == b_copy


def test_touching_boundaries_half_open():
    assert subtract([(0, 20)], [(5, 10)]) == [(0, 5), (10, 20)]
    assert subtract([(0, 5)], [(5, 10)]) == [(0, 5)]
    assert subtract([(5, 10)], [(0, 5)]) == [(5, 10)]
    assert subtract([(0, 10)], [(0, 5)]) == [(5, 10)]
    assert subtract([(0, 10)], [(5, 10)]) == [(0, 5)]


def test_zero_length_results_dropped():
    assert subtract([(0, 10)], [(0, 10)]) == []
    assert subtract([(0, 10)], [(0, 4), (4, 10)]) == []
    assert subtract([(0, 10)], [(-5, 20)]) == []


def test_zero_length_busy_does_not_split():
    assert subtract([(0, 10)], [(5, 5)]) == [(0, 10)]


def test_busy_spans_multiple_intervals():
    result = subtract([(0, 5), (10, 15), (20, 25)], [(3, 22)])
    assert result == [(0, 3), (22, 25)]


def test_busy_outside_any_interval():
    assert subtract([(10, 20)], [(0, 5), (30, 40)]) == [(10, 20)]


def test_result_is_sorted_list_of_tuples():
    result = subtract([[30, 40], [0, 20]], [[10, 12]])
    assert isinstance(result, list)
    assert all(isinstance(x, tuple) for x in result)
    assert result == sorted(result)
    assert result == [(0, 10), (12, 20), (30, 40)]


def test_merge_behaviour_unchanged():
    assert merge([(8, 10), (1, 3), (2, 4), (4, 5)]) == [(1, 5), (8, 10)]
    data = [(5, 6), (1, 2)]
    merge(data)
    assert data == [(5, 6), (1, 2)]
