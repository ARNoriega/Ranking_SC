from random import Random
from time import perf_counter
from datetime import date
from typing import Any

from commons.jugador import jugador as modelo_jugador
from commons.torneo import torneo
from engine.ranking_engine import TopAcumulativo


def crear_muestras(seed: int = 42, torneos_count: int = 12) -> list[torneo]:
    """Genera torneos reproducibles para pruebas, fuera de la aplicacion."""
    random = Random(seed)
    jugadores = [f"Jugador{i}" for i in range(1, 36)]
    torneos = []
    for indice in range(torneos_count):
        asistentes = [jugador for jugador in jugadores if random.random() < 0.75]
        while len(asistentes) < 17:
            candidato = jugadores[len(asistentes)]
            if candidato not in asistentes:
                asistentes.append(candidato)
        asistentes = asistentes[:39]
        semillas = {jugador: puesto + 1 for puesto, jugador in enumerate(asistentes)}
        orden = sorted(asistentes, key=lambda jugador: semillas[jugador])
        if indice in (4, 9) and len(orden) > 8:
            orden[0], orden[7] = orden[7], orden[0]
        participantes = [
            (semillas[nick], modelo_jugador(nick, nick))
            for nick in orden
        ]
        torneos.append(
            torneo(
                800.0 + indice * 100.0,
                participantes,
                f"Muestra {indice + 1}",
                date.today(),
            )
        )
    return torneos


def crear_demo_torneos(seed: int = 1234, cantidad: int = 4) -> list[torneo]:
    """Crea una demo pequena y reproducible para probar la aplicacion visual."""
    if cantidad < 1:
        raise ValueError("cantidad debe ser positiva")

    random = Random(seed)
    jugadores = [f"DemoJugador{i}" for i in range(1, 25)]
    torneos = []
    for indice in range(cantidad):
        asistentes = jugadores[:]
        random.shuffle(asistentes)
        asistentes = asistentes[:16 + indice % 9]
        semillas = {jugador: puesto + 1 for puesto, jugador in enumerate(asistentes)}
        resultado = sorted(
            asistentes,
            key=lambda jugador: semillas[jugador] + random.randint(-4, 4),
        )
        participantes = [
            (semillas[nick], modelo_jugador(nick, nick))
            for nick in resultado
        ]
        torneos.append(
            torneo(
                800.0 + indice * 350.0,
                participantes,
                f"Demo {indice + 1}",
                date.today(),
            )
        )
    return torneos


def ejecutar_simulacion(torneos: list[torneo]) -> dict[str, Any]:
    """Ejecuta TopAcumulativo y mide su coste temporal."""
    inicio = perf_counter()
    ranking = TopAcumulativo(torneos)
    return {
        "ranking": ranking,
        "tiempo_segundos": perf_counter() - inicio,
        "torneos": len(torneos),
        "jugadores_maximos": max((len(t.participantes) for t in torneos), default=0),
    }


if __name__ == "__main__":
    from data.simulation_graph import guardar_grafica

    datos = ejecutar_simulacion(crear_muestras())
    guardar_grafica(datos)
    print(datos)
