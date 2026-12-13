import pytest

from textkit.slug import slugify


def test_happy_truncates():
    assert slugify("hello world foo", max_len=11) == "hello-world"


def test_default_unchanged():
    assert slugify("Hello World") == "hello-world"
    assert slugify("a " * 100) == "-".join(["a"] * 100)
    assert slugify("Hello World", max_len=None) == "hello-world"


def test_cuts_at_word_boundary():
    assert slugify("hello world foo", max_len=14) == "hello-world"
    assert slugify("hello world foo", max_len=12) == "hello-world"
    assert slugify("one two three", max_len=9) == "one-two"


def test_boundary_exactly_at_limit():
    # slug "hello-world-foo": char at index 11 is the hyphen
    assert slugify("hello world foo", max_len=11) == "hello-world"
    assert slugify("ab cd", max_len=2) == "ab"


def test_never_trailing_hyphen():
    for n in range(1, 25):
        out = slugify("The quick brown fox jumps over", max_len=n)
        assert not out.endswith("-"), (n, out)
        assert not out.startswith("-"), (n, out)


def test_never_exceeds_max_len():
    text = "The quick brown-fox jumps -- over the lazy dog 12345"
    for n in range(1, 60):
        assert len(slugify(text, max_len=n)) <= n


def test_result_is_prefix_of_full_slug_on_boundary():
    text = "alpha beta gamma delta"
    full = slugify(text)
    for n in range(1, len(full) + 5):
        out = slugify(text, max_len=n)
        assert full.startswith(out)
        if out != full:
            assert full[len(out)] == "-" or len(out) == n


def test_long_single_word_hard_cut():
    assert slugify("supercalifragilistic", max_len=5) == "super"
    assert slugify("supercalifragilistic extra", max_len=5) == "super"


def test_hard_cut_no_trailing_hyphen():
    assert slugify("ab-cd", max_len=3) == "ab"
    assert slugify("a-supercalifragilistic", max_len=1) == "a"


def test_max_len_larger_than_slug():
    assert slugify("hello world", max_len=100) == "hello-world"
    assert slugify("hello world", max_len=11) == "hello-world"


def test_nonpositive_max_len_raises():
    with pytest.raises(ValueError):
        slugify("hello", max_len=0)
    with pytest.raises(ValueError):
        slugify("hello", max_len=-3)


def test_unicode_folded_then_limited():
    assert slugify("Crème Brûlée Délicieux", max_len=12) == "creme-brulee"
    assert slugify("Crème Brûlée Délicieux", max_len=30) == "creme-brulee-delicieux"
    # length is measured after folding, not on the raw input
    assert slugify("Éléphant Été", max_len=8) == "elephant"


def test_empty_with_max_len():
    assert slugify("", max_len=5) == ""
    assert slugify("!!!", max_len=5) == ""
