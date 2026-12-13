import pytest

from ledger.split import split_even


def test_even_exact():
    assert split_even(100, 4) == [25, 25, 25, 25]


def test_even_remainder_goes_first():
    assert split_even(10, 3) == [4, 3, 3]


def test_even_sums_to_total():
    assert sum(split_even(1001, 7)) == 1001


def test_even_bad_n():
    with pytest.raises(ValueError):
        split_even(100, 0)
