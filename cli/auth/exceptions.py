from __future__ import annotations


class InvalidTokenSignatureError(Exception):
    pass


class JwksUnavailableError(Exception):
    pass


class SessionExpiredError(Exception):
    def __str__(self):
        return "Session expired."
