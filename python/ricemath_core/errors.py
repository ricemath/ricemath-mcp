"""The structured error of every tool. It has the same five keys each time."""

from __future__ import annotations

from typing import Any


class ToolError(Exception):
    """An error that a tool returns as data: error, message, limit, field, unit."""

    def __init__(
        self,
        error: str,
        message: str,
        field: str | None = None,
        limit: dict[str, Any] | None = None,
        unit: str | None = None,
    ) -> None:
        """Keep the parts of the error."""
        super().__init__(message)
        self.error = error
        self.message = message
        self.field = field
        self.limit = limit
        self.unit = unit

    def to_dict(self) -> dict[str, Any]:
        """Return the error in the form of section 2 of the plan."""
        return {
            "error": self.error,
            "message": self.message,
            "limit": self.limit,
            "field": self.field,
            "unit": self.unit,
        }
