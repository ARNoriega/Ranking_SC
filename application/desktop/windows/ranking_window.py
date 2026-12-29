from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING

from application.desktop.windows.ventana_base import ventana_base

if TYPE_CHECKING:
    from application.desktop.aplicacion import aplicacion


class ranking_window(ventana_base):
    def __init__(self, app: aplicacion) -> None:
        super().__init__(app.root, "Ranking acumulativo", "900x680")
        self.window.protocol(
            "WM_DELETE_WINDOW",
            lambda: app.cerrar_ventana("ranking"),
        )
        ttk.Label(
            self.contenedor,
            text="Ranking acumulativo",
            style="SectionTitle.TLabel",
        ).grid(row=0, column=0, sticky="w", pady=(0, 12))
        controles = ttk.Frame(self.contenedor)
        controles.grid(row=1, column=0, sticky="ew")
        for columna in range(4):
            controles.columnconfigure(columna, weight=1)
        ttk.Button(
            controles,
            text="Generar ranking",
            command=app.generar,
            style="Accent.TButton",
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ttk.Button(
            controles,
            text="Editar",
            command=app.editar_ranking,
        ).grid(row=0, column=1, sticky="ew", padx=6)
        ttk.Button(
            controles,
            text="Guardar",
            command=app.guardar_ranking,
        ).grid(row=0, column=2, sticky="ew", padx=6)
        ttk.Button(
            controles,
            text="Cargar demo",
            command=app.gestor_torneos.cargar_demo,
        ).grid(row=0, column=3, sticky="ew", padx=(6, 0))

        resultado_frame = ttk.Frame(self.contenedor)
        resultado_frame.grid(row=2, column=0, sticky="nsew", pady=(12, 0))
        resultado_frame.columnconfigure(0, weight=1)
        resultado_frame.rowconfigure(0, weight=1)
        self.resultado = tk.Text(
            resultado_frame,
            height=10,
            state="disabled",
            relief="flat",
            borderwidth=0,
            highlightthickness=1,
        )
        self.resultado.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(
            resultado_frame,
            orient="vertical",
            command=self.resultado.yview,
        )
        scroll.grid(row=0, column=1, sticky="ns")
        self.resultado.configure(yscrollcommand=scroll.set)
        app.resultado = self.resultado
