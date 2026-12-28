from application.contracts.ranking_processor import Ranking
from application.contracts.ranking_view import RankingView


class ConsoleRankingView:
    """Presentacion por consola; puede sustituirse por GUI o web."""

    def mostrar_ranking(self, ranking: Ranking) -> None:
        for puesto, (jugador, puntuacion) in enumerate(ranking, start=1):
            print(f"{puesto}. {jugador}: {puntuacion:.4f}")
