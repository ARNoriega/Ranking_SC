from engine.ranking_service import Ranking


def mostrar_ranking(ranking: Ranking) -> None:
    for puesto, (jugador, puntuacion) in enumerate(ranking, start=1):
        print(f"{puesto}. {jugador}: {puntuacion:.4f}")
