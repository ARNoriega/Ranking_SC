import tkinter as tk
from collections.abc import Callable
from collections import deque
from datetime import date
import math
from pathlib import Path
import re
import struct
import unicodedata
import zlib
from tkinter import messagebox

try:
    from PIL import Image
except ImportError:
    Image = None

from commons.torneo import torneo as modelo_torneo
from engine.errors import json_repository_error
from engine.torneo_service import torneo_duplicado, torneo_service


class torneo_controller:
    """Coordina las operaciones y el formulario de gestión de torneos."""

    def __init__(
        self,
        root: tk.Tk,
        service: torneo_service,
        *,
        mostrar_ventana: Callable[[str], None],
        cerrar_ventana: Callable[[str], None],
        cancelar_edicion: Callable[[], None],
        calcular_ranking: Callable[[], None],
        establecer_estado: Callable[[str], None],
    ) -> None:
        self.root = root
        self.service = service
        self._mostrar_ventana = mostrar_ventana
        self.cerrar_ventana = cerrar_ventana
        self._cancelar_edicion = cancelar_edicion
        self._calcular_ranking = calcular_ranking
        self._establecer_estado = establecer_estado
        self.indice_edicion: int | None = None
        self.indices_visibles: list[int] = []
        self.fecha_actual = date.today()
        self._orden_participantes: tuple[str, bool] = ("seed", False)
        self._mains_por_jugador: dict[str, str] = {}
        self._referencias_imagenes_participantes: dict[str, tk.PhotoImage] = {}
        self._referencias_imagenes_sugerencias: list[tk.PhotoImage] = []
        self._rutas_iconos = self.indexar_iconos()
        self._personajes_iconos = sorted(
            self.nombres_personajes_iconos(),
            key=str.casefold,
        )

    @property
    def torneos(self) -> deque[modelo_torneo]:
        return self.service.torneos

    def enfocar_formulario(self) -> None:
        self._mostrar_ventana("torneos")
        self.nombre.focus_set()

    def cancelar_edicion(self) -> None:
        self._cancelar_edicion()

    def anadir_participante_desde_formulario(self, _event=None) -> str:
        try:
            seed = int(self.seed_participante.get().strip())
        except ValueError:
            messagebox.showerror(
                "Participante no valido",
                "La seed debe ser un numero entero",
                parent=self.root,
            )
            return "break"
        jugador = self.jugador_participante.get().strip()
        main = self.main_participante.get().strip()
        semillas = {
            int(self.lista_participantes.item(item, "values")[0])
            for item in self.lista_participantes.get_children()
        }
        jugadores = {
            self.lista_participantes.item(item, "values")[1]
            for item in self.lista_participantes.get_children()
        }
        if seed < 1 or not jugador or not main:
            messagebox.showerror(
                "Participante no valido",
                "Indica una seed, un jugador y su Main",
                parent=self.root,
            )
        elif seed in semillas or jugador in jugadores:
            messagebox.showerror(
                "Participante repetido",
                "La seed o el jugador ya están en la lista",
                parent=self.root,
            )
        else:
            imagen = self.obtener_icono_previsualizacion(main)
            item = self.lista_participantes.insert(
                "",
                tk.END,
                image=imagen,
                values=(seed, jugador, main),
            )
            if imagen is not None:
                self._referencias_imagenes_participantes[item] = imagen
            self.ordenar_participantes("seed", alternar=False)
            self.seed_participante.delete(0, tk.END)
            self.jugador_participante.delete(0, tk.END)
            self.main_participante.delete(0, tk.END)
            self.seed_participante.focus_set()
        return "break"

    def eliminar_participantes_formulario(self) -> None:
        for item in self.lista_participantes.selection():
            self.lista_participantes.delete(item)
            self._referencias_imagenes_participantes.pop(item, None)

    def ordenar_participantes(self, columna: str, alternar: bool = True) -> None:
        columna_actual, descendente = self._orden_participantes
        if alternar:
            descendente = not descendente if columna == columna_actual else False
        else:
            descendente = False
        elementos = list(self.lista_participantes.get_children())
        if columna == "seed":
            elementos.sort(
                key=lambda item: int(self.lista_participantes.item(item, "values")[0]),
                reverse=descendente,
            )
        else:
            elementos.sort(
                key=lambda item: self.lista_participantes.item(item, "values")[1].casefold(),
                reverse=descendente,
            )
        for posicion, item in enumerate(elementos):
            self.lista_participantes.move(item, "", posicion)
        self._orden_participantes = (columna, descendente)
        simbolo_seed = (
            " ▼" if columna == "seed" and descendente else " ▲" if columna == "seed" else ""
        )
        simbolo_jugador = (
            " ▼"
            if columna == "jugador" and descendente
            else " ▲"
            if columna == "jugador"
            else ""
        )
        self.lista_participantes.heading("seed", text=f"Seed{simbolo_seed}")
        self.lista_participantes.heading("jugador", text=f"Jugador{simbolo_jugador}")

    @staticmethod
    def normalizar_nombre_icono(nombre: str) -> str:
        normalizado = unicodedata.normalize("NFKD", nombre)
        sin_acentos = "".join(
            caracter for caracter in normalizado if not unicodedata.combining(caracter)
        )
        return "".join(
            caracter.lower() for caracter in sin_acentos if caracter.isalnum()
        )

    @staticmethod
    def normalizar_busqueda_personaje(nombre: str) -> str:
        normalizado = unicodedata.normalize("NFKD", nombre)
        sin_acentos = "".join(
            caracter for caracter in normalizado if not unicodedata.combining(caracter)
        )
        return sin_acentos.casefold()

    def indexar_iconos(self) -> dict[str, Path]:
        carpeta = (
            Path(__file__).resolve().parents[2]
            / "resources"
            / "character_icons"
        )
        if not carpeta.is_dir():
            return {}
        rutas = {}
        for ruta in carpeta.glob("*.png"):
            nombre = ruta.stem.removesuffix("HeadSSBUWebsite").removesuffix("HeadSSBU")
            clave = self.normalizar_nombre_icono(nombre)
            rutas[clave] = ruta
        return rutas

    def nombres_personajes_iconos(self) -> list[str]:
        nombres = []
        for ruta in self._rutas_iconos.values():
            nombre = ruta.stem.removesuffix("HeadSSBUWebsite").removesuffix("HeadSSBU")
            nombre = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", nombre)
            nombres.append(nombre.replace("&", " & "))
        nombres = [
            {
                "kingkrool": "King K. Rool",
                "rob": "R.O.B.",
                "drmario": "Dr. Mario",
            }.get(self.normalizar_nombre_icono(nombre), nombre)
            for nombre in nombres
        ]
        return nombres

    def obtener_icono(self, jugador: str) -> tk.PhotoImage | None:
        clave = self.normalizar_nombre_icono(jugador)
        ruta = self._rutas_iconos.get(clave)
        if ruta is None:
            return None
        try:
            imagen = tk.PhotoImage(file=str(ruta))
            factor = max(imagen.width() // 36, 1)
            if factor > 1:
                imagen = imagen.subsample(factor, factor)
        except tk.TclError:
            return None
        return imagen

    def obtener_icono_previsualizacion(self, personaje: str) -> tk.PhotoImage | None:
        clave = self.normalizar_nombre_icono(personaje)
        ruta = self._rutas_iconos.get(clave)
        if ruta is None:
            return None

        try:
            imagen = tk.PhotoImage(file=str(ruta))
            limites = self.calcular_limites_icono(ruta)
            if limites is not None:
                imagen = self.recortar_imagen(imagen, limites)
            factor = max(
                math.ceil(imagen.width() / 24),
                math.ceil(imagen.height() / 24),
                1,
            )
            if factor > 1:
                imagen = imagen.subsample(factor, factor)
        except tk.TclError:
            return None
        return imagen

    @staticmethod
    def calcular_limites_icono(ruta: Path) -> tuple[int, int, int, int] | None:
        if Image is not None:
            try:
                with Image.open(ruta) as imagen:
                    limites = imagen.getbbox()
                return limites
            except OSError:
                return None
        try:
            datos = ruta.read_bytes()
            posicion = 8
            comprimido = bytearray()
            ancho = alto = tipo_color = profundidad = None

            while posicion < len(datos):
                longitud = struct.unpack(">I", datos[posicion : posicion + 4])[0]
                tipo = datos[posicion + 4 : posicion + 8]
                contenido = datos[posicion + 8 : posicion + 8 + longitud]
                posicion += longitud + 12

                if tipo == b"IHDR":
                    ancho, alto, profundidad, tipo_color = struct.unpack(
                        ">IIBB", contenido[:10]
                    )
                elif tipo == b"IDAT":
                    comprimido.extend(contenido)
                elif tipo == b"IEND":
                    break
            if (ancho, alto, profundidad, tipo_color) != (ancho, alto, 8, 6):
                return None
            bytes_por_pixel = 4
            fila = ancho * bytes_por_pixel
            datos_filtrados = zlib.decompress(comprimido)
            paso_fila = fila + 1
            if all(datos_filtrados[y * paso_fila] == 0 for y in range(alto)):
                pixeles = memoryview(datos_filtrados)
                izquierda, arriba = ancho, alto
                derecha = abajo = 0
                for y in range(alto):
                    inicio = y * paso_fila + 1
                    for x in range(ancho):
                        if pixeles[inicio + x * 4 + 3]:
                            izquierda = min(izquierda, x)
                            arriba = min(arriba, y)
                            derecha = max(derecha, x + 1)
                            abajo = max(abajo, y + 1)
                return None if derecha == 0 else (izquierda, arriba, derecha, abajo)
            imagen = bytearray(alto * fila)
            anterior = bytearray(fila)
            posicion = 0
            for y in range(alto):
                filtro = datos_filtrados[posicion]
                posicion += 1
                actual = bytearray(datos_filtrados[posicion : posicion + fila])
                posicion += fila
                for x in range(fila):
                    izquierda = actual[x - bytes_por_pixel] if x >= bytes_por_pixel else 0
                    arriba = anterior[x]
                    diagonal = (
                        anterior[x - bytes_por_pixel] if x >= bytes_por_pixel else 0
                    )
                    if filtro == 1:
                        actual[x] = (actual[x] + izquierda) & 255
                    elif filtro == 2:
                        actual[x] = (actual[x] + arriba) & 255
                    elif filtro == 3:
                        actual[x] = (actual[x] + ((izquierda + arriba) // 2)) & 255
                    elif filtro == 4:
                        estimacion = izquierda + arriba - diagonal
                        distancia_izquierda = abs(estimacion - izquierda)
                        distancia_arriba = abs(estimacion - arriba)
                        distancia_diagonal = abs(estimacion - diagonal)
                        predictor = (
                            izquierda
                            if distancia_izquierda <= distancia_arriba
                            and distancia_izquierda <= distancia_diagonal
                            else arriba
                            if distancia_arriba <= distancia_diagonal
                            else diagonal
                        )
                        actual[x] = (actual[x] + predictor) & 255
                inicio = y * fila
                imagen[inicio : inicio + fila] = actual
                anterior = actual
            pixeles = memoryview(imagen)
            izquierda, arriba = ancho, alto
            derecha = abajo = 0
            for y in range(alto):
                for x in range(ancho):
                    if pixeles[y * fila + x * 4 + 3]:
                        izquierda = min(izquierda, x)
                        arriba = min(arriba, y)
                        derecha = max(derecha, x + 1)
                        abajo = max(abajo, y + 1)
            return None if derecha == 0 else (izquierda, arriba, derecha, abajo)
        except (OSError, struct.error, ValueError, zlib.error):
            return None

    @staticmethod
    def recortar_imagen(
        imagen: tk.PhotoImage, limites: tuple[int, int, int, int]
    ) -> tk.PhotoImage:
        izquierda, arriba, derecha, abajo = limites
        recortada = tk.PhotoImage(width=derecha - izquierda, height=abajo - arriba)
        recortada.tk.call(
            recortada,
            "copy",
            imagen,
            "-from",
            izquierda,
            arriba,
            derecha,
            abajo,
            "-to",
            0,
            0,
        )
        return recortada

    def actualizar_sugerencias_main(self, _event=None) -> None:
        consulta = self.main_participante.get().strip()
        self.sugerencias_main.delete(*self.sugerencias_main.get_children())
        self._referencias_imagenes_sugerencias.clear()
        if not consulta:
            self._sugerencias_frame.grid_remove()
            return
        consulta_normalizada = self.normalizar_busqueda_personaje(consulta)
        coincidencias = [
            nombre
            for nombre in self._personajes_iconos
            if consulta_normalizada in self.normalizar_busqueda_personaje(nombre)
        ]
        if not coincidencias:
            self._sugerencias_frame.grid_remove()
            return
        for nombre in coincidencias:
            imagen = self.obtener_icono_previsualizacion(nombre)
            self.sugerencias_main.insert(
                "",
                tk.END,
                text="",
                image=imagen,
                values=(nombre,),
            )
            if imagen is not None:
                self._referencias_imagenes_sugerencias.append(imagen)
        self.sugerencias_main.configure(height=min(len(coincidencias), 5))
        self._sugerencias_frame.grid()

    def seleccionar_sugerencia_main(self, _event=None) -> None:
        seleccion = self.sugerencias_main.selection()
        if not seleccion:
            return
        nombre = self.sugerencias_main.item(seleccion[0], "values")[0]
        self.main_participante.delete(0, tk.END)
        self.main_participante.insert(0, nombre)
        self._sugerencias_frame.grid_remove()
        self.main_participante.focus_set()

    def actualizar_mains(self) -> None:
        self._mains_por_jugador = {}
        for torneo_actual in self.torneos:
            for participante in torneo_actual.participantes:
                jugador_actual = participante[1]
                nick = jugador_actual.nick.strip()
                main = jugador_actual.main.strip() or nick
                self._mains_por_jugador.setdefault(nick, main)

    def main_de_jugador(self, jugador: str) -> str:
        return self._mains_por_jugador.get(jugador, jugador)

    def leer_torneo(self) -> modelo_torneo:
        participantes = (
            self.lista_participantes.item(item, "values")
            for item in self.lista_participantes.get_children()
        )
        return self.service.crear_torneo(
            self.nombre.get(),
            self.puntos.get(),
            self.fecha.get(),
            participantes,
        )

    def actualizar_lista_torneos(self) -> None:
        self.lista_torneos.delete(0, tk.END)
        anhos = self.service.anhos_disponibles()
        valores_filtro = ["Todos"] + [str(anho) for anho in anhos]
        filtro_actual = self.filtro_anho.get()
        self.filtro_anho["values"] = valores_filtro
        self.filtro_anho.set(filtro_actual if filtro_actual in valores_filtro else "Todos")
        torneos_visibles = self.service.torneos_con_indices(self.filtro_anho.get())
        self.indices_visibles = [indice for indice, _ in torneos_visibles]
        for _, torneo_actual in torneos_visibles:
            self.lista_torneos.insert(
                tk.END,
                f"{torneo_actual.nombre} ({torneo_actual.fecha.isoformat()}) - "
                f"{torneo_actual.puntuacion:g} puntos - "
                f"{len(torneo_actual.participantes)} jugadores",
            )

    def anadir_torneo(self) -> None:
        try:
            nuevo_torneo = self.leer_torneo()
            self.service.guardar_en_memoria(nuevo_torneo, self.indice_edicion)
        except torneo_duplicado as error:
            messagebox.showwarning(
                "Torneo duplicado",
                str(error),
                parent=self.root,
            )
            return
        except ValueError as error:
            messagebox.showerror("Datos no validos", str(error), parent=self.root)
            return
        if self.indice_edicion is None:
            estado = "Torneo añadido"
        else:
            estado = "Torneo actualizado"
        self.actualizar_lista_torneos()
        self.actualizar_mains()
        self._cancelar_edicion()
        self._establecer_estado(f"{estado} · cambios sin guardar")

    def cargar_demo(self) -> None:
        """Añade las demos que todavía no existen y elimina duplicados exactos."""
        _, cambio = self.service.cargar_demos()
        if not cambio:
            messagebox.showinfo(
                "Demo ya cargada",
                "Los torneos demo ya están cargados.",
                parent=self.root,
            )
            return
        self.actualizar_lista_torneos()
        self.actualizar_mains()
        self._calcular_ranking()
        self._establecer_estado("Demos cargadas · cambios sin guardar")

    def editar_torneo(self) -> None:
        seleccion = self.lista_torneos.curselection()
        if not seleccion:
            messagebox.showwarning("Sin seleccion", "Selecciona un torneo para editarlo")
            return
        if len(seleccion) > 1:
            messagebox.showwarning(
                "Seleccion multiple",
                "Selecciona un solo torneo para editarlo",
                parent=self.root,
            )
            return
        self.indice_edicion = self.indices_visibles[seleccion[0]]
        torneo_actual = self.torneos[self.indice_edicion]
        self.nombre.delete(0, tk.END)
        self.nombre.insert(0, torneo_actual.nombre)
        self.puntos.delete(0, tk.END)
        self.puntos.insert(0, str(torneo_actual.puntuacion))
        self.fecha.delete(0, tk.END)
        self.fecha.insert(0, torneo_actual.fecha.isoformat())
        self.lista_participantes.delete(*self.lista_participantes.get_children())
        self._referencias_imagenes_participantes.clear()
        for participante in torneo_actual.participantes:
            seed, jugador_actual = participante
            nick = jugador_actual.nick.strip()
            main = jugador_actual.main.strip() or nick
            imagen = self.obtener_icono_previsualizacion(main)
            item = self.lista_participantes.insert(
                "",
                tk.END,
                image=imagen,
                values=(seed, nick, main),
            )
            if imagen is not None:
                self._referencias_imagenes_participantes[item] = imagen
        self.ordenar_participantes("seed", alternar=False)
        self.boton_torneo.configure(text="Actualizar torneo")

    def eliminar_torneo(self) -> None:
        seleccion = self.lista_torneos.curselection()
        if not seleccion:
            messagebox.showwarning("Sin seleccion", "Selecciona un torneo para eliminarlo")
            return
        cantidad = len(seleccion)
        confirmacion = messagebox.askyesno(
            "Confirmar eliminacion",
            f"¿Quieres eliminar {cantidad} torneo(s) seleccionado(s)?",
        )
        if not confirmacion:
            return
        indices = sorted(
            (self.indices_visibles[indice] for indice in seleccion),
            reverse=True,
        )
        for indice in indices:
            self.service.eliminar_de_memoria(indice)
        self.actualizar_lista_torneos()
        self._cancelar_edicion()
        self._establecer_estado("Torneos eliminados · cambios sin guardar")

    def guardar_torneos(self) -> None:
        try:
            self.service.guardar_torneos()
        except (json_repository_error, ValueError) as error:
            messagebox.showerror(
                "No se pudieron guardar los torneos",
                str(error),
                parent=self.root,
            )
            return
        self._establecer_estado("Torneos guardados")
        messagebox.showinfo(
            "Torneos guardados",
            f"Se guardaron {len(self.torneos)} torneos.",
            parent=self.root,
        )

    def cargar_torneos(self) -> None:
        if self.torneos and not messagebox.askyesno(
            "Cargar torneos",
            "Cargar los torneos guardados reemplazará los cambios actuales. "
            "¿Quieres continuar?",
            parent=self.root,
        ):
            return
        try:
            self.service.cargar_torneos_en_memoria()
        except json_repository_error as error:
            messagebox.showerror(
                "No se pudieron cargar los torneos",
                str(error),
                parent=self.root,
            )
            return
        self.limpiar_formulario_torneo()
        self.actualizar_lista_torneos()
        self.actualizar_mains()
        self._establecer_estado(f"Torneos cargados · {len(self.torneos)}")

    def limpiar_formulario_torneo(self) -> None:
        self.indice_edicion = None
        self.boton_torneo.configure(text="Añadir torneo")
        self.nombre.delete(0, tk.END)
        self.puntos.delete(0, tk.END)
        self.fecha.delete(0, tk.END)
        self.fecha.insert(0, self.fecha_actual.isoformat())
        self.lista_participantes.delete(*self.lista_participantes.get_children())
        self._referencias_imagenes_participantes.clear()
        self.seed_participante.delete(0, tk.END)
        self.jugador_participante.delete(0, tk.END)
        self.main_participante.delete(0, tk.END)

    def torneos_del_anho(self) -> list[modelo_torneo]:
        return self.service.torneos_del_anho(self.filtro_anho.get())

    def liberar_recursos(self) -> None:
        self._referencias_imagenes_participantes.clear()
        self._referencias_imagenes_sugerencias.clear()
        self._rutas_iconos.clear()
        self._personajes_iconos.clear()
        self._mains_por_jugador.clear()

    @property
    def mains_por_jugador(self) -> dict[str, str]:
        return self._mains_por_jugador
