from collections import deque
from collections.abc import Iterable, Sequence
from datetime import date
import math
from pathlib import Path

from commons.comunidad import comunidad
from commons.jugador import jugador as modelo_jugador
from commons.torneo import torneo
from data.json_repository import json_repository, json_repository_error
from engine.simulation import crear_demo_torneos


class torneo_fecha_requerida(json_repository_error):
    """Indica que un torneo guardado necesita una fecha completa."""


class torneo_duplicado(ValueError):
    """Indica que el torneo ya existe en la comunidad actual."""


class torneo_service:
    """Caso de uso de entrada y almacenamiento de torneos."""

    def __init__(self, repository: json_repository) -> None:
        self.repository = repository
        self.comunidad = comunidad()

    @property
    def torneos(self) -> deque[torneo]:
        return self.comunidad.torneos

    @staticmethod
    def crear_torneo(
        nombre: str,
        puntuacion: str,
        fecha_texto: str,
        participantes_datos: Iterable[Sequence[object]],
    ) -> torneo:
        nombre = nombre.strip()
        if not nombre:
            raise ValueError("El torneo necesita un nombre")

        try:
            puntos = float(puntuacion.strip())
        except (AttributeError, ValueError) as error:
            raise ValueError("Los puntos deben ser numericos") from error

        fecha_texto = fecha_texto.strip()
        try:
            fecha = date.fromisoformat(fecha_texto)
        except ValueError as error:
            raise ValueError("La fecha debe tener el formato AAAA-MM-DD") from error
        if fecha.isoformat() != fecha_texto:
            raise ValueError("La fecha debe tener el formato AAAA-MM-DD")

        participantes = []
        for numero, valores in enumerate(participantes_datos, 1):
            try:
                seed = int(valores[0])
                nick = str(valores[1]).strip()
                main = str(valores[2]).strip()
            except (IndexError, TypeError, ValueError) as error:
                raise ValueError(f"Participante {numero}: datos no validos") from error
            if seed < 1 or not nick or not main:
                raise ValueError(
                    f"Participante {numero}: seed, jugador y main son obligatorios"
                )
            participantes.append((seed, modelo_jugador(nick, main)))

        evento = torneo(puntos, participantes, nombre, fecha)
        torneo_service.validar_torneo(evento)
        return evento

    def guardar_en_memoria(
        self,
        torneo_nuevo: torneo,
        indice_edicion: int | None = None,
    ) -> None:
        self.validar_torneo(torneo_nuevo)
        existentes = [
            actual
            for indice, actual in enumerate(self.torneos)
            if indice != indice_edicion
        ]
        if torneo_nuevo in existentes:
            raise torneo_duplicado("Ese torneo ya esta guardado.")
        if indice_edicion is None:
            self.comunidad.agregar_torneo(torneo_nuevo)
        else:
            self.comunidad.reemplazar_torneo(indice_edicion, torneo_nuevo)

    def eliminar_de_memoria(self, indice: int) -> None:
        self.comunidad.eliminar_torneo(indice)

    def torneos_con_indices(
        self,
        anho: str | int | None = None,
    ) -> list[tuple[int, torneo]]:
        if anho in (None, "", "Todos"):
            return list(enumerate(self.torneos))
        try:
            anho_filtrado = int(anho)
        except (TypeError, ValueError) as error:
            raise ValueError("El año de filtro no es valido") from error
        return [
            (indice, actual)
            for indice, actual in enumerate(self.torneos)
            if actual.fecha.year == anho_filtrado
        ]

    def torneos_del_anho(self, anho: str | int | None = None) -> list[torneo]:
        return [actual for _, actual in self.torneos_con_indices(anho)]

    def anhos_disponibles(self) -> list[int]:
        return sorted({actual.fecha.year for actual in self.torneos})

    def cargar_demos(self) -> tuple[int, bool]:
        torneos_anteriores = list(self.torneos)
        torneos_unicos = self.quitar_duplicados(torneos_anteriores)
        demos_nuevas = [
            demo
            for demo in crear_demo_torneos()
            if demo not in torneos_unicos
        ]
        torneos_actualizados = torneos_unicos + demos_nuevas
        cambio = torneos_actualizados != torneos_anteriores
        if cambio:
            self.comunidad.reemplazar_torneos(torneos_actualizados)
        return len(demos_nuevas), cambio

    def cargar_torneos_en_memoria(self) -> None:
        self.comunidad = self.cargar_comunidad()

    @staticmethod
    def validar_torneo(torneo: torneo) -> None:
        if not torneo.nombre.strip():
            raise ValueError("El torneo necesita un nombre")
        if not math.isfinite(torneo.puntuacion) or torneo.puntuacion < 0:
            raise ValueError("La puntuacion del torneo no es valida")
        if type(torneo.fecha) is not date:
            raise ValueError("El torneo necesita una fecha valida")
        if not torneo.participantes:
            raise ValueError("El torneo necesita al menos un participante")

        seeds: set[int] = set()
        nicks: set[str] = set()
        for participante in torneo.participantes:
            seed, jugador_actual = participante
            if seed < 1 or not isinstance(jugador_actual, modelo_jugador):
                raise ValueError("El torneo contiene un participante invalido")
            nick = jugador_actual.nick
            main = jugador_actual.main
            if (
                not isinstance(nick, str)
                or not nick.strip()
                or not isinstance(main, str)
                or (main and not main.strip())
            ):
                raise ValueError("El torneo contiene un participante invalido")
            nick = nick.strip()
            if seed in seeds or nick in nicks:
                raise ValueError("El torneo contiene seeds o jugadores repetidos")
            seeds.add(seed)
            nicks.add(nick)

    def guardar_torneos(
        self,
        torneos: Iterable[torneo] | comunidad | None = None,
    ) -> None:
        if torneos is None:
            comunidad_actual = self.comunidad
        elif isinstance(torneos, comunidad):
            comunidad_actual = torneos
        else:
            comunidad_actual = comunidad()
            comunidad_actual.reemplazar_torneos(torneos)

        lista_torneos = list(comunidad_actual.torneos)
        for torneo_actual in lista_torneos:
            self.validar_torneo(torneo_actual)
        datos = self.repository.load()
        self._validar_torneos_guardados(datos.get("torneos", []))
        datos["torneos"] = [
            {
                "nombre": torneo_actual.nombre,
                "fecha": torneo_actual.fecha.isoformat(),
                "puntuacion": torneo_actual.puntuacion,
                "participantes": [
                    {
                        "seed": participante[0],
                        "jugador": participante[1].nick.strip(),
                        "main": participante[1].main.strip()
                        or participante[1].nick.strip(),
                    }
                    for participante in torneo_actual.participantes
                ],
            }
            for torneo_actual in lista_torneos
        ]
        self.repository.save(datos)

    @staticmethod
    def quitar_duplicados(torneos: Iterable[torneo]) -> list[torneo]:
        """Conserva la primera aparición de cada torneo idéntico."""
        resultado: list[torneo] = []
        vistos: set[tuple[float, date, str, tuple[tuple[int, str, str], ...]]] = set()
        for torneo_actual in torneos:
            clave = (
                torneo_actual.puntuacion,
                torneo_actual.fecha,
                torneo_actual.nombre,
                tuple(
                    (seed, jugador_actual.nick.strip(), jugador_actual.main.strip())
                    for seed, jugador_actual in torneo_actual.participantes
                ),
            )
            if clave in vistos:
                continue
            vistos.add(clave)
            resultado.append(torneo_actual)
        return resultado

    @staticmethod
    def _validar_torneos_guardados(datos_torneos: object) -> None:
        if not isinstance(datos_torneos, list):
            raise json_repository_error(
                "Los datos guardados no son validos: 'torneos' debe ser una lista."
            )
        for indice, datos_torneo in enumerate(datos_torneos, 1):
            if not isinstance(datos_torneo, dict):
                raise json_repository_error(
                    f"Los datos del torneo {indice} no son validos: debe ser un objeto."
                )
            if "fecha" not in datos_torneo:
                if "anho" in datos_torneo:
                    raise torneo_fecha_requerida(
                        f"El torneo {indice} solo tiene un año guardado. "
                        "Se requiere una fecha completa (AAAA-MM-DD); "
                        "los datos existentes no se han modificado."
                    )
                raise json_repository_error(
                    f"El torneo {indice} no tiene una fecha completa."
                )

    def cargar_comunidad(self) -> comunidad:
        """Carga torneos y reconstruye los jugadores compartidos de la comunidad."""
        datos = self.repository.load()
        datos_torneos = datos.get("torneos", [])
        self._validar_torneos_guardados(datos_torneos)

        comunidad_actual = comunidad()
        for indice, datos_torneo in enumerate(datos_torneos, 1):
            try:
                puntuacion = float(datos_torneo["puntuacion"])
                fecha_texto = datos_torneo["fecha"]
                if not isinstance(fecha_texto, str):
                    raise ValueError("La fecha debe ser texto")
                fecha = date.fromisoformat(fecha_texto)
                if fecha.isoformat() != fecha_texto:
                    raise ValueError("La fecha debe usar el formato AAAA-MM-DD")
            except (KeyError, TypeError, ValueError) as error:
                raise json_repository_error(
                    f"El torneo {indice} no tiene una puntuacion o fecha validas."
                ) from error
            if not math.isfinite(puntuacion):
                raise json_repository_error(
                    f"El torneo {indice} contiene una puntuacion o fecha invalidas."
                )

            datos_participantes = datos_torneo.get("participantes")
            if not isinstance(datos_participantes, list):
                raise json_repository_error(
                    f"El torneo {indice} no tiene una lista de participantes valida."
                )

            participantes = []
            seeds: set[int] = set()
            nicks: set[str] = set()
            for numero, datos_participante in enumerate(datos_participantes, 1):
                if not isinstance(datos_participante, dict):
                    raise json_repository_error(
                        f"El participante {numero} del torneo {indice} no es valido."
                    )
                try:
                    seed = int(datos_participante["seed"])
                    nick = str(datos_participante["jugador"]).strip()
                    main = str(datos_participante.get("main", nick)).strip()
                except (KeyError, TypeError, ValueError) as error:
                    raise json_repository_error(
                        f"El participante {numero} del torneo {indice} esta incompleto."
                    ) from error
                if (
                    seed < 1
                    or not nick
                    or not main
                    or seed in seeds
                    or nick in nicks
                ):
                    raise json_repository_error(
                        f"El participante {numero} del torneo {indice} tiene un seed o jugador invalido."
                    )
                seeds.add(seed)
                nicks.add(nick)
                participantes.append((seed, modelo_jugador(nick, main)))

            comunidad_actual.agregar_torneo(
                torneo(
                    puntuacion,
                    participantes,
                    str(datos_torneo.get("nombre", "")).strip(),
                    fecha,
                )
            )
        return comunidad_actual

    def cargar_torneos(self) -> list[torneo]:
        """Carga los torneos guardados como una lista convencional."""
        return list(self.cargar_comunidad().torneos)

    def apartar_archivo_corrupto(self) -> Path | None:
        """Aparta el archivo de datos dañado para permitir continuar usando la app."""
        return self.repository.apartar_archivo_corrupto()

    def eliminar_torneo(self, indice: int) -> list[torneo]:
        """Elimina un torneo por indice, lo guarda y devuelve la lista resultante."""
        comunidad_actual = self.cargar_comunidad()
        if not 0 <= indice < len(comunidad_actual.torneos):
            raise IndexError("Indice de torneo no valido")
        comunidad_actual.eliminar_torneo(indice)
        self.guardar_torneos(comunidad_actual)
        return list(comunidad_actual.torneos)
