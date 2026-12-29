from itertools import islice
from collections import defaultdict
from typing import Final, Iterable

from commons.jugador import jugador
from commons.torneo import torneo


PAGERANK_CONSTANT: Final[float] = 1.0
factor_torneo: Final[float] = 0.8
factor_head2head: Final[float] = 0.2
factor_historial: Final[float] = 0.6
factor_recencia: Final[float] = 0.4
suelo_historial: Final[float] = 0.5


def _datos_participante(participante: tuple[int, jugador]) -> tuple[int, str, str]:
    seed, jugador_actual = participante
    nick = jugador_actual.nick.strip()
    main = jugador_actual.main.strip() or nick
    return seed, nick, main


def _normaliza(valores: dict[str, float]) -> dict[str, float]:
    if not valores:
        return {}
    minimo = min(valores.values())
    maximo = max(valores.values())
    intervalo = maximo - minimo
    if intervalo == 0:
        return {nombre: 1.0 for nombre in valores}
    return {nombre: (valor - minimo) / intervalo for nombre, valor in valores.items()}


def puntua(torneo: torneo, participante: str | None = None):
    """Calcula puntos por puesto para uno o todos los participantes del top."""
    top = torneo._limite_top()
    if participante is not None:
        for puesto, datos in enumerate(islice(torneo.participantes, top), 1):
            _, nombre, _ = _datos_participante(datos)
            if nombre == participante:
                return participante, torneo.puntuacion / puesto
        return None
    resultados = []
    for puesto, datos in enumerate(islice(torneo.participantes, top), 1):
        _, nombre, _ = _datos_participante(datos)
        resultados.append((nombre, torneo.puntuacion / puesto))
    return resultados


def TopAcumulativo(torneos: Iterable[torneo]) -> list[tuple[str, float]]:
    """Ranking acumulativo: puntuacion de torneo mas factor upset."""
    puntuaciones: dict[str, float] = defaultdict(float)
    factores_upset: dict[str, float] = defaultdict(float)
    for torneo_actual in torneos:
        for puesto, participante in enumerate(torneo_actual.Top(), 1):
            seed, jugador, _ = _datos_participante(participante)
            puntuaciones[jugador] += torneo_actual.puntuacion / puesto
            factores_upset[jugador] += seed - puesto
    normalizadas = _normaliza(dict(puntuaciones))
    upsets_normalizados = _normaliza(dict(factores_upset))
    return sorted(
        [
            (
                jugador,
                factor_torneo * normalizadas[jugador]
                + factor_head2head * upsets_normalizados[jugador],
            )
            for jugador in normalizadas
        ],
        key=lambda resultado: (-resultado[1], resultado[0]),
    )


def TopAcumulativoConservador(
    torneos: Iterable[torneo],
    torneos_por_anho: int = 4,
    factor_torneo_local: float = factor_torneo,
    factor_head2head_local: float = factor_head2head,
) -> list[tuple[str, float]]:
    """Ranking acumulativo con proteccion del historial y constancia."""
    if torneos_por_anho < 1:
        raise ValueError("torneos_por_anho debe ser positivo")
    if not 0 <= factor_torneo_local <= 1 or not 0 <= factor_head2head_local <= 1:
        raise ValueError("los factores deben estar entre 0 y 1")
    if abs(factor_torneo_local + factor_head2head_local - 1) > 1e-9:
        raise ValueError("factor_torneo + factor_head2head debe ser 1")

    torneos_lista = list(torneos)
    resultados: dict[str, list[float]] = defaultdict(list)
    upsets: dict[str, float] = defaultdict(float)
    participaciones: dict[str, int] = defaultdict(int)
    for torneo_actual in torneos_lista:
        for puesto, participante in enumerate(torneo_actual.Top(), 1):
            seed, jugador, _ = _datos_participante(participante)
            resultados[jugador].append(torneo_actual.puntuacion / puesto)
            upsets[jugador] += seed - puesto
            participaciones[jugador] += 1
    if not resultados:
        return []

    recientes: dict[str, list[float]] = defaultdict(list)
    for torneo_actual in torneos_lista[-torneos_por_anho:]:
        for puesto, participante in enumerate(torneo_actual.Top(), 1):
            _, jugador, _ = _datos_participante(participante)
            recientes[jugador].append(torneo_actual.puntuacion / puesto)

    puntuaciones = {}
    for jugador, valores in resultados.items():
        historial = sum(valores) / len(valores)
        valores_recientes = recientes.get(jugador, valores)
        reciente = sum(valores_recientes) / len(valores_recientes)
        reciente_protegido = max(reciente, historial * suelo_historial)
        puntuaciones[jugador] = factor_historial * historial + factor_recencia * reciente_protegido

    normalizadas = _normaliza(puntuaciones)
    upsets_normalizados = _normaliza(dict(upsets))
    constancia = {jugador: participaciones[jugador] / len(torneos_lista) for jugador in resultados}
    return sorted(
        [
            (
                jugador,
                (factor_torneo_local * normalizadas[jugador] + factor_head2head_local * upsets_normalizados[jugador])
                * (0.75 + 0.25 * constancia[jugador]),
            )
            for jugador in resultados
        ],
        key=lambda resultado: (-resultado[1], resultado[0]),
    )
