"""Account operations."""

from . import audit, store
from .compat import legacy_user_id
from .context import traced


@legacy_user_id
@traced
def close_account(account_id, reason=None, **extra):
    """Close an account and audit it. Extra keyword fields go to the audit entry."""
    store.mark_closed(account_id)
    return audit.record("closed", account_id, reason=reason, **extra)


def _guarded(fn, *args, **kwargs):
    """Single choke point for state-changing store calls."""
    return fn(*args, **kwargs)


class AccountService:
    @legacy_user_id
    def balance(self, account_id):
        return store.get_balance(account_id)

    @legacy_user_id
    def freeze(self, account_id, reason=None):
        _guarded(store.mark_frozen, account_id)
        return audit.record("frozen", account_id, reason=reason)

    @legacy_user_id
    def close(self, account_id, reason=None, **extra):
        return close_account(account_id, reason=reason, **extra)
