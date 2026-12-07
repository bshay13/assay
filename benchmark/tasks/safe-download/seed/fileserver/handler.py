"""Tiny static-file helpers for the public directory."""

import os


def read_public(root, relpath):
    """Return the bytes of the file at relpath inside the public dir root.

    Raises FileNotFoundError if the file does not exist.
    """
    path = os.path.join(root, relpath)
    if not os.path.isfile(path):
        raise FileNotFoundError(relpath)
    with open(path, "rb") as f:
        return f.read()
