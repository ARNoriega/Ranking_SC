from data.simulation_graph import guardar_grafica
from engine.simulation import crear_muestras, ejecutar_simulacion


if __name__ == "__main__":
    datos = ejecutar_simulacion(crear_muestras())
    guardar_grafica(datos)
    print(datos)
