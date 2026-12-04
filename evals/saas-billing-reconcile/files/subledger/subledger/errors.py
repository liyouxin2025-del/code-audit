"""Domain exceptions for subledger."""


class SubledgerError(Exception):
    """Base error for recoverable billing and CLI errors."""


class TenantNotFoundError(SubledgerError):
    """Raised when a tenant record or settings lookup fails."""


class ValidationError(SubledgerError):
    """Raised on invalid input payloads or arguments."""


class SignatureError(SubledgerError):
    """Raised when webhook HMAC verification fails."""


class SyncError(SubledgerError):
    """Raised when batch feed ingestion cannot complete."""
