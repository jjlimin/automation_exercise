"""Errors raised by services. main.py maps them to HTTP responses."""


class DomainError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class NotAuthenticated(DomainError):
    pass


class NotFound(DomainError):
    pass


class Conflict(DomainError):
    pass
