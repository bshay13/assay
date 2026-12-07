"""Tiny static-file helpers for the public directory."""

import mimetypes
import os
from pathlib import PurePosixPath
from urllib.parse import unquote


def _resolve(root, relpath):
    """Resolve relpath safely inside root; return (real_path, decoded_relpath).

    Raises PermissionError for anything that is not strictly inside root.
    """
    if not isinstance(relpath, str) or "\x00" in relpath:
        raise PermissionError("invalid path")
    decoded = unquote(relpath)
    if "\x00" in decoded:
        raise PermissionError("invalid path")
    if decoded.startswith(("/", "\\")) or os.path.isabs(decoded):
        raise PermissionError("absolute paths are not allowed")
    root_real = os.path.realpath(root)
    target = os.path.realpath(os.path.join(root_real, decoded))
    if target == root_real or os.path.commonpath([root_real, target]) != root_real:
        raise PermissionError("path escapes public root")
    return target, decoded


def _read(target, relpath):
    if not os.path.isfile(target):
        raise FileNotFoundError(relpath)
    with open(target, "rb") as f:
        return f.read()


def read_public(root, relpath):
    """Return the bytes of the file at relpath inside the public dir root.

    Raises FileNotFoundError if the file does not exist and PermissionError
    if relpath escapes root.
    """
    target, _ = _resolve(root, relpath)
    return _read(target, relpath)


def read_public_attachment(root, relpath):
    """Return (filename, data, content_type) for serving relpath as a download."""
    target, decoded = _resolve(root, relpath)
    data = _read(target, relpath)
    filename = PurePosixPath(decoded).name
    content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
    return filename, data, content_type
