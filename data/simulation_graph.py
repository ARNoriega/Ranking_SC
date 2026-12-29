from pathlib import Path
from typing import Any


def guardar_grafica(
    resultado: dict[str, Any],
    path: str | Path = "data/simulacion.png",
) -> None:
    import matplotlib.pyplot as plt

    ranking = resultado["ranking"]
    figura, eje = plt.subplots(figsize=(10, 5))
    eje.plot(range(1, len(ranking) + 1), [valor for _, valor in ranking], marker="o")
    eje.set_title("TopAcumulativo")
    eje.set_xlabel("Puesto")
    eje.set_ylabel("Puntuacion")
    eje.grid(True, alpha=0.3)
    figura.tight_layout()
    figura.savefig(path, dpi=150)
    plt.close(figura)
