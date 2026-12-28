from collections.abc import Iterable
from typing import Protocol

from processing.ranking_engine import Torneo


Ranking = list[tuple[str, float]]


class RankingProcessor(Protocol):
    """Contrato que necesita la aplicacion para calcular rankings."""

    def calcular(self, torneos: Iterable[Torneo]) -> Ranking:
        ...
