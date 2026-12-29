from dataclasses import dataclass, field
from datetime import date

from .jugador import jugador


@dataclass
class torneo:
    """torneo con puntuacion externa y participantes (seed, jugador)."""

    puntuacion: float
    participantes: list[tuple[int, jugador]]
    nombre: str
    fecha: date

    @property
    def puntuación(self) -> float:
        """Alias compatible para el nombre original del atributo."""
        return self.puntuacion

    def ordenar_participantes(self) -> None:
        self.participantes.sort(key=lambda participante: participante[0])

    def _limite_top(self) -> int:
        jugadores = len(self.participantes)
        puntos = self.puntuacion
        top = 0
        if jugadores >= 16:
            top = 8
            if jugadores > 24 and puntos >= 800:
                top = 16
                if puntos >= 1300:
                    top = 24
                    if jugadores > 64 and puntos >= 1800:
                        top = 32
                        if puntos >= 2800:
                            top = 48
                            if jugadores > 96 and puntos >= 3500:
                                top = 64
                                if puntos >= 4200:
                                    top = 96
                                    if puntos >= 5000:
                                        top = 128
        return top

    def Top(self) -> list[tuple[int, jugador]]:
        """Devuelve los participantes que puntuan."""
        return self.participantes[:self._limite_top()]
