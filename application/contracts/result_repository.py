from pathlib import Path
from typing import Any, Protocol


class ResultRepository(Protocol):
    """Contrato de persistencia que usa la aplicacion."""

    def load(self) -> dict[str, Any]:
        ...

    def save(self, data: dict[str, Any]) -> None:
        ...

    def apartar_archivo_corrupto(self) -> Path | None:
        ...
