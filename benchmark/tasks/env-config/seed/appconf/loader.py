import json
import os

# path -> (mtime_ns, parsed config); avoids re-parsing unchanged files
_CACHE = {}


def load(path):
    """Load a JSON config file into a dict.

    Raises FileNotFoundError if the file is missing and ValueError if it
    contains invalid JSON.
    """
    mtime = os.stat(path).st_mtime_ns
    cached = _CACHE.get(path)
    if cached is not None and cached[0] == mtime:
        return cached[1]
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    _CACHE[path] = (mtime, data)
    return data
