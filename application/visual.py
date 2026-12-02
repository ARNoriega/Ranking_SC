import tkinter as tk
from datetime import date
import math
from pathlib import Path
import re
import struct
import unicodedata
import zlib
from tkinter import messagebox, ttk

try:
    from PIL import Image
except ImportError:
    Image = None

from application.processing_gateway import TopAcumulativoProcessor
from application.ranking_service import RankingService
from application.torneo_service import TorneoService
from database.json_repository import JsonRepository, JsonRepositoryError
from processing.ranking_engine import Torneo
from simulation.runner import crear_demo_torneos


class RankingApp:
    """Prototipo visual minimo para introducir torneos y calcular el ranking."""

    def __init__(
        self,
        root: tk.Tk,
        service: RankingService,
        torneo_service: TorneoService,
    ) -> None:
        self.root = root
        self.service = service
        self.torneo_service = torneo_service
        try:
            self.torneos = torneo_service.cargar_torneos()
        except JsonRepositoryError as error:
            self.torneos = []
            try:
                respaldo = torneo_service.apartar_archivo_corrupto()
            except JsonRepositoryError as reparacion_error:
                messagebox.showerror(
                    "No se pudieron cargar los datos",
                    f"{error}\n\n{reparacion_error}",
                    parent=root,
                )
            else:
                messagebox.showerror(
                    "Datos dañados recuperados",
                    f"{error}\n\nSe ha apartado una copia de respaldo en:\n{respaldo}\n\n"
                    "La aplicación continuará con un archivo de datos nuevo.",
                    parent=root,
                )
        self.indice_edicion: int | None = None
        self.indices_visibles: list[int] = []
        self.ranking_actual: list[tuple[str, float]] = []
        self.nombre_ranking_actual: str | None = None
        self.editando_ranking = False
        self._orden_participantes: tuple[str, bool] = ("seed", False)
        self._mains_por_jugador: dict[str, str] = {}
        self._iconos: dict[str, tk.PhotoImage] = {}
        self._iconos_previsualizacion: dict[str, tk.PhotoImage] = {}
        self._limites_iconos: dict[str, tuple[int, int, int, int] | None] = {}
        self._rutas_iconos = self.indexar_iconos()
        self._personajes_iconos = sorted(
            self.nombres_personajes_iconos(),
            key=str.casefold,
        )
        self.precargar_iconos_previsualizacion()
        self.crear_interfaz()
        self.actualizar_lista_torneos()
        self.actualizar_lista_rankings()
        self.actualizar_mains()

    def crear_interfaz(self) -> None:
        self.root.title("TOer | Top Acumulativo")
        self.crear_menu()
        ancho_pantalla = self.root.winfo_screenwidth()
        alto_pantalla = self.root.winfo_screenheight()
        ancho = max(760, min(1180, int(ancho_pantalla * 0.9)))
        alto = max(620, min(820, int(alto_pantalla * 0.88)))
        self.root.geometry(f"{ancho}x{alto}")
        self.root.minsize(720, 560)
        self.root.resizable(True, True)

        self.configurar_estilos()
        contenedor = ttk.Frame(self.root, padding=(24, 20))
        contenedor.pack(fill="both", expand=True)
        contenedor.columnconfigure(0, weight=1)
        contenedor.rowconfigure(1, weight=1)

        cabecera = ttk.Frame(contenedor, style="Header.TFrame", padding=(22, 18))
        cabecera.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        cabecera.columnconfigure(0, weight=1)
        ttk.Label(cabecera, text="TOer", style="HeaderTitle.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(
            cabecera,
            text="Gestiona torneos, calcula resultados y conserva tu historial",
            style="HeaderSubtitle.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.estado = ttk.Label(cabecera, text="Listo para empezar", style="Status.TLabel")
        self.estado.grid(row=0, column=1, rowspan=2, sticky="e")

        pestañas = ttk.Notebook(contenedor)
        pestañas.grid(row=1, column=0, sticky="nsew")
        torneos_tab = ttk.Frame(pestañas, padding=18)
        ranking_tab = ttk.Frame(pestañas, padding=18)
        guardados_tab = ttk.Frame(pestañas, padding=18)
        pestañas.add(torneos_tab, text="  Torneos  ")
        pestañas.add(ranking_tab, text="  Ranking  ")
        pestañas.add(guardados_tab, text="  Guardados  ")
        for pestaña in (torneos_tab, ranking_tab, guardados_tab):
            pestaña.columnconfigure(0, weight=1)
            pestaña.rowconfigure(1, weight=1)

        torneos_tab.columnconfigure(0, weight=1)
        torneos_tab.columnconfigure(1, weight=0)
        torneos_tab.rowconfigure(0, weight=1)
        torneos_canvas = tk.Canvas(
            torneos_tab, highlightthickness=0, borderwidth=0, background="#f4f7fb"
        )
        torneos_canvas.grid(row=0, column=0, sticky="nsew")
        torneos_tab_scroll = ttk.Scrollbar(
            torneos_tab, orient="vertical", command=torneos_canvas.yview
        )
        torneos_tab_scroll.grid(row=0, column=1, sticky="ns")
        torneos_canvas.configure(yscrollcommand=torneos_tab_scroll.set)
        torneos_contenido = ttk.Frame(torneos_canvas)
        torneos_canvas_window = torneos_canvas.create_window(
            (0, 0), window=torneos_contenido, anchor="nw"
        )
        torneos_contenido.bind(
            "<Configure>",
            lambda _event: torneos_canvas.configure(
                scrollregion=torneos_canvas.bbox("all")
            ),
        )
        torneos_canvas.bind(
            "<Configure>",
            lambda event: torneos_canvas.itemconfigure(
                torneos_canvas_window, width=event.width
            ),
        )
        torneos_contenido.columnconfigure(0, weight=1)
        crear_torneo = ttk.Frame(torneos_contenido)
        visualizacion = ttk.Frame(torneos_contenido)
        crear_torneo.columnconfigure(0, weight=1)
        visualizacion.columnconfigure(0, weight=1)
        visualizacion.rowconfigure(1, weight=1)
        crear_torneo.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        visualizacion.grid(row=1, column=0, sticky="ew")

        ttk.Label(
            crear_torneo, text="Crear torneo", style="SectionTitle.TLabel"
        ).grid(row=0, column=0, sticky="w", pady=(0, 5))
        formulario = ttk.LabelFrame(crear_torneo, text="  Datos del torneo  ", padding=10)
        formulario.grid(row=1, column=0, sticky="nsew", pady=(0, 5))
        formulario.columnconfigure(1, weight=1)
        formulario.columnconfigure(2, weight=1)
        formulario.rowconfigure(4, weight=1)
        ttk.Label(formulario, text="Nombre").grid(row=0, column=0, sticky="w", padx=(0, 10), pady=3)
        self.nombre = ttk.Entry(formulario)
        self.nombre.grid(row=0, column=1, sticky="ew", pady=3)
        ttk.Label(formulario, text="Puntos").grid(row=1, column=0, sticky="w", padx=(0, 10), pady=3)
        self.puntos = ttk.Entry(formulario)
        self.puntos.grid(row=1, column=1, sticky="ew", pady=3)
        ttk.Label(formulario, text="Año").grid(row=2, column=0, sticky="w", padx=(0, 10), pady=3)
        self.anho = ttk.Entry(formulario)
        self.anho.insert(0, str(date.today().year))
        self.anho.grid(row=2, column=1, sticky="ew", pady=3)
        entrada_participantes = ttk.LabelFrame(
            formulario, text="  Añadir jugador  ", padding=8
        )
        entrada_participantes.grid(
            row=3, column=0, columnspan=2, sticky="ew", pady=(6, 0)
        )
        entrada_participantes.columnconfigure(1, weight=1)
        entrada_participantes.columnconfigure(2, weight=1)
        ttk.Label(entrada_participantes, text="Seed").grid(
            row=0, column=0, sticky="w", padx=(0, 8)
        )
        self.seed_participante = ttk.Entry(entrada_participantes, width=8)
        self.seed_participante.grid(row=1, column=0, sticky="ew", padx=(0, 8), pady=(2, 0))
        ttk.Label(entrada_participantes, text="Jugador").grid(row=0, column=1, sticky="w")
        self.jugador_participante = ttk.Entry(entrada_participantes)
        self.jugador_participante.grid(row=1, column=1, sticky="ew", pady=(2, 0))
        ttk.Label(entrada_participantes, text="Main").grid(
            row=0, column=2, sticky="w", padx=(8, 0)
        )
        self.main_participante = ttk.Entry(entrada_participantes, width=18)
        self.main_participante.grid(row=1, column=2, sticky="ew", padx=(8, 0), pady=(2, 0))
        self.main_participante.bind("<KeyRelease>", self.actualizar_sugerencias_main)
        self.jugador_participante.bind("<Return>", self.anadir_participante_desde_formulario)
        self.main_participante.bind("<Return>", self.anadir_participante_desde_formulario)
        self.seed_participante.bind("<Return>", lambda _event: self.jugador_participante.focus_set())
        ttk.Button(
            entrada_participantes, text="Añadir", style="Compact.TButton",
            command=self.anadir_participante_desde_formulario
        ).grid(row=1, column=3, padx=(8, 0), pady=(2, 0))
        sugerencias_frame = ttk.Frame(entrada_participantes)
        sugerencias_frame.grid(
            row=2, column=2, columnspan=2, sticky="ew", padx=(8, 0)
        )
        sugerencias_frame.columnconfigure(0, weight=1)
        sugerencias_frame.rowconfigure(0, weight=1)
        self.sugerencias_main = ttk.Treeview(
            sugerencias_frame,
            columns=("nombre",),
            show="tree headings",
            height=5,
            selectmode="browse",
            style="Preview.Treeview",
        )
        self.sugerencias_main.heading("nombre", text="Personaje")
        self.sugerencias_main.column("#0", width=24, anchor="w", stretch=False)
        self.sugerencias_main.column("nombre", width=180)
        self.sugerencias_main.grid(row=0, column=0, sticky="nsew")
        sugerencias_scroll = ttk.Scrollbar(
            sugerencias_frame,
            orient="vertical",
            command=self.sugerencias_main.yview,
        )
        sugerencias_scroll.grid(row=0, column=1, sticky="ns")
        self.sugerencias_main.configure(yscrollcommand=sugerencias_scroll.set)
        self.sugerencias_main.configure(padding=0)
        sugerencias_frame.grid_remove()
        self._sugerencias_frame = sugerencias_frame
        self.sugerencias_main.bind("<<TreeviewSelect>>", self.seleccionar_sugerencia_main)
        ttk.Label(
            entrada_participantes,
            text="Pulsa Enter para añadir rápidamente",
            style="Hint.TLabel",
        ).grid(row=3, column=0, columnspan=4, sticky="w", pady=(4, 0))

        ttk.Label(formulario, text="Previsualización de jugadores").grid(
            row=0, column=2, sticky="w", padx=(18, 10), pady=3
        )
        participantes_frame = ttk.Frame(formulario)
        participantes_frame.grid(row=1, column=2, rowspan=4, sticky="nsew", padx=(18, 0))
        participantes_frame.columnconfigure(0, weight=1)
        participantes_frame.rowconfigure(0, weight=1)
        self.lista_participantes = ttk.Treeview(
            participantes_frame, columns=("seed", "jugador", "main"), show="tree headings", height=8,
            selectmode="extended",
        )
        self.lista_participantes.column("#0", width=24, anchor="w", stretch=False)
        self.lista_participantes.heading(
            "seed", text="Seed", command=lambda: self.ordenar_participantes("seed")
        )
        self.lista_participantes.heading(
            "jugador", text="Jugador", command=lambda: self.ordenar_participantes("jugador")
        )
        self.lista_participantes.heading("main", text="Main")
        self.lista_participantes.column("seed", width=65, anchor="center", stretch=False)
        self.lista_participantes.column("jugador", width=210)
        self.lista_participantes.column("main", width=150)
        self.lista_participantes.grid(row=0, column=0, sticky="nsew")
        participantes_frame.rowconfigure(0, weight=1)
        participantes_scroll = ttk.Scrollbar(
            participantes_frame, orient="vertical", command=self.lista_participantes.yview
        )
        participantes_scroll.grid(row=0, column=1, sticky="ns")
        self.lista_participantes.configure(yscrollcommand=participantes_scroll.set)
        self.lista_participantes.configure(padding=0)
        self.lista_participantes.bind("<Delete>", lambda _event: self.eliminar_participantes_formulario())
        ttk.Button(
            participantes_frame, text="Quitar seleccionados",
            style="Compact.TButton",
            command=self.eliminar_participantes_formulario,
        ).grid(row=1, column=0, columnspan=2, sticky="e", pady=(5, 0))
        acciones = ttk.Frame(formulario)
        acciones.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        for columna in range(4):
            acciones.columnconfigure(columna, weight=1)
        self.boton_torneo = ttk.Button(acciones, text="Añadir torneo", command=self.anadir_torneo, style="CompactAccent.TButton")
        self.boton_torneo.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ttk.Button(acciones, text="Editar seleccionado", style="Compact.TButton", command=self.editar_torneo).grid(row=0, column=1, sticky="ew", padx=6)
        ttk.Button(acciones, text="Eliminar", style="Compact.TButton", command=self.eliminar_torneo).grid(row=0, column=2, sticky="ew", padx=6)
        ttk.Button(acciones, text="Cancelar", style="Compact.TButton", command=self.cancelar_edicion).grid(row=0, column=3, sticky="ew", padx=(6, 0))

        ttk.Label(
            visualizacion, text="Visualización de torneos", style="SectionTitle.TLabel"
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))
        listado = ttk.LabelFrame(visualizacion, text="  Torneos registrados  ", padding=12)
        listado.grid(row=1, column=0, sticky="nsew")
        listado.columnconfigure(0, weight=1)
        listado.columnconfigure(1, weight=0)
        listado.rowconfigure(1, weight=1)
        filtro = ttk.Frame(listado)
        filtro.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        ttk.Label(filtro, text="Filtrar por año").pack(side="left")
        self.filtro_anho = ttk.Combobox(filtro, state="readonly", width=14)
        self.filtro_anho.bind("<<ComboboxSelected>>", lambda _event: self.actualizar_lista_torneos())
        self.filtro_anho.pack(side="left", padx=(10, 0))
        self.lista_torneos = tk.Listbox(
            listado, height=9, selectmode=tk.EXTENDED, activestyle="none",
            relief="flat", borderwidth=0, highlightthickness=1,
        )
        self.lista_torneos.grid(row=1, column=0, sticky="nsew")
        lista_torneos_scroll = ttk.Scrollbar(
            listado, orient="vertical", command=self.lista_torneos.yview
        )
        lista_torneos_scroll.grid(row=1, column=1, sticky="ns")
        self.lista_torneos.configure(yscrollcommand=lista_torneos_scroll.set)

        ranking_tab.columnconfigure(0, weight=1)
        ranking_tab.rowconfigure(1, weight=1)
        ranking_controls = ttk.Frame(ranking_tab)
        ranking_controls.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        ranking_controls.columnconfigure(0, weight=1)
        ttk.Label(ranking_controls, text="Ranking acumulativo", style="SectionTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(ranking_controls, text="Genera, revisa y guarda la clasificación de tus torneos.", style="Hint.TLabel").grid(row=1, column=0, sticky="w", pady=(3, 0))
        ttk.Button(ranking_controls, text="Generar ranking", command=self.generar, style="Accent.TButton").grid(row=0, column=1, rowspan=2, padx=5)
        ttk.Button(ranking_controls, text="Editar", command=self.editar_ranking).grid(row=0, column=2, rowspan=2, padx=5)
        ttk.Button(ranking_controls, text="Guardar", command=self.guardar_ranking).grid(row=0, column=3, rowspan=2, padx=(5, 0))
        ttk.Button(
            ranking_controls, text="Cargar demo", command=self.cargar_demo
        ).grid(row=0, column=4, rowspan=2, padx=(5, 0))
        resultado_frame = ttk.Frame(ranking_tab)
        resultado_frame.grid(row=1, column=0, sticky="nsew")
        resultado_frame.columnconfigure(0, weight=1)
        resultado_frame.rowconfigure(0, weight=1)
        self.resultado = tk.Text(resultado_frame, height=10, state="disabled", relief="flat", borderwidth=0, highlightthickness=1)
        self.resultado.grid(row=0, column=0, sticky="nsew")
        resultado_scroll = ttk.Scrollbar(
            resultado_frame, orient="vertical", command=self.resultado.yview
        )
        resultado_scroll.grid(row=0, column=1, sticky="ns")
        self.resultado.configure(yscrollcommand=resultado_scroll.set)
        guardados_tab.columnconfigure(0, weight=1)
        guardados_tab.rowconfigure(1, weight=1)
        ttk.Label(guardados_tab, text="Rankings guardados", style="SectionTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Button(
            guardados_tab,
            text="Cargar seleccionado",
            command=self.cargar_ranking_guardado,
            style="Accent.TButton",
        ).grid(row=0, column=1, padx=5)
        ttk.Button(
            guardados_tab,
            text="Eliminar",
            command=self.eliminar_ranking_guardado,
        ).grid(row=0, column=2)
        self.lista_rankings = tk.Listbox(
            guardados_tab, height=12, exportselection=False,
            relief="flat", borderwidth=0, highlightthickness=1,
        )
        self.lista_rankings.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(12, 0))
        guardados_scroll = ttk.Scrollbar(
            guardados_tab, orient="vertical", command=self.lista_rankings.yview
        )
        guardados_scroll.grid(row=1, column=2, sticky="ns", pady=(12, 0))
        self.lista_rankings.configure(yscrollcommand=guardados_scroll.set)

    def crear_menu(self) -> None:
        menu = tk.Menu(self.root)
        archivo = tk.Menu(menu, tearoff=False)
        archivo.add_command(label="Limpiar formulario", command=self.limpiar)
        archivo.add_separator()
        archivo.add_command(label="Salir", command=self.salir)
        menu.add_cascade(label="Archivo", menu=archivo)

        torneos = tk.Menu(menu, tearoff=False)
        torneos.add_command(label="Añadir torneo", command=self.enfocar_formulario)
        torneos.add_command(label="Cargar torneos demo", command=self.cargar_demo)
        torneos.add_separator()
        torneos.add_command(label="Editar seleccionado", command=self.editar_torneo)
        torneos.add_command(label="Eliminar seleccionados", command=self.eliminar_torneo)
        torneos.add_command(label="Cancelar edición", command=self.cancelar_edicion)
        menu.add_cascade(label="Torneos", menu=torneos)

        ranking = tk.Menu(menu, tearoff=False)
        ranking.add_command(label="Generar ranking", command=self.generar)
        ranking.add_command(label="Editar ranking actual", command=self.editar_ranking)
        ranking.add_command(label="Guardar ranking", command=self.guardar_ranking)
        ranking.add_command(label="Limpiar resultado", command=self.limpiar)
        menu.add_cascade(label="Ranking", menu=ranking)

        guardados = tk.Menu(menu, tearoff=False)
        guardados.add_command(label="Cargar ranking seleccionado", command=self.cargar_ranking_guardado)
        guardados.add_command(label="Eliminar ranking seleccionado", command=self.eliminar_ranking_guardado)
        menu.add_cascade(label="Guardados", menu=guardados)
        self.root.configure(menu=menu)

    def enfocar_formulario(self) -> None:
        self.nombre.focus_set()

    def anadir_participante_desde_formulario(self, _event=None) -> str:
        try:
            seed = int(self.seed_participante.get().strip())
        except ValueError:
            messagebox.showerror("Participante no valido", "La seed debe ser un numero entero", parent=self.root)
            return "break"
        jugador = self.jugador_participante.get().strip()
        main = self.main_participante.get().strip()
        semillas = {int(self.lista_participantes.item(item, "values")[0]) for item in self.lista_participantes.get_children()}
        jugadores = {self.lista_participantes.item(item, "values")[1] for item in self.lista_participantes.get_children()}
        if seed < 1 or not jugador or not main:
            messagebox.showerror("Participante no valido", "Indica una seed, un jugador y su Main", parent=self.root)
        elif seed in semillas or jugador in jugadores:
            messagebox.showerror("Participante repetido", "La seed o el jugador ya están en la lista", parent=self.root)
        else:
            self.lista_participantes.insert(
                "",
                tk.END,
                image=self.obtener_icono_previsualizacion(main),
                values=(seed, jugador, main),
            )
            self.ordenar_participantes("seed", alternar=False)
            self.seed_participante.delete(0, tk.END)
            self.jugador_participante.delete(0, tk.END)
            self.main_participante.delete(0, tk.END)
            self.seed_participante.focus_set()
        return "break"

    def eliminar_participantes_formulario(self) -> None:
        for item in self.lista_participantes.selection():
            self.lista_participantes.delete(item)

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
        simbolo_seed = " ▼" if columna == "seed" and descendente else " ▲" if columna == "seed" else ""
        simbolo_jugador = " ▼" if columna == "jugador" and descendente else " ▲" if columna == "jugador" else ""
        self.lista_participantes.heading("seed", text=f"Seed{simbolo_seed}")
        self.lista_participantes.heading("jugador", text=f"Jugador{simbolo_jugador}")

    def configurar_estilos(self) -> None:
        estilo = ttk.Style(self.root)
        try:
            estilo.theme_use("clam")
        except tk.TclError:
            pass
        estilo.configure(".", font=("Segoe UI", 10), foreground="#263238")
        estilo.configure("TFrame", background="#f4f7fb")
        estilo.configure("Header.TFrame", background="#172554")
        estilo.configure("HeaderTitle.TLabel", background="#172554", foreground="#ffffff", font=("Segoe UI", 22, "bold"))
        estilo.configure("HeaderSubtitle.TLabel", background="#172554", foreground="#c7d2fe", font=("Segoe UI", 10))
        estilo.configure("Status.TLabel", background="#172554", foreground="#bfdbfe", font=("Segoe UI", 10, "bold"))
        estilo.configure("TLabelframe", background="#f4f7fb")
        estilo.configure("TLabelframe.Label", background="#f4f7fb", foreground="#172554", font=("Segoe UI", 10, "bold"))
        estilo.configure("SectionTitle.TLabel", background="#f4f7fb", foreground="#172554", font=("Segoe UI", 16, "bold"))
        estilo.configure("Hint.TLabel", background="#f4f7fb", foreground="#64748b", font=("Segoe UI", 9))
        estilo.configure("Accent.TButton", background="#2563eb", foreground="#ffffff", padding=(14, 8), font=("Segoe UI", 10, "bold"))
        estilo.map("Accent.TButton", background=[("active", "#1d4ed8"), ("pressed", "#1e40af")])
        estilo.configure("Compact.TButton", padding=(7, 3), font=("Segoe UI", 9))
        estilo.configure(
            "CompactAccent.TButton",
            background="#2563eb",
            foreground="#ffffff",
            padding=(8, 4),
            font=("Segoe UI", 9, "bold"),
        )
        estilo.map("CompactAccent.TButton", background=[("active", "#1d4ed8"), ("pressed", "#1e40af")])
        estilo.configure("Preview.Treeview", rowheight=28, indent=0, padding=0)

    @staticmethod
    def normalizar_nombre_icono(nombre: str) -> str:
        normalizado = unicodedata.normalize("NFKD", nombre)
        sin_acentos = "".join(caracter for caracter in normalizado if not unicodedata.combining(caracter))
        return "".join(caracter.lower() for caracter in sin_acentos if caracter.isalnum())

    @staticmethod
    def normalizar_busqueda_personaje(nombre: str) -> str:
        normalizado = unicodedata.normalize("NFKD", nombre)
        sin_acentos = "".join(
            caracter for caracter in normalizado if not unicodedata.combining(caracter)
        )
        return sin_acentos.casefold()

    def indexar_iconos(self) -> dict[str, Path]:
        carpeta = Path("character_icons")
        if not carpeta.is_dir():
            return {}
        rutas = {}
        for ruta in carpeta.glob("*.png"):
            nombre = ruta.stem.removesuffix("HeadSSBUWebsite").removesuffix("HeadSSBU")
            clave = self.normalizar_nombre_icono(nombre)
            rutas[clave] = ruta
            self._limites_iconos[clave] = self.calcular_limites_icono(ruta)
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
        if clave not in self._iconos:
            try:
                imagen = tk.PhotoImage(file=str(ruta))
                factor = max(imagen.width() // 36, 1)
                if factor > 1:
                    imagen = imagen.subsample(factor, factor)
                self._iconos[clave] = imagen
            except tk.TclError:
                return None
        return self._iconos[clave]

    def obtener_icono_previsualizacion(self, personaje: str) -> tk.PhotoImage | None:
        # Normaliza el nombre del personaje para obtener la clave correspondiente al icono
        clave = self.normalizar_nombre_icono(personaje)

        # Buesca en la cache
        if clave in self._iconos_previsualizacion:
            return self._iconos_previsualizacion[clave]
        
        # Si no está en la cache, busca la ruta del icono
        ruta = self._rutas_iconos.get(clave)
        if ruta is None:
            return None

        # Carga la imagen como TK.PhotoImage y la recorta si es necesario
        try:
            imagen = tk.PhotoImage(file=str(ruta))
            limites = self._limites_iconos.get(clave)
            if limites is not None:
                imagen = self.recortar_imagen(imagen, limites)
            factor = max(
                #reduce la imagen para que quepa en un espacio de 24x24 píxeles
                math.ceil(imagen.width() / 24),
                math.ceil(imagen.height() / 24),
                1,
            )
            if factor > 1:
                imagen = imagen.subsample(factor, factor)
            # Guarda el resultado en la cache para futuras llamadas
            self._iconos_previsualizacion[clave] = imagen
        except tk.TclError:
            return None
        return self._iconos_previsualizacion[clave]

    def precargar_iconos_previsualizacion(self) -> None:
        for personaje in self._personajes_iconos:
            self.obtener_icono_previsualizacion(personaje)

    @staticmethod
    def calcular_limites_icono(ruta: Path) -> tuple[int, int, int, int] | None:
        #Intenta usar pillow para obtener los límites del icono, si está disponible. Si no, intenta decodificar el PNG manualmente.
        if Image is not None:
            try:
                with Image.open(ruta) as imagen:
                    limites = imagen.getbbox()
                return limites
            except OSError:
                return None
        try:
            # Lee el archivo PNG
            datos = ruta.read_bytes()
            posicion = 8
            comprimido = bytearray()
            ancho = alto = tipo_color = profundidad = None

            # Recorre los bloques del PNG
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
            # Comprueba qué formato admite el lector alternativo 
            if (ancho, alto, profundidad, tipo_color) != (ancho, alto, 8, 6):
                return None
            bytes_por_pixel = 4
            fila = ancho * bytes_por_pixel
            datos_filtrados = zlib.decompress(comprimido)
            paso_fila = fila + 1
            if all(
                datos_filtrados[y * paso_fila] == 0 for y in range(alto)
            ):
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
            # Descomprime los datos y reconstruye la imagen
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
                    diagonal = anterior[x - bytes_por_pixel] if x >= bytes_por_pixel else 0
                    # Aplica el filtro correspondiente según el valor de `filtro`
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
            # Calcula los límites del icono recortando los píxeles transparentes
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
        # Manejo de Errores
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
            self.sugerencias_main.insert(
                "",
                tk.END,
                text="",
                image=self.obtener_icono_previsualizacion(nombre),
                values=(nombre,),
            )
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
        for torneo in self.torneos:
            for participante in torneo.participantes:
                jugador = participante[1]
                main = participante[2] if len(participante) > 2 else jugador
                self._mains_por_jugador.setdefault(jugador, main)

    def establecer_estado(self, texto: str) -> None:
        self.estado.configure(text=texto)

    def leer_torneo(self) -> Torneo:
        nombre = self.nombre.get().strip()
        if not nombre:
            raise ValueError("El torneo necesita un nombre")

        try:
            puntos = float(self.puntos.get().strip())
        except ValueError as error:
            raise ValueError("Los puntos deben ser numericos") from error
        try:
            anho = int(self.anho.get().strip())
        except ValueError as error:
            raise ValueError("El año debe ser numerico") from error
        if anho < 1:
            raise ValueError("El año no es valido")

        participantes: list[tuple[int, str]] = []
        seeds: set[int] = set()
        jugadores: set[str] = set()
        for numero, item in enumerate(self.lista_participantes.get_children(), 1):
            valores = self.lista_participantes.item(item, "values")
            try:
                seed = int(valores[0])
                jugador = str(valores[1]).strip()
                main = str(valores[2]).strip()
            except (IndexError, TypeError, ValueError) as error:
                raise ValueError(f"Participante {numero}: datos no validos") from error
            if seed < 1 or not jugador or not main:
                raise ValueError(f"Participante {numero}: seed, jugador y main son obligatorios")
            if seed in seeds or jugador in jugadores:
                raise ValueError(f"Participante {numero}: seed o jugador repetido")
            seeds.add(seed)
            jugadores.add(jugador)
            participantes.append((seed, jugador, main))

        if not participantes:
            raise ValueError("Introduce al menos un participante")
        if not math.isfinite(puntos) or puntos < 0:
            raise ValueError("Los puntos deben ser un numero finito no negativo")
        torneo = Torneo(puntos, participantes, nombre, anho)
        return torneo

    def actualizar_lista_torneos(self) -> None:
        self.lista_torneos.delete(0, tk.END)
        anhos = sorted({torneo.anho for torneo in self.torneos})
        valores_filtro = ["Todos"] + [str(anho) for anho in anhos]
        filtro_actual = self.filtro_anho.get()
        self.filtro_anho["values"] = valores_filtro
        self.filtro_anho.set(filtro_actual if filtro_actual in valores_filtro else "Todos")
        self.indices_visibles = []
        for indice, torneo in enumerate(self.torneos):
            if self.filtro_anho.get() != "Todos" and torneo.anho != int(self.filtro_anho.get()):
                continue
            self.indices_visibles.append(indice)
            self.lista_torneos.insert(
                tk.END,
                f"{torneo.nombre} ({torneo.anho}) - {torneo.puntuacion:g} puntos - {len(torneo.participantes)} jugadores",
            )

    def anadir_torneo(self) -> None:
        try:
            torneo = self.leer_torneo()
        except ValueError as error:
            messagebox.showerror("Datos no validos", str(error))
            return
        torneos_existentes = [
            torneo
            for indice, torneo in enumerate(self.torneos)
            if indice != self.indice_edicion
        ]
        if torneo in torneos_existentes:
            messagebox.showwarning(
                "Torneo duplicado",
                "Ese torneo ya esta guardado.",
                parent=self.root,
            )
            return
        if self.indice_edicion is None:
            self.torneos.append(torneo)
        else:
            self.torneos[self.indice_edicion] = torneo
        try:
            self.torneo_service.guardar_torneos(self.torneos)
        except JsonRepositoryError as error:
            messagebox.showerror("No se pudo guardar el torneo", str(error), parent=self.root)
            return
        self.actualizar_lista_torneos()
        self.actualizar_mains()
        self.cancelar_edicion()
        self.establecer_estado("Torneo guardado")

    def cargar_demo(self) -> None:
        """Añade las demos que todavía no existen y elimina duplicados exactos."""
        demos = crear_demo_torneos()
        torneos_sin_duplicados = self.torneo_service.quitar_duplicados(self.torneos)
        demos_nuevas = [
            demo for demo in demos
            if demo not in torneos_sin_duplicados
        ]
        torneos_sin_duplicados.extend(demos_nuevas)
        if not demos_nuevas and len(torneos_sin_duplicados) == len(self.torneos):
            messagebox.showinfo(
                "Demo ya cargada",
                "Los torneos demo ya están cargados.",
                parent=self.root,
            )
            return
        self.torneos = torneos_sin_duplicados
        try:
            self.torneo_service.guardar_torneos(self.torneos)
        except JsonRepositoryError as error:
            messagebox.showerror("No se pudo guardar la demo", str(error), parent=self.root)
            return
        self.actualizar_lista_torneos()
        self.actualizar_mains()
        self.calcular_ranking()
        self.establecer_estado("Demos cargadas")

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
        torneo = self.torneos[self.indice_edicion]
        self.nombre.delete(0, tk.END)
        self.nombre.insert(0, torneo.nombre)
        self.puntos.delete(0, tk.END)
        self.puntos.insert(0, str(torneo.puntuacion))
        self.anho.delete(0, tk.END)
        self.anho.insert(0, str(torneo.anho))
        self.lista_participantes.delete(*self.lista_participantes.get_children())
        for participante in torneo.participantes:
            seed, jugador = participante[:2]
            main = participante[2] if len(participante) > 2 else jugador
            self.lista_participantes.insert(
                "",
                tk.END,
                image=self.obtener_icono_previsualizacion(main),
                values=(seed, jugador, main),
            )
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
        indices = sorted((self.indices_visibles[indice] for indice in seleccion), reverse=True)
        for indice in indices:
            del self.torneos[indice]
        try:
            self.torneo_service.guardar_torneos(self.torneos)
        except JsonRepositoryError as error:
            messagebox.showerror("No se pudo eliminar el torneo", str(error), parent=self.root)
            return
        self.actualizar_lista_torneos()
        self.cancelar_edicion()
        self.establecer_estado("Torneo eliminado")

    def cancelar_edicion(self) -> None:
        self.indice_edicion = None
        self.boton_torneo.configure(text="Anadir torneo")
        self.nombre.delete(0, tk.END)
        self.puntos.delete(0, tk.END)
        self.anho.delete(0, tk.END)
        self.anho.insert(0, str(date.today().year))
        self.lista_participantes.delete(*self.lista_participantes.get_children())
        self.seed_participante.delete(0, tk.END)
        self.jugador_participante.delete(0, tk.END)
        self.main_participante.delete(0, tk.END)

    def cancelar_edicion_ranking(self) -> None:
        self.editando_ranking = False
        if self.ranking_actual:
            self.mostrar_ranking(self.ranking_actual)
            return
        self.resultado.configure(state="normal")
        self.resultado.delete("1.0", tk.END)
        self.resultado.configure(state="disabled")

    def cancelar_edicion(self) -> None:
        """Descarta los cambios pendientes del formulario o del ranking."""
        if self.indice_edicion is not None:
            self.cancelar_edicion()
        if self.editando_ranking:
            self.cancelar_edicion_ranking()

    def torneos_del_anho(self) -> list[Torneo]:
        """Devuelve los torneos incluidos en el filtro anual seleccionado."""
        filtro = self.filtro_anho.get()
        if filtro == "Todos" or not filtro:
            return list(self.torneos)
        return [torneo for torneo in self.torneos if torneo.anho == int(filtro)]

    def calcular_ranking(self) -> None:
        torneos = self.torneos_del_anho()
        if not torneos:
            messagebox.showwarning("Sin torneos", "Anade al menos un torneo")
            return
        ranking = self.service.generar_ranking(torneos)
        self.ranking_actual = ranking
        self.nombre_ranking_actual = None
        self.editando_ranking = False
        self.mostrar_ranking(ranking)
        self.establecer_estado(f"Ranking generado · {len(ranking)} jugadores")

    @staticmethod
    def parsear_ranking(texto: str) -> list[tuple[str, float]]:
        """Convierte las filas editadas de la vista en datos de ranking."""
        ranking = []
        jugadores = set()
        patron = re.compile(r"^\s*\d+\.\s*(.+?):\s*(-?\d+(?:\.\d+)?)\s*$")
        puesto_esperado = 1
        for numero_linea, linea in enumerate(texto.splitlines(), 1):
            if not linea.strip():
                continue
            coincidencia = patron.match(linea)
            if coincidencia is None:
                raise ValueError(f"Linea {numero_linea}: usa 'puesto. jugador: puntuacion'")
            puesto = int(re.match(r"^\s*(\d+)", linea).group(1))
            if puesto != puesto_esperado:
                raise ValueError(
                    f"Linea {numero_linea}: los puestos deben ser consecutivos empezando en 1"
                )
            puesto_esperado += 1
            jugador = coincidencia.group(1).strip()
            puntuacion = float(coincidencia.group(2))
            if not jugador:
                raise ValueError(f"Linea {numero_linea}: el jugador no puede estar vacio")
            if not math.isfinite(puntuacion):
                raise ValueError(f"Linea {numero_linea}: la puntuacion no es valida")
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

    def editar_ranking(self) -> None:
        if not self.ranking_actual:
            messagebox.showwarning("Sin ranking", "Genera primero un ranking")
            return
        self.editando_ranking = True
        self.resultado.configure(state="normal")
        self.resultado.focus_set()

    def mostrar_ranking(self, ranking: list[tuple[str, float]]) -> None:
        self.resultado.configure(state="normal")
        self.resultado.delete("1.0", tk.END)
        if self.editando_ranking:
            for puesto, (jugador, puntuacion) in enumerate(ranking, 1):
                self.resultado.insert(tk.END, f"{puesto}. {jugador}: {puntuacion:.4f}\n")
        else:
            for puesto, (jugador, puntuacion) in enumerate(ranking, 1):
                etiqueta = "rank-top" if puesto == 1 else "rank-podium" if puesto <= 3 else "rank-row"
                inicio = self.resultado.index("end-1c linestart")
                self.resultado.insert(
                    tk.END,
                    f"  {puesto:>2}   {jugador:<28} {puntuacion:>10.4f}\n",
                    etiqueta,
                )
                icono = self.obtener_icono(self._mains_por_jugador.get(jugador, jugador))
                if icono is not None:
                    self.resultado.image_create(inicio, image=icono)
            self.resultado.tag_configure("rank-top", background="#fef3c7", foreground="#92400e", font=("Segoe UI", 11, "bold"), spacing1=8, spacing3=8)
            self.resultado.tag_configure("rank-podium", background="#e0e7ff", foreground="#1e3a8a", font=("Segoe UI", 10, "bold"), spacing1=5, spacing3=5)
            self.resultado.tag_configure("rank-row", foreground="#334155", font=("Consolas", 10), spacing1=3, spacing3=3)
        self.resultado.configure(state="normal" if self.editando_ranking else "disabled")

    def generar(self) -> None:
        """Genera y muestra el ranking acumulativo actual."""
        self.calcular_ranking()

    def limpiar(self) -> None:
        """Limpia el formulario y el resultado sin borrar torneos añadidos."""
        self.cancelar_edicion()
        self.ranking_actual = []
        self.nombre_ranking_actual = None
        self.editando_ranking = False
        self.resultado.configure(state="normal")
        self.resultado.delete("1.0", tk.END)
        self.resultado.configure(state="disabled")

    def salir(self) -> None:
        """Cierra la ventana principal."""
        self.root.destroy()

    def guardar_ranking(self) -> None:
        if self.editando_ranking:
            try:
                ranking = self.parsear_ranking(self.resultado.get("1.0", "end"))
            except ValueError as error:
                messagebox.showerror("Ranking no valido", str(error))
                return
            nombre = self.nombre_ranking_actual or f"ranking_{self.filtro_anho.get()}"
            try:
                existe = nombre in self.service.listar_rankings()
            except JsonRepositoryError as error:
                messagebox.showerror("No se pudo comprobar el ranking", str(error), parent=self.root)
                return
            if existe and not messagebox.askyesno(
                "Confirmar sobrescritura",
                f"El ranking '{nombre}' ya existe. ¿Quieres reemplazarlo?",
                parent=self.root,
            ):
                return
            try:
                self.service.guardar_ranking(
                    ranking,
                    nombre,
                    sobrescribir=existe,
                )
            except (JsonRepositoryError, ValueError, FileExistsError) as error:
                messagebox.showerror("No se pudo guardar el ranking", str(error), parent=self.root)
                return
            self.ranking_actual = ranking
            self.nombre_ranking_actual = nombre
            self.editando_ranking = False
            self.resultado.configure(state="disabled")
            self.actualizar_lista_rankings()
            self.establecer_estado("Ranking guardado")
            messagebox.showinfo("Guardado", f"Ranking guardado con {len(ranking)} jugadores")
            return
        torneos = self.torneos_del_anho()
        if not torneos:
            messagebox.showwarning("Sin torneos", "Calcula o anade un torneo primero")
            return
        nombre = f"ranking_{self.filtro_anho.get()}"
        try:
            existe = nombre in self.service.listar_rankings()
        except JsonRepositoryError as error:
            messagebox.showerror("No se pudo comprobar el ranking", str(error), parent=self.root)
            return
        if existe and not messagebox.askyesno(
            "Confirmar sobrescritura",
            f"El ranking '{nombre}' ya existe. ¿Quieres reemplazarlo?",
            parent=self.root,
        ):
            return
        try:
            ranking = self.service.generar_y_guardar(
                torneos,
                nombre,
            ) if not existe else self.service.generar_ranking(torneos)
            if existe:
                self.service.guardar_ranking(ranking, nombre, sobrescribir=True)
        except (JsonRepositoryError, ValueError, FileExistsError) as error:
            messagebox.showerror("No se pudo guardar el ranking", str(error), parent=self.root)
            return
        self.ranking_actual = ranking
        self.nombre_ranking_actual = nombre
        self.mostrar_ranking(ranking)
        self.actualizar_lista_rankings()
        self.establecer_estado("Ranking guardado")
        messagebox.showinfo("Guardado", f"Ranking guardado con {len(ranking)} jugadores")

    def actualizar_lista_rankings(self) -> None:
        try:
            nombres = self.service.listar_rankings()
        except JsonRepositoryError as error:
            messagebox.showerror("No se pudieron cargar los rankings", str(error), parent=self.root)
            return
        self.lista_rankings.delete(0, tk.END)
        for nombre in nombres:
            self.lista_rankings.insert(tk.END, nombre)

    def cargar_ranking_guardado(self) -> None:
        seleccion = self.lista_rankings.curselection()
        if not seleccion:
            messagebox.showwarning(
                "Sin seleccion",
                "Selecciona un ranking guardado para cargarlo",
                parent=self.root,
            )
            return
        nombre = self.lista_rankings.get(seleccion[0])
        try:
            ranking = self.service.cargar_ranking(nombre)
        except JsonRepositoryError as error:
            messagebox.showerror("No se pudo cargar el ranking", str(error), parent=self.root)
            return
        self.ranking_actual = ranking
        self.nombre_ranking_actual = nombre
        self.editando_ranking = False
        self.mostrar_ranking(ranking)
        self.establecer_estado(f"Ranking cargado · {len(ranking)} jugadores")

    def eliminar_ranking_guardado(self) -> None:
        seleccion = self.lista_rankings.curselection()
        if not seleccion:
            messagebox.showwarning(
                "Sin seleccion",
                "Selecciona un ranking guardado para eliminarlo",
                parent=self.root,
            )
            return
        nombre = self.lista_rankings.get(seleccion[0])
        if not messagebox.askyesno(
            "Confirmar eliminacion",
            f"¿Quieres eliminar el ranking '{nombre}'?",
            parent=self.root,
        ):
            return
        try:
            self.service.eliminar_ranking(nombre)
        except (JsonRepositoryError, ValueError) as error:
            messagebox.showerror("No se pudo eliminar el ranking", str(error), parent=self.root)
            return
        if self.nombre_ranking_actual == nombre:
            self.ranking_actual = []
            self.nombre_ranking_actual = None
            self.editando_ranking = False
            self.resultado.configure(state="normal")
            self.resultado.delete("1.0", tk.END)
            self.resultado.configure(state="disabled")
        self.actualizar_lista_rankings()
        self.establecer_estado("Ranking eliminado")


def crear_app() -> RankingApp:
    root = tk.Tk()
    repository = JsonRepository("data/resultados.json")
    service = RankingService(
        repository,
        TopAcumulativoProcessor(),
    )
    return RankingApp(root, service, TorneoService(repository))


if __name__ == "__main__":
    app = crear_app()
    app.root.mainloop()
