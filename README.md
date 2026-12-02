# TOer

## Estructura

- `application/`: casos de uso y orquestacion.
- `processing/`: motor del ranking y modelo `Torneo`.
- `database/`: persistencia de resultados en JSON.
- `simulation/`: muestras, simulaciones y graficas aisladas.
- `tests/`: pruebas del motor, la aplicacion y la persistencia.

## Ejecutar una simulacion

```powershell
python -m simulation.runner
```

La simulacion genera una grafica en `data/simulacion.png`.

## Usar la aplicacion

```python
from application.ranking_service import RankingService
from application.processing_gateway import TopAcumulativoProcessor
from database.json_repository import JsonRepository

repositorio = JsonRepository("data/resultados.json")
servicio = RankingService(repositorio, TopAcumulativoProcessor())
resultado = servicio.generar_y_guardar(torneos, "ranking_2026")
```

El motor seleccionado es `TopAcumulativo`. Los resultados se guardan como JSON con el nombre del ranking y una lista de jugadores con su puntuacion. El servicio valida que el ranking no este vacio, que no haya jugadores repetidos, que las puntuaciones sean finitas y que esten ordenadas de mayor a menor.

Por seguridad, guardar un ranking con un nombre ya existente produce un error. Para reemplazarlo desde codigo hay que indicarlo explicitamente:

```python
servicio.guardar_ranking(
    resultado,
    "ranking_2026",
    sobrescribir=True,
)
```

Los rankings guardados se pueden consultar, cargar y eliminar:

```python
servicio.listar_rankings()
ranking = servicio.cargar_ranking("ranking_2026")
servicio.eliminar_ranking("ranking_2026")
```

## Prototipo visual

```powershell
python -m application.visual
```

La interfaz permite:

- Introducir, editar y eliminar torneos.
- Cargar torneos demo sin duplicarlos.
- Filtrar torneos por año.
- Calcular y editar el ranking acumulativo.
- Guardar rankings con confirmacion antes de sobrescribirlos.
- Seleccionar, cargar y eliminar rankings guardados.
- Gestionar participantes desde una tabla interactiva, con alta por teclado y
  eliminacion mediante la tecla `Supr`.
- Mantener los participantes ordenados por seed y alternar la ordenacion por
  `Seed` o `Jugador` pulsando sus encabezados, sin distinguir mayusculas.
- Acceder a las acciones agrupadas en los menus `Archivo`, `Torneos`, `Ranking`
  y `Guardados`.
- Desplazarse por las listas de participantes, torneos y rankings mediante
  barras laterales.
- Recorrer en vertical la vista de torneos, con `Crear torneo` seguido de
  `Visualización de torneos` dentro de la misma superficie desplazable.

Para añadir participantes, introduce la seed, el jugador y su `Main` en sus
campos y pulsa `Añadir` o `Enter`. El `Main` se usa para localizar el icono
correspondiente en `character_icons` y mostrarlo en la previsualización y junto
al nombre en el ranking.
Mientras escribes el `Main`, aparece una lista de personajes coincidentes; la
lista se actualiza con cada letra, puedes desplazarte por ella cuando haya más
de cinco coincidencias y seleccionar una sugerencia para completar el campo.
También puedes seleccionar varias filas y pulsar `Supr` para eliminarlas.

## Ejecutar el proyecto

Desde PowerShell:

```powershell
.\run_project.ps1
```

El script compila el proyecto, ejecuta las pruebas con `pytest` y solo si ambas fases terminan correctamente inicia la aplicacion visual. Tambien puedes abrir `run_project.bat` con doble clic.

Para ejecutar solo las pruebas:

```powershell
python -m pytest -q
```
