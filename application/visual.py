from application.desktop.aplicacion import Aplicacion
from application.desktop.factory import crear_app

RankingApp = Aplicacion

__all__ = ["Aplicacion", "RankingApp", "crear_app"]


if __name__ == "__main__":
    app = crear_app()
    app.root.mainloop()
