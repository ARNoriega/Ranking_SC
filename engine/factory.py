from pathlib import Path

from data.json_repository import json_repository
from engine.ranking_engine import TopAcumulativo
from engine.ranking_service import ranking_service
from engine.torneo_service import torneo_service


def crear_servicios(
    path: str | Path = "data/resultados.json",
) -> tuple[ranking_service, torneo_service]:
    repository = json_repository(path)
    return (
        ranking_service(repository, TopAcumulativo),
        torneo_service(repository),
    )
