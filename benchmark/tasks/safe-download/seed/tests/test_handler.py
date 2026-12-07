import pytest

from fileserver.handler import read_public


@pytest.fixture
def root(tmp_path):
    pub = tmp_path / "public"
    (pub / "docs").mkdir(parents=True)
    (pub / "hello.txt").write_bytes(b"hello")
    (pub / "docs" / "guide.pdf").write_bytes(b"%PDF-1.4")
    return str(pub)


def test_read_top_level(root):
    assert read_public(root, "hello.txt") == b"hello"


def test_read_nested(root):
    assert read_public(root, "docs/guide.pdf") == b"%PDF-1.4"


def test_missing(root):
    with pytest.raises(FileNotFoundError):
        read_public(root, "nope.txt")
