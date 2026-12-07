"""In-memory account storage.

Balances are integer cents.
"""

_DEFAULT = {
    1: {"balance": 12000, "closed": False, "frozen": False},
    2: {"balance": 550, "closed": False, "frozen": False},
    3: {"balance": 0, "closed": True, "frozen": False},
}
_ACCOUNTS: dict = {}


def reset():
    _ACCOUNTS.clear()
    _ACCOUNTS.update({k: dict(v) for k, v in _DEFAULT.items()})


reset()


def get_balance(user_id):
    """Return the balance in cents.

    >>> get_balance(user_id=1)
    12000
    >>> get_balance(2)
    550
    """
    return _ACCOUNTS[user_id]["balance"]


def fetch_account(user_id, *, include_closed=False):
    """Return a copy of the account record; KeyError if missing (or closed)."""
    acct = _ACCOUNTS[user_id]
    if acct["closed"] and not include_closed:
        raise KeyError(user_id)
    return dict(acct)


def mark_closed(user_id):
    _ACCOUNTS[user_id]["closed"] = True


def mark_frozen(user_id):
    _ACCOUNTS[user_id]["frozen"] = True
