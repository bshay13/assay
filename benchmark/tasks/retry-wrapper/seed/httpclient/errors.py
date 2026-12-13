class TransportError(OSError):
    """Network-level failure (connection reset, DNS, timeout)."""


class HTTPStatusError(Exception):
    """The server answered with an error status."""

    def __init__(self, status):
        super().__init__(f"HTTP {status}")
        self.status = status
