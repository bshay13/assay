"""A tiny HTTP client around an injectable transport."""

from .errors import HTTPStatusError, TransportError
from .timing import timed


class Client:
    def __init__(self, transport):
        # transport(method, url) -> (status, body); raises TransportError on network failure
        self._transport = transport

    @timed
    def request(self, method, url):
        status, body = self._transport(method, url)
        if status >= 400:
            raise HTTPStatusError(status)
        return body

    def get(self, url):
        return self.request("GET", url)

    def post(self, url):
        return self.request("POST", url)
