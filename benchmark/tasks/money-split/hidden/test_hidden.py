import pytest

from ledger.split import split_weighted


def test_happy_proportional():
    assert split_weighted(100, [1, 3]) == [25, 75]


def test_happy_exact_three_way():
    assert split_weighted(600, [1, 2, 3]) == [100, 200, 300]


def test_sums_exactly_to_total():
    assert split_weighted(10, [1, 1, 1]) == [4, 3, 3]
    for total in (1, 7, 99, 1001, 12345):
        for ws in ([1, 1, 1], [3, 5, 7, 11], [1, 2, 3, 4, 5, 6, 7], [1, 1000]):
            assert sum(split_weighted(total, ws)) == total


def test_largest_remainder_not_plain_rounding():
    # 10 * [1,2,2]/5 = 2,4,4 exact; use one where rounding drifts
    assert split_weighted(10, [1, 1, 1]) == [4, 3, 3]
    # 100 over 7 equal weights: naive rounding gives 14*7=98
    assert split_weighted(100, [1] * 7) == [15, 15, 14, 14, 14, 14, 14]


def test_largest_remainder_picks_biggest_fraction():
    # exact shares: 1.667, 3.333, 5.0 -> floor 1,3,5 ; leftover to idx 0
    assert split_weighted(10, [1, 2, 3]) == [2, 3, 5]
    # exact: 0.4, 0.6 ... -> floors 0,0 ; leftover 1 goes to larger remainder (idx 1)
    assert split_weighted(1, [2, 3]) == [0, 1]


def test_tie_break_earlier_index_first():
    assert split_weighted(1, [1, 1]) == [1, 0]
    assert split_weighted(2, [1, 1, 1]) == [1, 1, 0]


def test_zero_weights_get_zero():
    assert split_weighted(5, [0, 1, 0, 1]) == [0, 3, 0, 2]
    assert split_weighted(1, [0, 0, 1]) == [0, 0, 1]


def test_negative_total_symmetric():
    assert split_weighted(-100, [1, 1, 1]) == [-34, -33, -33]
    assert split_weighted(-10, [1, 2, 3]) == [-2, -3, -5]
    assert split_weighted(-1, [1, 1]) == [-1, 0]


def test_zero_total():
    assert split_weighted(0, [1, 2, 3]) == [0, 0, 0]


def test_empty_weights_raise():
    with pytest.raises(ValueError):
        split_weighted(100, [])


def test_all_zero_weights_raise():
    with pytest.raises(ValueError):
        split_weighted(100, [0, 0, 0])


def test_negative_weight_raises():
    with pytest.raises(ValueError):
        split_weighted(100, [1, -1, 3])


def test_input_not_mutated():
    ws = [3, 1, 2]
    split_weighted(100, ws)
    assert ws == [3, 1, 2]


def test_returns_list_of_ints():
    out = split_weighted(100, [1, 2, 3])
    assert isinstance(out, list)
    assert all(type(x) is int for x in out)
    out2 = split_weighted(-7, (1, 1))
    assert isinstance(out2, list) and all(type(x) is int for x in out2)
