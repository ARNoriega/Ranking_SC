from application.contracts.ranking_processor import Ranking
from application.contracts.ranking_view import RankingView


class RankingPresenter:
    """Presentador que mantiene la vista fuera de la logica de negocio."""

    def __init__(self, view: RankingView) -> None:
        self.view = view

    def presentar(self, ranking: Ranking) -> None:
        self.view.mostrar_ranking(ranking)
