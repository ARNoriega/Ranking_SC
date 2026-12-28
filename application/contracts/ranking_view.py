from typing import Protocol

from application.contracts.ranking_processor import Ranking


class RankingView(Protocol):
    """Contrato de presentacion independiente de la interfaz concreta."""

    def mostrar_ranking(self, ranking: Ranking) -> None:
        ...
