"""Append-only audit log. Entries are shipped as JSON lines to an external
collector, so the field names here are a wire format."""

import json

LOG: list = []


def record(event, user_id, *, reason=None, **extra):
    entry = {"event": event, "user_id": user_id, "reason": reason, "extra": extra}
    LOG.append(entry)
    return entry


def dump():
    return "\n".join(json.dumps(e, sort_keys=True) for e in LOG)


def clear():
    LOG.clear()
