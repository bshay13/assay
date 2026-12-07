import copy
import json
import os

PREFIX = "APP_"
SEPARATOR = "__"

# path -> (mtime_ns, parsed config); avoids re-parsing unchanged files
_CACHE = {}

_TRUE = {"true", "1", "yes"}
_FALSE = {"false", "0", "no"}


def _read(path):
    mtime = os.stat(path).st_mtime_ns
    cached = _CACHE.get(path)
    if cached is not None and cached[0] == mtime:
        return cached[1]
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    _CACHE[path] = (mtime, data)
    return data


def _cast(raw, existing, name):
    try:
        if isinstance(existing, bool):
            lowered = raw.strip().lower()
            if lowered in _TRUE:
                return True
            if lowered in _FALSE:
                return False
            raise ValueError("not a boolean")
        if isinstance(existing, int):
            return int(raw.strip())
        if isinstance(existing, float):
            return float(raw.strip())
        if isinstance(existing, dict):
            raise ValueError("cannot override a nested section with a scalar")
    except ValueError as exc:
        raise ValueError(
            f"invalid value {raw!r} for config key {name}: {exc}"
        ) from None
    return raw


def _find_key(mapping, segment):
    if segment in mapping:
        return segment
    for key in mapping:
        if isinstance(key, str) and key.lower() == segment:
            return key
    return segment


def load(path, environ=os.environ):
    """Load a JSON config file into a dict, applying APP_* env overrides.

    APP_DB__PORT overrides cfg["db"]["port"]. Overrides are cast to the type
    of the value already in the file; keys not in the file are added as
    strings. Raises FileNotFoundError if the file is missing and ValueError
    for invalid JSON or an override that cannot be cast.
    """
    cfg = copy.deepcopy(_read(path))
    for name, raw in environ.items():
        if not name.startswith(PREFIX):
            continue
        segments = name[len(PREFIX):].lower().split(SEPARATOR)
        if not all(segments):
            continue
        node = cfg
        for seg in segments[:-1]:
            key = _find_key(node, seg)
            child = node.get(key)
            if child is None:
                child = node[key] = {}
            elif not isinstance(child, dict):
                raise ValueError(
                    f"cannot apply {name}: config key {key!r} is not a section"
                )
            node = child
        leaf = _find_key(node, segments[-1])
        if leaf in node:
            node[leaf] = _cast(raw, node[leaf], name)
        else:
            node[leaf] = raw
    return cfg
