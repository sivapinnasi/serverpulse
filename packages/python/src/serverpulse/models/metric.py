"""Standard metric data contract."""

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(slots=True)
class Metric:
    """Represents a single observed metric matching specification/metric-schema.json."""

    name: str
    value: float | int | str | bool | None
    unit: str
    source: str
    timestamp: str
    available: bool
    reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize metric to a JSON-compatible dictionary."""
        return asdict(self)
