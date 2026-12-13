"""Deprecated-keyword support for the user_id -> account_id rename."""

import functools
import warnings


def legacy_user_id(fn):
    """Accept the old `user_id=` keyword, warn, and map it to `account_id`.

    The alias is consumed here, so it never reaches the wrapped function's
    **kwargs (and from there downstream callees).
    """

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" in kwargs:
            if "account_id" in kwargs:
                raise TypeError(f"{fn.__name__}() got both account_id and user_id")
            warnings.warn(
                f"{fn.__qualname__}(): 'user_id' is deprecated, use 'account_id'",
                DeprecationWarning,
                stacklevel=2,
            )
            kwargs["account_id"] = kwargs.pop("user_id")
        return fn(*args, **kwargs)

    return wrapper
