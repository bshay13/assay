import os

import pytest

from fileserver.handler import read_public_attachment


@pytest.fixture
def root(tmp_path):
    pub = tmp_path / "public"
    (pub / "docs").mkdir(parents=True)
    (pub / "hello.txt").write_bytes(b"hello")
    (pub / "docs" / "guide.pdf").write_bytes(b"%PDF-1.4")
    (pub / "docs" / "data.json").write_bytes(b"{}")
    (pub / "blob.unknownext123").write_bytes(b"\x00\x01")
    (pub / "README").write_bytes(b"readme")
    (tmp_path / "secret.txt").write_bytes(b"TOPSECRET")
    (tmp_path / "public_evil").mkdir()
    (tmp_path / "public_evil" / "x.txt").write_bytes(b"evil")
    return str(pub)


def test_happy_returns_tuple(root):
    assert read_public_attachment(root, "hello.txt") == ("hello.txt", b"hello", "text/plain")


def test_filename_is_basename_only(root):
    name, data, ctype = read_public_attachment(root, "docs/guide.pdf")
    assert name == "guide.pdf"
    assert data == b"%PDF-1.4"
    assert ctype == "application/pdf"


def test_content_type_json(root):
    assert read_public_attachment(root, "docs/data.json")[2] == "application/json"


def test_content_type_default_octet_stream(root):
    assert read_public_attachment(root, "blob.unknownext123")[2] == "application/octet-stream"
    assert read_public_attachment(root, "README")[2] == "application/octet-stream"


def test_missing_file_raises_filenotfound(root):
    with pytest.raises(FileNotFoundError):
        read_public_attachment(root, "nope.txt")
    with pytest.raises(FileNotFoundError):
        read_public_attachment(root, "docs/nope.txt")


def test_dotdot_traversal(root):
    for p in ("../secret.txt", "docs/../../secret.txt", "../../../../etc/passwd"):
        with pytest.raises(PermissionError):
            read_public_attachment(root, p)


def test_traversal_to_nonexistent_is_permission_not_notfound(root):
    with pytest.raises(PermissionError):
        read_public_attachment(root, "../does-not-exist")


def test_sibling_prefix_directory(root):
    with pytest.raises(PermissionError):
        read_public_attachment(root, "../public_evil/x.txt")


def test_absolute_path(root):
    with pytest.raises(PermissionError):
        read_public_attachment(root, "/etc/passwd")


def test_percent_encoded_traversal(root):
    for p in ("%2e%2e/secret.txt", "%2E%2E%2Fsecret.txt", "docs/%2e%2e/%2e%2e/secret.txt"):
        with pytest.raises(PermissionError):
            read_public_attachment(root, p)


def test_symlink_file_escape(root, tmp_path):
    os.symlink(str(tmp_path / "secret.txt"), os.path.join(root, "link.txt"))
    with pytest.raises(PermissionError):
        read_public_attachment(root, "link.txt")


def test_symlink_dir_escape(root, tmp_path):
    os.symlink(str(tmp_path), os.path.join(root, "up"))
    with pytest.raises(PermissionError):
        read_public_attachment(root, "up/secret.txt")


def test_null_byte(root):
    with pytest.raises(PermissionError):
        read_public_attachment(root, "hello.txt\x00.png")
    with pytest.raises(PermissionError):
        read_public_attachment(root, "hello.txt%00.png")
