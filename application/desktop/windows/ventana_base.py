import tkinter as tk
from tkinter import ttk


class ventana_base:
    def __init__(
        self,
        root: tk.Tk,
        titulo: str,
        geometria: str,
    ) -> None:
        self.window = tk.Toplevel(root)
        self.window.title(titulo)
        self.window.geometry(geometria)
        self.window.minsize(640, 480)
        self.window.withdraw()
        self.contenedor = ttk.Frame(self.window, padding=18)
        self.contenedor.pack(fill="both", expand=True)
        self.contenedor.columnconfigure(0, weight=1)
        self.contenedor.rowconfigure(1, weight=1)
