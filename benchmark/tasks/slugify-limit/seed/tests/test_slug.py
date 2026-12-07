from textkit.slug import slugify


def test_basic():
    assert slugify("Hello World") == "hello-world"


def test_punctuation_collapsed():
    assert slugify("  Hello,   World!! ") == "hello-world"


def test_accents_folded():
    assert slugify("Crème Brûlée") == "creme-brulee"


def test_empty():
    assert slugify("") == ""


def test_digits_kept():
    assert slugify("Top 10 Tips") == "top-10-tips"
