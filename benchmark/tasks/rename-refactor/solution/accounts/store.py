"""In-memory account storage.

Balances are integer cents.
"""

_DEFAULT = {
    1: {"balance": 12000, "closed": False, "frozen": False},
    2: {"balance": 550, "closed": False, "frozen": False},
    3: {"balance": 0, "closed": True, "frozen": False},
}
from .compat import legacy_user_id

_ACCOUNTS: dict = {}


def reset():
    _ACCOUNTS.clear()
    _ACCOUNTS.update({k: dict(v) for k, v in _DEFAULT.items()})


reset()


@legacy_user_id
def get_balance(account_id):
    """Return the balance in cents.

    >>> get_balance(account_id=1)
    12000
    >>> get_balance(2)
    550
    """
    return _ACCOUNTS[account_id]["balance"]


@legacy_user_id
def fetch_account(account_id, *, include_closed=False):
    """Return a copy of the account record; KeyError if missing (or closed)."""
    acct = _ACCOUNTS[account_id]
    if acct["closed"] and not include_closed:
        raise KeyError(account_id)
    return dict(acct)


@legacy_user_id
def mark_closed(account_id):
    _ACCOUNTS[account_id]["closed"] = True


@legacy_user_id
def mark_frozen(account_id):
    _ACCOUNTS[account_id]["frozen"] = True
