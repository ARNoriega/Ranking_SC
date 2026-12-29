from collections.abc import Iterable
from collections import deque
from dataclasses import dataclass, field

from .jugador import jugador
from .torneo import torneo


@dataclass
class comunidad:
    jugadores: dict[str, jugador] = field(default_factory=dict)
    torneos: deque[torneo] = field(default_factory=deque)

    def agregar_torneo(self, torneo_nuevo: torneo) -> None:
        self.torneos.append(torneo_nuevo)
        self._reconstruir_jugadores()

    def reemplazar_torneo(self, indice: int, torneo_nuevo: torneo) -> None:
        self.torneos[indice] = torneo_nuevo
        self._reconstruir_jugadores()

    def eliminar_torneo(self, indice: int) -> None:
        del self.torneos[indice]
        self._reconstruir_jugadores()

    def reemplazar_torneos(self, torneos: Iterable[torneo]) -> None:
        self.torneos = deque(torneos)
        self._reconstruir_jugadores()

    def _reconstruir_jugadores(self) -> None:
        self.jugadores.clear()
        for torneo_actual in self.torneos:
            for indice, (seed, jugador_actual) in enumerate(
                torneo_actual.participantes
            ):
                jugador_compartido = self.jugadores.setdefault(
                    jugador_actual.nick,
                    jugador_actual,
                )
                torneo_actual.participantes[indice] = (seed, jugador_compartido)
