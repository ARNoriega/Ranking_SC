import tkinter as tk

from application.desktop.aplicacion import Aplicacion
from application.rankings.service import RankingService
from application.rankings.top_acumulativo_processor import TopAcumulativoProcessor
from application.tournaments.service import TorneoService
from database.json_repository import JsonRepository


def crear_app() -> Aplicacion:
    root = tk.Tk()
    repository = JsonRepository("data/resultados.json")
    service = RankingService(
        repository,
        TopAcumulativoProcessor(),
    )
    return Aplicacion(root, service, TorneoService(repository))
