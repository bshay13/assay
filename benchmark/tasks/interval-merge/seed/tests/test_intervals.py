from calendarkit.intervals import merge


def test_merge_empty():
    assert merge([]) == []


def test_merge_overlapping():
    assert merge([(1, 3), (2, 6), (8, 10)]) == [(1, 6), (8, 10)]


def test_merge_unsorted():
    assert merge([(8, 10), (1, 3), (2, 4)]) == [(1, 4), (8, 10)]


def test_merge_touching():
    assert merge([(1, 2), (2, 3)]) == [(1, 3)]


def test_merge_contained():
    assert merge([(1, 10), (2, 3)]) == [(1, 10)]
