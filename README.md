# TOer

## Estructura

- `application/`: interfaz y coordinacion de la aplicacion; no persiste ni procesa
  reglas de negocio.
- `commons/`: modelos compartidos; `comunidad` centraliza los jugadores por nick y los
  torneos en una `collections.deque`.
- `engine/`: reglas, validacion, calculo y servicios; solicita persistencia a `data/`.
- `data/`: repositorios y archivos persistidos.
- `resources/`: iconos e imágenes de personajes.
- `tests/`: pruebas del motor, la aplicacion y la persistencia.

El flujo principal depende en una sola direccion:

```text
application -> engine -> data
                   \-> commons
```

## Ejecutar una simulacion

```powershell
python -B -m engine.simulation
```

La simulacion genera una grafica en `data/simulacion.png`.

## Usar la aplicacion

```python
from datetime import date

from commons.jugador import jugador
from commons.torneo import torneo
from engine.factory import crear_servicios

servicio_ranking, _ = crear_servicios()
evento = torneo(
    799.0,
    [(seed, jugador(f"Jugador{seed}")) for seed in range(1, 18)],
    fecha=date(2026, 10, 26),
)
resultado = servicio_ranking.generar_ranking([evento])
servicio_ranking.guardar_ranking(resultado, "ranking_2026")
```

Los torneos guardan la fecha completa en formato ISO (`AAAA-MM-DD`). Los datos antiguos
que solo contienen un año no se convierten automáticamente; deben actualizarse
manualmente antes de poder cargarlos o guardar torneos nuevos.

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
python -B -m application.visual
```

La interfaz permite:

- Introducir, editar y eliminar torneos.
- Guardar y cargar torneos manualmente mediante los botones correspondientes.
- Cargar torneos demo sin duplicarlos.
- Filtrar torneos por año.
- Calcular y editar el ranking acumulativo.
- Guardar rankings con confirmacion antes de sobrescribirlos.
- Actualizar manualmente la lista, cargar y eliminar rankings guardados.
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
correspondiente en `resources/character_icons` y mostrarlo en la previsualización y junto
al nombre en el ranking.
Mientras escribes el `Main`, aparece una lista de personajes coincidentes; la
lista se actualiza con cada letra, puedes desplazarte por ella cuando haya más
de cinco coincidencias y seleccionar una sugerencia para completar el campo.
También puedes seleccionar varias filas y pulsar `Supr` para eliminarlas.

Los cambios de torneos y rankings se mantienen en memoria y no se cargan ni
guardan automáticamente al iniciar o cerrar la aplicación. Usa los botones para
cargar y guardar manualmente; cualquier cambio no guardado se pierde al cerrar.
La lista de rankings guardados se consulta con `Actualizar lista`.

## Ejecutar el proyecto

Desde PowerShell:

```powershell
.\run_project.ps1
```

El script ejecuta las pruebas con `pytest` y solo si terminan correctamente inicia la aplicacion visual. Usa `-B` para evitar que Python escriba archivos `__pycache__`. Tambien puedes abrir `run_project.bat` con doble clic.

Para ejecutar solo las pruebas:

```powershell
python -B -m pytest -q
```
