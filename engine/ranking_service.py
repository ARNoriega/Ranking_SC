from collections.abc import Callable, Iterable
import math
import re

from commons.torneo import torneo
from data.json_repository import json_repository, json_repository_error


Ranking = list[tuple[str, float]]


class ranking_service:
    """Coordina el cálculo, validación y persistencia de rankings."""

    PREFIJO_NOMBRE = "ranking_"

    def __init__(
        self,
        repository: json_repository,
        processor: Callable[[Iterable[torneo]], Ranking],
    ) -> None:
        self.repository = repository
        self.processor = processor

    def generar_ranking(self, torneos: Iterable[torneo]) -> Ranking:
        return self.processor(torneos)

    @staticmethod
    def parsear_ranking(texto: str) -> Ranking:
        ranking = []
        jugadores = set()
        patron = re.compile(r"^\s*\d+\.\s*(.+?):\s*(-?\d+(?:\.\d+)?)\s*$")
        puesto_esperado = 1
        for numero_linea, linea in enumerate(texto.splitlines(), 1):
            if not linea.strip():
                continue
            coincidencia = patron.match(linea)
            if coincidencia is None:
                raise ValueError(
                    f"Linea {numero_linea}: usa 'puesto. jugador: puntuacion'"
                )
            puesto = int(re.match(r"^\s*(\d+)", linea).group(1))
            if puesto != puesto_esperado:
                raise ValueError(
                    f"Linea {numero_linea}: los puestos deben ser consecutivos empezando en 1"
                )
            puesto_esperado += 1
            jugador = coincidencia.group(1).strip()
            puntuacion = float(coincidencia.group(2))
            if not jugador:
                raise ValueError(
                    f"Linea {numero_linea}: el jugador no puede estar vacio"
                )
            if not math.isfinite(puntuacion):
                raise ValueError(
                    f"Linea {numero_linea}: la puntuacion no es valida"
                )
            if jugador in jugadores:
                raise ValueError(f"Linea {numero_linea}: jugador repetido")
            if ranking and puntuacion > ranking[-1][1]:
                raise ValueError(
                    f"Linea {numero_linea}: las puntuaciones deben estar ordenadas de mayor a menor"
                )
            jugadores.add(jugador)
            ranking.append((jugador, puntuacion))
        if not ranking:
            raise ValueError("El ranking no puede estar vacio")
        return ranking

    @staticmethod
    def validar_ranking(ranking: Ranking) -> None:
        if not ranking:
            raise ValueError("El ranking no puede estar vacio")
        jugadores: set[str] = set()
        puntuacion_anterior = math.inf
        for puesto, resultado in enumerate(ranking, 1):
            if not isinstance(resultado, tuple) or len(resultado) != 2:
                raise ValueError(f"El resultado {puesto} no es valido")
            jugador, puntuacion = resultado
            if not isinstance(jugador, str) or not jugador.strip():
                raise ValueError(f"El jugador del puesto {puesto} no es valido")
            if jugador in jugadores:
                raise ValueError(f"El jugador '{jugador}' esta repetido")
            try:
                puntuacion = float(puntuacion)
            except (TypeError, ValueError) as error:
                raise ValueError(f"La puntuacion del puesto {puesto} no es valida") from error
            if not math.isfinite(puntuacion):
                raise ValueError(f"La puntuacion del puesto {puesto} no es finita")
            if puntuacion > puntuacion_anterior:
                raise ValueError("Las puntuaciones deben estar ordenadas de mayor a menor")
            jugadores.add(jugador)
            puntuacion_anterior = puntuacion

    def guardar_ranking(
        self,
        ranking: Ranking,
        nombre: str = "ranking",
        *,
        sobrescribir: bool = False,
    ) -> None:
        if not isinstance(nombre, str) or not nombre.strip():
            raise ValueError("El ranking necesita un nombre")
        self.validar_ranking(ranking)
        datos = self.repository.load()
        if nombre in datos and not sobrescribir:
            raise FileExistsError(
                f"El ranking '{nombre}' ya existe. Confirma la sobrescritura para reemplazarlo."
            )
        datos[nombre] = [
            {"jugador": jugador, "puntuacion": puntuacion}
            for jugador, puntuacion in ranking
        ]
        self.repository.save(datos)

    def listar_rankings(self) -> list[str]:
        """Devuelve los nombres de los rankings guardados."""
        datos = self.repository.load()
        return sorted(
            nombre
            for nombre, contenido in datos.items()
            if nombre.startswith(self.PREFIJO_NOMBRE)
        )

    def cargar_ranking(self, nombre: str) -> Ranking:
        """Carga y valida un ranking guardado."""
        datos = self.repository.load()
        contenido = datos.get(nombre)
        if not isinstance(contenido, list):
            raise json_repository_error(
                f"El ranking '{nombre}' no existe o no tiene un formato valido."
            )

        ranking: Ranking = []
        jugadores: set[str] = set()
        for indice, resultado in enumerate(contenido, 1):
            if not isinstance(resultado, dict):
                raise json_repository_error(
                    f"El resultado {indice} del ranking '{nombre}' no es valido."
                )
            try:
                jugador = resultado["jugador"]
                puntuacion = float(resultado["puntuacion"])
            except (KeyError, TypeError, ValueError) as error:
                raise json_repository_error(
                    f"El resultado {indice} del ranking '{nombre}' esta incompleto."
                ) from error
            if (
                not isinstance(jugador, str)
                or not jugador.strip()
                or jugador in jugadores
                or not math.isfinite(puntuacion)
            ):
                raise json_repository_error(
                    f"El resultado {indice} del ranking '{nombre}' contiene datos invalidos."
                )
            jugador = jugador.strip()
            jugadores.add(jugador)
            ranking.append((jugador, puntuacion))
        try:
            self.validar_ranking(ranking)
        except ValueError as error:
            raise json_repository_error(
                f"El ranking '{nombre}' contiene datos invalidos: {error}."
            ) from error
        return ranking

    def eliminar_ranking(self, nombre: str) -> None:
        """Elimina un ranking guardado por su nombre."""
        datos = self.repository.load()
        if nombre not in datos or not nombre.startswith(self.PREFIJO_NOMBRE):
            raise ValueError(f"El ranking '{nombre}' no existe")
        del datos[nombre]
        self.repository.save(datos)

    def generar_y_guardar(
        self,
        torneos: Iterable[torneo],
        nombre: str = "ranking",
    ) -> Ranking:
        ranking = self.generar_ranking(torneos)
        self.guardar_ranking(ranking, nombre)
        return ranking
