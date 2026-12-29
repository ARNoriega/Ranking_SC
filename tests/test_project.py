import json
from collections import deque
from datetime import date

import pytest

import application.tournaments.torneo_controller as torneo_controller_module
from application.desktop import aplicacion as desktop_aplicacion
from application.ranking_console import mostrar_ranking
from application.tournaments.torneo_controller import torneo_controller
from engine.ranking_service import ranking_service
from engine.torneo_service import (
    torneo_fecha_requerida,
    torneo_service,
)
from application.visual import ranking_app
from commons.comunidad import comunidad
from commons.jugador import jugador as modelo_jugador
from commons.torneo import torneo
from data.json_repository import json_repository, json_repository_error
from engine.ranking_engine import (
    TopAcumulativo,
    TopAcumulativoConservador,
    puntua,
)
from engine.factory import crear_servicios
from engine.simulation import crear_demo_torneos, crear_muestras


def jugador(nick: str, main: str | None = None) -> modelo_jugador:
    return modelo_jugador(nick, nick if main is None else main)


def torneo_prueba() -> torneo:
    participantes = [(seed, jugador(f"Jugador{seed}")) for seed in range(1, 18)]
    return torneo(799.0, participantes, "Prueba", date(2026, 1, 1))


def torneo_con(jugadores: int, puntuacion: float) -> torneo:
    participantes = [
        (seed, jugador(f"Jugador{seed}"))
        for seed in range(1, jugadores + 1)
    ]
    return torneo(puntuacion, participantes, "Prueba", date(2026, 1, 1))


def test_jugador_iguales_con_los_mismos_datos() -> None:
    jugador_mario = jugador("Ana", "Mario")
    jugador_luigi = jugador("Ana", "Mario")

    assert jugador_mario == jugador_luigi
    assert len({jugador_mario, jugador_luigi}) == 1


def test_jugador_no_valida_el_nick_al_construirse() -> None:
    assert jugador("").nick == ""


def test_comunidad_usa_deque_y_comparte_jugadores() -> None:
    ana = jugador("Ana", "Mario")
    torneo_uno = torneo(800, [(1, ana)], "Uno", date(2026, 1, 1))
    torneo_dos = torneo(
        900,
        [(2, jugador("Ana", "Luigi"))],
        "Dos",
        date(2026, 2, 1),
    )
    grupo = comunidad()
    grupo.agregar_torneo(torneo_uno)
    grupo.agregar_torneo(torneo_dos)

    assert isinstance(grupo.torneos, deque)
    assert list(grupo.torneos) == [torneo_uno, torneo_dos]
    assert grupo.jugadores == {"Ana": ana}
    assert grupo.torneos[1].participantes[0][1] is ana

    grupo.eliminar_torneo(0)
    assert list(grupo.torneos) == [torneo_dos]
    assert grupo.jugadores["Ana"] is torneo_dos.participantes[0][1]


def test_controlador_torneos_no_lee_archivos_al_iniciarse() -> None:
    class servicio_sin_lectura:
        comunidad = comunidad()

        @property
        def torneos(self):
            return self.comunidad.torneos

        def cargar_comunidad(self):
            raise AssertionError("La lectura debe ser manual")

    controlador = torneo_controller(
        object(),
        servicio_sin_lectura(),
        mostrar_ventana=lambda _nombre: None,
        cerrar_ventana=lambda _nombre: None,
        cancelar_edicion=lambda: None,
        calcular_ranking=lambda: None,
        establecer_estado=lambda _texto: None,
    )

    assert not controlador.torneos


def test_controlador_guarda_y_carga_torneos_solo_al_solicitarlo(
    tmp_path,
    monkeypatch,
) -> None:
    repository = json_repository(tmp_path / "resultados.json")
    service = torneo_service(repository)
    evento = torneo(800, [(1, jugador("Ana"))], "Regional", date(2026, 1, 1))
    controlador = object.__new__(torneo_controller)
    controlador.service = service
    controlador.indice_edicion = None
    controlador.leer_torneo = lambda: evento
    controlador.actualizar_lista_torneos = lambda: None
    controlador.actualizar_mains = lambda: None
    controlador._cancelar_edicion = lambda: None
    controlador._establecer_estado = lambda _texto: None
    controlador.root = object()

    controlador.anadir_torneo()
    assert not repository.path.exists()

    monkeypatch.setattr(
        torneo_controller_module.messagebox,
        "showinfo",
        lambda *_args, **_kwargs: None,
    )
    controlador.guardar_torneos()
    assert repository.path.exists()

    lector = object.__new__(torneo_controller)
    lector.service = torneo_service(repository)
    lector.root = object()
    lector._establecer_estado = lambda _texto: None
    lector.limpiar_formulario_torneo = lambda: None
    lector.actualizar_lista_torneos = lambda: None
    lector.actualizar_mains = lambda: None
    lector.cargar_torneos()

    assert [torneo_actual.nombre for torneo_actual in lector.torneos] == ["Regional"]


def test_motor_top_acumulativo() -> None:
    torneo = torneo_prueba()
    assert len(torneo.Top()) == 8
    assert torneo.puntuación == 799.0
    assert TopAcumulativo([torneo])[0][0] == "Jugador1"


def test_top_respeta_limites_de_participantes_y_puntuacion() -> None:
    assert len(torneo_con(16, 799).Top()) == 8
    assert len(torneo_con(17, 0).Top()) == 8
    assert len(torneo_con(24, 800).Top()) == 8
    assert len(torneo_con(25, 800).Top()) == 16
    assert len(torneo_con(25, 1300).Top()) == 24


def test_puntua_devuelve_puesto_y_puntuacion() -> None:
    torneo = torneo_prueba()
    assert puntua(torneo, "Jugador1") == ("Jugador1", 799.0)
    assert puntua(torneo, "Jugador8") == ("Jugador8", 799.0 / 8)
    assert puntua(torneo, "Jugador9") is None
    assert len(puntua(torneo)) == 8


def test_top_acumulativo_ordena_por_puntuacion() -> None:
    torneo = torneo_prueba()
    ranking = TopAcumulativo([torneo])
    assert ranking == sorted(ranking, key=lambda resultado: (-resultado[1], resultado[0]))
    assert ranking[0][0] == "Jugador1"


def test_factor_upset_favorece_mejorar_la_seed() -> None:
    participantes = [(8, jugador("Upset")), (1, jugador("Favorito"))]
    participantes.extend(
        (seed, jugador(f"Jugador{seed}"))
        for seed in range(3, 18)
    )
    ranking = TopAcumulativo(
        [torneo(799.0, participantes, "Prueba", date(2026, 1, 1))]
    )
    assert ranking[0][0] == "Upset"


def test_top_acumulativo_conservador_valida_factores() -> None:
    torneo = torneo_prueba()
    assert TopAcumulativoConservador([torneo], 4, 0.8, 0.2)
    with pytest.raises(ValueError):
        TopAcumulativoConservador([torneo], 4, 0.7, 0.7)
    with pytest.raises(ValueError):
        TopAcumulativoConservador([torneo], 0, 0.8, 0.2)


def test_simulacion_crea_doce_torneos() -> None:
    torneos = crear_muestras()
    assert len(torneos) == 12
    assert all(len(torneo.participantes) < 40 for torneo in torneos)


def test_crear_demo_torneos_es_reproducible() -> None:
    demos = crear_demo_torneos(seed=10, cantidad=3)
    assert [torneo.nombre for torneo in demos] == ["Demo 1", "Demo 2", "Demo 3"]
    assert all(16 <= len(torneo.participantes) < 40 for torneo in demos)
    assert crear_demo_torneos(seed=10, cantidad=3)[0].participantes == demos[0].participantes


def test_aplicacion_guarda_json(tmp_path) -> None:
    repository = json_repository(tmp_path / "resultados.json")
    service = ranking_service(repository, TopAcumulativo)
    ranking = service.generar_y_guardar([torneo_prueba()])
    assert ranking
    contenido = json.loads((tmp_path / "resultados.json").read_text(encoding="utf-8"))
    assert contenido["ranking"][0]["jugador"] == "Jugador1"


def test_mostrar_ranking_escribe_resultados_formateados(capsys) -> None:
    mostrar_ranking([("Ana", 0.95), ("Luis", 0.7)])

    assert capsys.readouterr().out == "1. Ana: 0.9500\n2. Luis: 0.7000\n"


def test_rankings_guardados_se_pueden_listar_cargar_y_eliminar(tmp_path) -> None:
    repository = json_repository(tmp_path / "resultados.json")
    service = ranking_service(repository, TopAcumulativo)
    ranking = [("Ana", 1.0), ("Luis", 0.5)]

    service.guardar_ranking(ranking, "ranking_2026")
    service.guardar_ranking([("Otra", 0.25)], "ranking_2025")

    assert service.listar_rankings() == ["ranking_2025", "ranking_2026"]
    assert service.cargar_ranking("ranking_2026") == ranking

    service.eliminar_ranking("ranking_2025")
    assert service.listar_rankings() == ["ranking_2026"]


def test_guardar_ranking_no_sobrescribe_sin_confirmacion(tmp_path) -> None:
    repository = json_repository(tmp_path / "resultados.json")
    service = ranking_service(repository, TopAcumulativo)
    service.guardar_ranking([("Ana", 1.0)], "ranking_2026")

    with pytest.raises(FileExistsError, match="ya existe"):
        service.guardar_ranking([("Luis", 1.0)], "ranking_2026")
    service.guardar_ranking([("Luis", 1.0)], "ranking_2026", sobrescribir=True)
    assert service.cargar_ranking("ranking_2026") == [("Luis", 1.0)]


@pytest.mark.parametrize(
    "ranking",
    [
        [],
        [("", 1.0)],
        [("Ana", float("nan"))],
        [("Ana", 0.5), ("Ana", 0.4)],
        [("Ana", 0.5), ("Luis", 0.6)],
    ],
)
def test_guardar_ranking_valida_todos_sus_resultados(tmp_path, ranking) -> None:
    service = ranking_service(
        json_repository(tmp_path / "resultados.json"),
        TopAcumulativo,
    )
    with pytest.raises(ValueError):
        service.guardar_ranking(ranking, "ranking_2026")


def test_cargar_ranking_invalido_da_error_amigable(tmp_path) -> None:
    repository = json_repository(tmp_path / "resultados.json")
    repository.save({"ranking_2026": [{"jugador": "Ana", "puntuacion": "nan"}]})
    service = ranking_service(repository, TopAcumulativo)

    with pytest.raises(json_repository_error, match="datos invalidos"):
        service.cargar_ranking("ranking_2026")


def test_json_corrupto_da_un_error_controlable(tmp_path) -> None:
    ruta = tmp_path / "resultados.json"
    ruta.write_text('{"torneos": [', encoding="utf-8")

    with pytest.raises(json_repository_error, match="parece estar dañado"):
        json_repository(ruta).load()


def test_json_con_formato_invalido_da_un_error_controlable(tmp_path) -> None:
    ruta = tmp_path / "resultados.json"
    ruta.write_text("[]", encoding="utf-8")

    with pytest.raises(json_repository_error, match="formato de datos valido"):
        json_repository(ruta).load()


@pytest.mark.parametrize(
    ("contenido", "mensaje"),
    [
        ('{"torneos": {}}', "'torneos' debe ser una lista"),
        (
            '{"torneos": [{"fecha": "2026-01-01", "participantes": []}]}',
            "puntuacion o fecha validas",
        ),
        (
            '{"torneos": [{"fecha": "2026-01-01", "puntuacion": 800, "participantes": {}}]}',
            "lista de participantes",
        ),
        (
            '{"torneos": [{"fecha": "2026-01-01", "puntuacion": 800, "participantes": [{"seed": 1}]}]}',
            "esta incompleto",
        ),
        (
            '{"torneos": [{"fecha": "2026-01-01", "puntuacion": 800, "participantes": [{"seed": 0, "jugador": "Ana"}]}]}',
            "seed o jugador invalido",
        ),
    ],
)
def test_json_parcialmente_invalido_da_error_amigable(tmp_path, contenido, mensaje) -> None:
    ruta = tmp_path / "resultados.json"
    ruta.write_text(contenido, encoding="utf-8")

    with pytest.raises(json_repository_error, match=mensaje):
        torneo_service(json_repository(ruta)).cargar_torneos()


def test_torneos_legacy_sin_fecha_no_se_migran_ni_se_sobrescriben(tmp_path) -> None:
    ruta = tmp_path / "resultados.json"
    datos_legacy = {
        "torneos": [
            {
                "nombre": "Regional",
                "anho": 2026,
                "puntuacion": 800,
                "participantes": [{"seed": 1, "jugador": "Ana"}],
            }
        ]
    }
    repository = json_repository(ruta)
    repository.save(datos_legacy)
    service = torneo_service(repository)

    with pytest.raises(torneo_fecha_requerida, match="fecha completa"):
        service.cargar_comunidad()
    with pytest.raises(torneo_fecha_requerida, match="no se han modificado"):
        service.guardar_torneos(
            [torneo(799.0, torneo_prueba().participantes, "Nuevo", date(2026, 1, 1))]
        )

    assert repository.load() == datos_legacy


def test_json_corrupto_se_aparta_y_permite_guardar_datos_nuevos(tmp_path) -> None:
    ruta = tmp_path / "resultados.json"
    ruta.write_text('{"torneos": [', encoding="utf-8")
    repository = json_repository(ruta)

    respaldo = repository.apartar_archivo_corrupto()

    assert respaldo is not None
    assert respaldo.exists()
    assert not ruta.exists()
    repository.save({"torneos": []})
    assert repository.load() == {"torneos": []}


def test_guardado_con_datos_no_serializables_da_error_amigable(tmp_path) -> None:
    repository = json_repository(tmp_path / "resultados.json")

    with pytest.raises(json_repository_error, match="no se puede convertir a JSON"):
        repository.save({"datos": object()})


def test_error_de_escritura_da_error_amigable(tmp_path, monkeypatch) -> None:
    ruta = tmp_path / "resultados.json"
    repository = json_repository(ruta)

    def escritura_fallida(*_args, **_kwargs):
        raise OSError("permiso denegado")

    monkeypatch.setattr(type(ruta), "write_text", escritura_fallida)
    with pytest.raises(json_repository_error, match="Comprueba los permisos"):
        repository.save({"torneos": []})


def test_torneos_se_pueden_guardar_cargar_y_eliminar(tmp_path) -> None:
    repository = json_repository(tmp_path / "resultados.json")
    service = torneo_service(repository)
    evento = torneo(
        799.0,
        [(seed, jugador(f"Jugador{seed}")) for seed in range(1, 17)],
        "Regional",
        date(2026, 4, 12),
    )

    service.guardar_torneos([evento])
    cargados = service.cargar_torneos()
    guardado = json.loads((tmp_path / "resultados.json").read_text(encoding="utf-8"))
    assert len(cargados) == 1
    assert cargados[0].nombre == "Regional"
    assert cargados[0].fecha == date(2026, 4, 12)
    assert len(cargados[0].Top()) == 8
    assert isinstance(cargados[0].participantes[0][1], modelo_jugador)
    assert cargados[0].participantes[0][1].nick == "Jugador1"
    assert isinstance(service.cargar_comunidad(), comunidad)
    comunidad_cargada = service.cargar_comunidad()
    assert len(comunidad_cargada.jugadores) == 16
    assert comunidad_cargada.torneos[0].participantes[0][1] is (
        comunidad_cargada.jugadores["Jugador1"]
    )
    assert guardado["torneos"][0]["participantes"][0] == {
        "seed": 1,
        "jugador": "Jugador1",
        "main": "Jugador1",
    }
    assert guardado["torneos"][0]["fecha"] == "2026-04-12"
    assert "anho" not in guardado["torneos"][0]

    assert service.eliminar_torneo(0) == []
    assert service.cargar_torneos() == []


@pytest.mark.parametrize(
    "torneo",
    [
        torneo(800.0, [(1, jugador(""))], "Regional", date(2026, 1, 1)),
        torneo(float("nan"), [(1, jugador("Ana"))], "Regional", date(2026, 1, 1)),
        torneo(-1.0, [(1, jugador("Ana"))], "Regional", date(2026, 1, 1)),
        torneo(800.0, [], "Regional", date(2026, 1, 1)),
        torneo(
            800.0,
            [(1, jugador("Ana")), (1, jugador("Luis"))],
            "Regional",
            date(2026, 1, 1),
        ),
        torneo(
            800.0,
            [(1, jugador("Ana", "Mario")), (2, jugador("Ana", "Luigi"))],
            "Regional",
            date(2026, 1, 1),
        ),
        torneo(800.0, [(1, jugador("Ana"))], "", date(2026, 1, 1)),
    ],
)
def test_guardar_torneo_valida_datos_completos(tmp_path, torneo) -> None:
    service = torneo_service(json_repository(tmp_path / "resultados.json"))

    with pytest.raises(ValueError):
        service.guardar_torneos([torneo])


def test_guardar_torneos_no_persiste_duplicados_exactos(tmp_path) -> None:
    service = torneo_service(json_repository(tmp_path / "resultados.json"))
    evento = torneo(800.0, [(1, jugador("Ana"))], "Regional", date(2026, 1, 1))

    service.guardar_torneos(torneo_service.quitar_duplicados([evento, evento]))

    assert len(service.cargar_torneos()) == 1


def test_quitar_duplicados_de_torneos_conserva_el_orden() -> None:
    primer_torneo = torneo(799.0, [(1, jugador("Ana"))], "Demo 1", date(2026, 1, 1))
    segundo_torneo = torneo(800.0, [(1, jugador("Luis"))], "Demo 2", date(2026, 2, 1))

    assert torneo_service.quitar_duplicados(
        [primer_torneo, primer_torneo, segundo_torneo, primer_torneo]
    ) == [
        primer_torneo,
        segundo_torneo,
    ]


def test_ranking_generado_se_puede_parsear_y_validar() -> None:
    texto = "1. Ana: 0.9500\n2. Luis: 0.7000\n"
    assert ranking_app.parsear_ranking(texto) == [
        ("Ana", 0.95),
        ("Luis", 0.7),
    ]
    with pytest.raises(ValueError):
        ranking_app.parsear_ranking("1. Ana: 0.9500\n2. Ana: 0.7000")
    with pytest.raises(ValueError):
        ranking_app.parsear_ranking("")
    with pytest.raises(ValueError):
        ranking_app.parsear_ranking("1. Ana: 0.9\n3. Luis: 0.8")
    with pytest.raises(ValueError):
        ranking_app.parsear_ranking("1. Ana: 0.8\n2. Luis: 0.9")


def test_normaliza_nombres_de_iconos() -> None:
    assert torneo_controller.normalizar_nombre_icono("Mr. Game & Watch") == "mrgamewatch"
    assert torneo_controller.normalizar_nombre_icono("Pokémon Trainer") == "pokemontrainer"


def test_gestor_torneos_filtra_por_anho() -> None:
    class filtro_falso:
        valor = "2026"

        def get(self) -> str:
            return self.valor

    gestor = object.__new__(torneo_controller)
    gestor.service = torneo_service(json_repository("unused.json"))
    gestor.service.comunidad.reemplazar_torneos(
        [
            torneo(800, [(1, jugador("Ana"))], "Regional", date(2025, 1, 1)),
            torneo(900, [(1, jugador("Luis"))], "Nacional", date(2026, 1, 1)),
        ]
    )
    gestor.filtro_anho = filtro_falso()

    assert [evento.nombre for evento in gestor.torneos_del_anho()] == ["Nacional"]

    gestor.filtro_anho.valor = "Todos"
    assert gestor.torneos_del_anho() == list(gestor.torneos)


def test_crear_app_ensambla_sus_dependencias(monkeypatch) -> None:
    root = object()
    service = object()
    torneo_service = object()
    servicios_creados = []

    monkeypatch.setattr(desktop_aplicacion.tk, "Tk", lambda: root)

    def crear_servicios():
        servicios_creados.append(True)
        return service, torneo_service

    def inicializar_aplicacion(self, ventana, ranking, torneos):
        self.argumentos_aplicacion = (ventana, ranking, torneos)

    monkeypatch.setattr(desktop_aplicacion, "crear_servicios", crear_servicios)
    monkeypatch.setattr(ranking_app, "__init__", inicializar_aplicacion)

    app = ranking_app.crear_app()

    assert servicios_creados == [True]
    assert app.argumentos_aplicacion == (root, service, torneo_service)
    assert isinstance(app, ranking_app)


def test_factory_engine_cablea_servicios_sin_persistencia_automatica(
    tmp_path,
) -> None:
    path = tmp_path / "resultados.json"

    servicio_ranking, servicio_torneos = crear_servicios(path)

    assert not servicio_torneos.torneos
    assert not path.exists()


def test_iconos_se_cargan_sin_reutilizar_cache(tmp_path, monkeypatch) -> None:
    class imagen_falsa:
        def width(self) -> int:
            return 24

        def height(self) -> int:
            return 24

    imagenes = []

    def crear_imagen(*, file: str) -> imagen_falsa:
        assert file.endswith("Mario.png")
        imagen = imagen_falsa()
        imagenes.append(imagen)
        return imagen

    monkeypatch.setattr(desktop_aplicacion.tk, "PhotoImage", crear_imagen)
    gestor = object.__new__(torneo_controller)
    gestor._rutas_iconos = {"mario": tmp_path / "Mario.png"}

    assert gestor.obtener_icono("Mario") is not gestor.obtener_icono("Mario")
    assert gestor.obtener_icono_previsualizacion(
        "Mario"
    ) is not gestor.obtener_icono_previsualizacion("Mario")
    assert len(imagenes) == 4


def test_salir_libera_referencias_temporales_a_imagenes() -> None:
    class root_falsa:
        cerrada = False

        def destroy(self) -> None:
            self.cerrada = True

    app = object.__new__(ranking_app)
    gestor = object.__new__(torneo_controller)
    app.root = root_falsa()
    app.gestor_torneos = gestor
    gestor._referencias_imagenes_participantes = {"fila": object()}
    gestor._referencias_imagenes_sugerencias = [object()]
    app._referencias_imagenes_ranking = [object()]
    gestor._rutas_iconos = {"mario": object()}
    gestor._personajes_iconos = ["Mario"]
    gestor._mains_por_jugador = {"Jugador": "Mario"}

    app.salir()

    assert app.root.cerrada
    assert not gestor._referencias_imagenes_participantes
    assert not gestor._referencias_imagenes_sugerencias
    assert not app._referencias_imagenes_ranking
    assert not gestor._rutas_iconos
    assert not gestor._personajes_iconos
    assert not gestor._mains_por_jugador
