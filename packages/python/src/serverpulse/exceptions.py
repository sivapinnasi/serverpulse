"""Custom exceptions for ServerPulse."""


class ServerPulseError(Exception):
    """Base exception for all ServerPulse errors."""


class CollectorError(ServerPulseError):
    """Raised when a system or application collector fails."""


class ConfigurationError(ServerPulseError):
    """Raised when configuration is invalid."""
