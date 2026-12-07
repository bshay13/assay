"""Account operations."""

from . import audit, store
from .context import traced


@traced
def close_account(user_id, reason=None, **extra):
    """Close an account and audit it. Extra keyword fields go to the audit entry."""
    store.mark_closed(user_id)
    return audit.record("closed", user_id, reason=reason, **extra)


def _guarded(fn, *args, **kwargs):
    """Single choke point for state-changing store calls."""
    return fn(*args, **kwargs)


class AccountService:
    def balance(self, user_id):
        return store.get_balance(user_id)

    def freeze(self, user_id, reason=None):
        _guarded(store.mark_frozen, user_id)
        return audit.record("frozen", user_id, reason=reason)

    def close(self, user_id, reason=None, **extra):
        return close_account(user_id, reason=reason, **extra)
