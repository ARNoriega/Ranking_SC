import tkinter as tk
from tkinter import messagebox, ttk

from application.desktop.windows.rankings_guardados_window import rankings_guardados_window
from application.desktop.windows.ranking_window import ranking_window
from application.desktop.windows.torneos_window import torneos_window
from application.tournaments.torneo_controller import torneo_controller
from engine.errors import json_repository_error
from engine.factory import crear_servicios
from engine.ranking_service import ranking_service
from engine.torneo_service import torneo_service


class aplicacion:
    """Coordina las ventanas y los casos de uso de la aplicación."""

    @classmethod
    def crear_app(cls) -> "aplicacion":
        root = tk.Tk()
        servicio_ranking, servicio_torneos = crear_servicios()
        return cls(root, servicio_ranking, servicio_torneos)

    def __init__(
        self,
        root: tk.Tk,
        service: ranking_service,
        torneo_service: torneo_service,
    ) -> None:
        self.root = root
        self.service = service
        self.gestor_torneos = torneo_controller(
            root,
            torneo_service,
            mostrar_ventana=self.mostrar_ventana,
            cerrar_ventana=self.cerrar_ventana,
            cancelar_edicion=self.cancelar_edicion,
            calcular_ranking=self.calcular_ranking,
            establecer_estado=self.establecer_estado,
        )
        self.ranking_actual: list[tuple[str, float]] = []
        self.nombre_ranking_actual: str | None = None
        self.editando_ranking = False
        self._referencias_imagenes_ranking: list[tk.PhotoImage] = []
        self.crear_interfaz()
        self.gestor_torneos.actualizar_lista_torneos()
        self.gestor_torneos.actualizar_mains()

    def crear_interfaz(self) -> None:
        self.root.title("TOer | Top Acumulativo")
        self.root.protocol("WM_DELETE_WINDOW", self.salir)
        ancho_pantalla = self.root.winfo_screenwidth()
        alto_pantalla = self.root.winfo_screenheight()
        ancho = max(420, min(560, int(ancho_pantalla * 0.42)))
        alto = max(340, min(460, int(alto_pantalla * 0.48)))
        self.root.geometry(f"{ancho}x{alto}")
        self.root.minsize(400, 320)
        self.root.resizable(True, True)
        self.configurar_estilos()

        self.ventanas = {
            "torneos": torneos_window(self.gestor_torneos),
            "ranking": ranking_window(self),
            "guardados": rankings_guardados_window(self),
        }
        self.crear_menu()

        contenedor = ttk.Frame(self.root, padding=(28, 24))
        contenedor.pack(fill="both", expand=True)
        contenedor.columnconfigure(0, weight=1)
        cabecera = ttk.Frame(contenedor, style="Header.TFrame", padding=(20, 18))
        cabecera.grid(row=0, column=0, sticky="ew", pady=(0, 18))
        cabecera.columnconfigure(0, weight=1)
        ttk.Label(cabecera, text="TOer", style="HeaderTitle.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(
            cabecera,
            text="Gestiona torneos y rankings",
            style="HeaderSubtitle.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.estado = ttk.Label(cabecera, text="Listo para empezar", style="Status.TLabel")
        self.estado.grid(row=0, column=1, rowspan=2, sticky="e")

        ttk.Label(
            contenedor,
            text="Selecciona una funcionalidad para abrir su ventana:",
            style="Hint.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(0, 12))
        acciones = ttk.Frame(contenedor)
        acciones.grid(row=2, column=0, sticky="ew")
        acciones.columnconfigure(0, weight=1)
        for fila, (nombre, etiqueta) in enumerate(
            (("torneos", "Gestionar torneos"),
             ("ranking", "Calcular y revisar ranking"),
             ("guardados", "Ver rankings guardados"))
        ):
            ttk.Button(
                acciones,
                text=etiqueta,
                command=lambda nombre=nombre: self.mostrar_ventana(nombre),
                style="Accent.TButton",
            ).grid(row=fila, column=0, sticky="ew", pady=5)

    def crear_menu(self) -> None:
        menu = tk.Menu(self.root)
        ventanas = tk.Menu(menu, tearoff=False)
        ventanas.add_command(
            label="Gestionar torneos",
            command=lambda: self.mostrar_ventana("torneos"),
        )
        ventanas.add_command(
            label="Ranking",
            command=lambda: self.mostrar_ventana("ranking"),
        )
        ventanas.add_command(
            label="Rankings guardados",
            command=lambda: self.mostrar_ventana("guardados"),
        )
        menu.add_cascade(label="Ventanas", menu=ventanas)
        archivo = tk.Menu(menu, tearoff=False)
        archivo.add_command(label="Salir", command=self.salir)
        menu.add_cascade(label="Archivo", menu=archivo)
        self.root.configure(menu=menu)

    def mostrar_ventana(self, nombre: str) -> None:
        ventana = self.ventanas[nombre].window
        self.root.update_idletasks()
        indice = list(self.ventanas).index(nombre)
        x = self.root.winfo_rootx() + 24 * (indice + 1)
        y = self.root.winfo_rooty() + 24 * (indice + 1)
        ancho = ventana.winfo_reqwidth()
        alto = ventana.winfo_reqheight()
        x = min(x, max(0, self.root.winfo_screenwidth() - ancho))
        y = min(y, max(0, self.root.winfo_screenheight() - alto))
        ventana.geometry(f"+{x}+{y}")
        ventana.deiconify()
        ventana.lift()

    def cerrar_ventana(self, nombre: str) -> None:
        self.ventanas[nombre].window.withdraw()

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

    def establecer_estado(self, texto: str) -> None:
        self.estado.configure(text=texto)

    def cancelar_edicion_ranking(self) -> None:
        self.editando_ranking = False
        if self.ranking_actual:
            self.mostrar_ranking(self.ranking_actual)
            return
        self.resultado.configure(state="normal")
        self.resultado.delete("1.0", tk.END)
        self._referencias_imagenes_ranking.clear()
        self.resultado.configure(state="disabled")

    def cancelar_edicion(self) -> None:
        """Descarta los cambios pendientes del formulario o del ranking."""
        self.gestor_torneos.limpiar_formulario_torneo()
        if self.editando_ranking:
            self.cancelar_edicion_ranking()

    def calcular_ranking(self) -> None:
        torneos = self.gestor_torneos.torneos_del_anho()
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
        return ranking_service.parsear_ranking(texto)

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
        self._referencias_imagenes_ranking.clear()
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
                icono = self.gestor_torneos.obtener_icono(
                    self.gestor_torneos.main_de_jugador(jugador)
                )
                if icono is not None:
                    self.resultado.image_create(inicio, image=icono)
                    self._referencias_imagenes_ranking.append(icono)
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
        self._referencias_imagenes_ranking.clear()
        self.resultado.configure(state="disabled")

    def salir(self) -> None:
        """Libera los datos temporales de la interfaz y cierra la ventana."""
        self.gestor_torneos.liberar_recursos()
        self._referencias_imagenes_ranking.clear()
        self.root.destroy()

    def guardar_ranking(self) -> None:
        if self.editando_ranking:
            try:
                ranking = self.parsear_ranking(self.resultado.get("1.0", "end"))
            except ValueError as error:
                messagebox.showerror("Ranking no valido", str(error))
                return
            nombre = self.nombre_ranking_actual or (
                f"ranking_{self.gestor_torneos.filtro_anho.get()}"
            )
            try:
                existe = nombre in self.service.listar_rankings()
            except json_repository_error as error:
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
            except (json_repository_error, ValueError, FileExistsError) as error:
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
        torneos = self.gestor_torneos.torneos_del_anho()
        if not torneos:
            messagebox.showwarning("Sin torneos", "Calcula o anade un torneo primero")
            return
        nombre = f"ranking_{self.gestor_torneos.filtro_anho.get()}"
        try:
            existe = nombre in self.service.listar_rankings()
        except json_repository_error as error:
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
        except (json_repository_error, ValueError, FileExistsError) as error:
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
        except json_repository_error as error:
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
        except json_repository_error as error:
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
        except (json_repository_error, ValueError) as error:
            messagebox.showerror("No se pudo eliminar el ranking", str(error), parent=self.root)
            return
        if self.nombre_ranking_actual == nombre:
            self.ranking_actual = []
            self.nombre_ranking_actual = None
            self.editando_ranking = False
            self.resultado.configure(state="normal")
            self.resultado.delete("1.0", tk.END)
            self._referencias_imagenes_ranking.clear()
            self.resultado.configure(state="disabled")
        self.actualizar_lista_rankings()
        self.establecer_estado("Ranking eliminado")
