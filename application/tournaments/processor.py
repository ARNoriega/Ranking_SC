from collections.abc import Iterable

from application.contracts.ranking_processor import Ranking, RankingProcessor
from processing.ranking_engine import Torneo


class TorneoProcessor:
    """Adaptador de la capa de procesado al contrato de aplicacion."""

    def __init__(self, processor: RankingProcessor) -> None:
        self.processor = processor

    def calcular(self, torneos: Iterable[Torneo]) -> Ranking:
        return self.processor.calcular(torneos)
