from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING

from application.desktop.windows.base import VentanaBase

if TYPE_CHECKING:
    from application.desktop.aplicacion import Aplicacion


class TorneosWindow(VentanaBase):
    def __init__(self, app: Aplicacion) -> None:
        super().__init__(app.root, "Torneos", "1080x760")
        self.window.protocol(
            "WM_DELETE_WINDOW",
            lambda: app.cerrar_ventana("torneos"),
        )
        ttk.Label(
            self.contenedor,
            text="Gestión de torneos",
            style="SectionTitle.TLabel",
        ).grid(row=0, column=0, sticky="w", pady=(0, 12))

        contenido = ttk.Frame(self.contenedor)
        contenido.grid(row=1, column=0, sticky="nsew")
        contenido.columnconfigure(0, weight=1)
        contenido.rowconfigure(1, weight=1)

        formulario = ttk.LabelFrame(contenido, text="Datos del torneo", padding=12)
        formulario.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        formulario.columnconfigure(1, weight=1)
        formulario.columnconfigure(3, weight=1)

        ttk.Label(formulario, text="Nombre").grid(row=0, column=0, sticky="w", padx=(0, 8))
        self.nombre = ttk.Entry(formulario)
        self.nombre.grid(row=0, column=1, sticky="ew", padx=(0, 12))
        ttk.Label(formulario, text="Puntos").grid(row=0, column=2, sticky="w", padx=(0, 8))
        self.puntos = ttk.Entry(formulario)
        self.puntos.grid(row=0, column=3, sticky="ew")
        ttk.Label(formulario, text="Año").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=(8, 0))
        self.anho = ttk.Entry(formulario)
        self.anho.insert(0, str(app.anho_actual))
        self.anho.grid(row=1, column=1, sticky="ew", padx=(0, 12), pady=(8, 0))

        participantes = ttk.LabelFrame(formulario, text="Añadir participante", padding=8)
        participantes.grid(row=2, column=0, columnspan=4, sticky="ew", pady=(12, 8))
        participantes.columnconfigure(1, weight=1)
        participantes.columnconfigure(2, weight=1)
        ttk.Label(participantes, text="Seed").grid(row=0, column=0, sticky="w")
        self.seed_participante = ttk.Entry(participantes, width=8)
        self.seed_participante.grid(row=1, column=0, sticky="ew", padx=(0, 8))
        ttk.Label(participantes, text="Jugador").grid(row=0, column=1, sticky="w")
        self.jugador_participante = ttk.Entry(participantes)
        self.jugador_participante.grid(row=1, column=1, sticky="ew", padx=(0, 8))
        ttk.Label(participantes, text="Main").grid(row=0, column=2, sticky="w")
        self.main_participante = ttk.Entry(participantes)
        self.main_participante.grid(row=1, column=2, sticky="ew")
        self.main_participante.bind("<KeyRelease>", app.actualizar_sugerencias_main)
        self.jugador_participante.bind("<Return>", app.anadir_participante_desde_formulario)
        self.main_participante.bind("<Return>", app.anadir_participante_desde_formulario)
        self.seed_participante.bind(
            "<Return>",
            lambda _event: self.jugador_participante.focus_set(),
        )
        ttk.Button(
            participantes,
            text="Añadir",
            command=app.anadir_participante_desde_formulario,
        ).grid(row=1, column=3, padx=(8, 0))

        self.sugerencias_main = ttk.Treeview(
            participantes,
            columns=("nombre",),
            show="tree headings",
            height=5,
            selectmode="browse",
            style="Preview.Treeview",
        )
        self.sugerencias_main.heading("nombre", text="Personaje")
        self.sugerencias_main.column("#0", width=24, stretch=False)
        self.sugerencias_main.column("nombre", width=180)
        self.sugerencias_main.grid(row=2, column=2, columnspan=2, sticky="ew", pady=(4, 0))
        self.sugerencias_main.bind("<<TreeviewSelect>>", app.seleccionar_sugerencia_main)
        self._sugerencias_frame = self.sugerencias_main
        self._sugerencias_frame.grid_remove()

        self.lista_participantes = ttk.Treeview(
            formulario,
            columns=("seed", "jugador", "main"),
            show="tree headings",
            height=6,
            selectmode="extended",
        )
        self.lista_participantes.column("#0", width=24, stretch=False)
        self.lista_participantes.heading(
            "seed",
            text="Seed",
            command=lambda: app.ordenar_participantes("seed"),
        )
        self.lista_participantes.heading(
            "jugador",
            text="Jugador",
            command=lambda: app.ordenar_participantes("jugador"),
        )
        self.lista_participantes.heading("main", text="Main")
        self.lista_participantes.column("seed", width=65, anchor="center", stretch=False)
        self.lista_participantes.column("jugador", width=210)
        self.lista_participantes.column("main", width=150)
        self.lista_participantes.grid(row=3, column=0, columnspan=4, sticky="ew")
        self.lista_participantes.bind(
            "<Delete>",
            lambda _event: app.eliminar_participantes_formulario(),
        )
        ttk.Button(
            formulario,
            text="Quitar participantes seleccionados",
            command=app.eliminar_participantes_formulario,
        ).grid(row=4, column=0, columnspan=4, sticky="e", pady=(4, 0))

        acciones = ttk.Frame(formulario)
        acciones.grid(row=5, column=0, columnspan=4, sticky="ew", pady=(10, 0))
        for columna in range(4):
            acciones.columnconfigure(columna, weight=1)
        self.boton_torneo = ttk.Button(
            acciones,
            text="Añadir torneo",
            command=app.anadir_torneo,
            style="CompactAccent.TButton",
        )
        self.boton_torneo.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ttk.Button(
            acciones,
            text="Editar seleccionado",
            command=app.editar_torneo,
        ).grid(row=0, column=1, sticky="ew", padx=6)
        ttk.Button(
            acciones,
            text="Eliminar seleccionado(s)",
            command=app.eliminar_torneo,
        ).grid(row=0, column=2, sticky="ew", padx=6)
        ttk.Button(
            acciones,
            text="Cancelar",
            command=app.cancelar_edicion,
        ).grid(row=0, column=3, sticky="ew", padx=(6, 0))

        lista = ttk.LabelFrame(contenido, text="Torneos registrados", padding=12)
        lista.grid(row=1, column=0, sticky="nsew")
        lista.columnconfigure(0, weight=1)
        lista.rowconfigure(1, weight=1)
        filtro = ttk.Frame(lista)
        filtro.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        ttk.Label(filtro, text="Filtrar por año").pack(side="left")
        self.filtro_anho = ttk.Combobox(filtro, state="readonly", width=14)
        self.filtro_anho.bind(
            "<<ComboboxSelected>>",
            lambda _event: app.actualizar_lista_torneos(),
        )
        self.filtro_anho.pack(side="left", padx=(8, 0))
        self.lista_torneos = tk.Listbox(
            lista,
            height=9,
            selectmode=tk.EXTENDED,
            activestyle="none",
            relief="flat",
            borderwidth=0,
            highlightthickness=1,
        )
        self.lista_torneos.grid(row=1, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(lista, orient="vertical", command=self.lista_torneos.yview)
        scroll.grid(row=1, column=1, sticky="ns")
        self.lista_torneos.configure(yscrollcommand=scroll.set)

        app.nombre = self.nombre
        app.puntos = self.puntos
        app.anho = self.anho
        app.seed_participante = self.seed_participante
        app.jugador_participante = self.jugador_participante
        app.main_participante = self.main_participante
        app.sugerencias_main = self.sugerencias_main
        app._sugerencias_frame = self._sugerencias_frame
        app.lista_participantes = self.lista_participantes
        app.boton_torneo = self.boton_torneo
        app.filtro_anho = self.filtro_anho
        app.lista_torneos = self.lista_torneos
