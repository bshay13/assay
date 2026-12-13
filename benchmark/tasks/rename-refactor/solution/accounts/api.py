"""JSON request handling for the HTTP layer."""

import json

from .compat import legacy_user_id
from .service import AccountService

_SERVICE = AccountService()

ACTIONS = {"balance": "balance", "freeze": "freeze", "close": "close"}

# Name of the identifier parameter on AccountService methods.
_ID_PARAM = "account_id"


@legacy_user_id
def serialize_event(event, account_id):
    """Event message published to the message bus (consumers read `user_id`)."""
    return json.dumps({"event": event, "user_id": account_id}, sort_keys=True)


def handle_request(raw):
    """Handle {"action": ..., "user_id": ...} and return a JSON response."""
    payload = json.loads(raw)
    method = getattr(_SERVICE, ACTIONS[payload["action"]])
    result = method(**{_ID_PARAM: payload["user_id"]})
    return json.dumps({"user_id": payload["user_id"], "result": result}, sort_keys=True)
