"""Domain exceptions. Services raise these; ``main.py`` maps them to HTTP responses.

Services must never import FastAPI / raise HTTPException — keep them framework-agnostic.
"""


class TapaalError(Exception):
    """Base class for all domain errors."""


class NotFoundError(TapaalError):
    def __init__(self, resource: str, identifier: object) -> None:
        super().__init__(f"{resource} '{identifier}' not found")
        self.resource = resource
        self.identifier = identifier


class ConflictError(TapaalError):
    pass


class PayloadTooLargeError(TapaalError):
    def __init__(self, limit: int) -> None:
        super().__init__(f"Payload exceeds the maximum size of {limit} bytes")
        self.limit = limit


class SignatureRejectedError(TapaalError):
    pass


class InvalidDestinationUrlError(TapaalError):
    pass


class SecretDecryptionError(TapaalError):
    pass


class RateLimitExceededError(TapaalError):
    def __init__(self, retry_after_seconds: int) -> None:
        self.retry_after_seconds = max(1, retry_after_seconds)
        super().__init__(f"Rate limit exceeded; retry after {self.retry_after_seconds} seconds")
