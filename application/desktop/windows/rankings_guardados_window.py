from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING

from application.desktop.windows.ventana_base import ventana_base

if TYPE_CHECKING:
    from application.desktop.aplicacion import aplicacion


class rankings_guardados_window(ventana_base):
    def __init__(self, app: aplicacion) -> None:
        super().__init__(app.root, "Rankings guardados", "760x560")
        self.window.protocol(
            "WM_DELETE_WINDOW",
            lambda: app.cerrar_ventana("guardados"),
        )
        ttk.Label(
            self.contenedor,
            text="Rankings guardados",
            style="SectionTitle.TLabel",
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))
        acciones = ttk.Frame(self.contenedor)
        acciones.grid(row=1, column=0, sticky="ew")
        ttk.Button(
            acciones,
            text="Actualizar lista",
            command=app.actualizar_lista_rankings,
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            acciones,
            text="Cargar seleccionado",
            command=app.cargar_ranking_guardado,
            style="Accent.TButton",
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            acciones,
            text="Eliminar",
            command=app.eliminar_ranking_guardado,
        ).pack(side="left")
        self.lista_rankings = tk.Listbox(
            self.contenedor,
            height=12,
            exportselection=False,
            relief="flat",
            borderwidth=0,
            highlightthickness=1,
        )
        self.lista_rankings.grid(
            row=2,
            column=0,
            sticky="nsew",
            pady=(12, 0),
        )
        scroll = ttk.Scrollbar(
            self.contenedor,
            orient="vertical",
            command=self.lista_rankings.yview,
        )
        scroll.grid(row=2, column=1, sticky="ns", pady=(12, 0))
        self.lista_rankings.configure(yscrollcommand=scroll.set)
        app.lista_rankings = self.lista_rankings
