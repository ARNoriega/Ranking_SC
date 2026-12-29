from application.desktop.aplicacion import aplicacion

ranking_app = aplicacion

__all__ = ["aplicacion", "ranking_app"]


if __name__ == "__main__":
    app = aplicacion.crear_app()
    app.root.mainloop()
