"""Pruebas de las variantes 05 y 06: método secuencial (cola única y colas múltiples).

Responsables: Equipo 2 (Topologías).
La comparación con 05_secuencial_cola_unica.json y
06_secuencial_colas_multiples.json ya la cubre
test_variante_por_defecto_coincide_con_su_ejemplo en tests/test_topologias.py;
aquí se prueban parámetros, errores, estabilidad y ejecución en el motor.
"""
import pytest

from src.config import validar_config
from src.engine import simular
from src.topologias import construir_config


# ==========================================================================
# Variante 05: secuencial con cola única
# ==========================================================================

def _construir_05(**parametros) -> dict:
    return construir_config("secuencial", "cola_unica_multiples_servidores", **parametros)


def test_05_parametros_cambiados_generan_config_valida():
    config = _construir_05(
        lambda_por_hora=25,
        n_servidores_triaje=3,
        media_servicio_triaje=2,
        n_servidores_atencion=4,
        media_servicio_atencion=5,
        semilla=99,
    )
    assert validar_config(config) == []
    assert [s["id"] for s in config["estaciones"][0]["servidores"]] == ["t1", "t2", "t3"]
    assert [s["id"] for s in config["estaciones"][1]["servidores"]] == ["a1", "a2", "a3", "a4"]


@pytest.mark.parametrize(
    "kwargs,campo",
    [
        ({"lambda_por_hora": 0}, "lambda_por_hora"),
        ({"lambda_por_hora": -10}, "lambda_por_hora"),
        ({"n_servidores_triaje": 0}, "n_servidores_triaje"),
        ({"n_servidores_triaje": True}, "n_servidores_triaje"),
        ({"media_servicio_triaje": 0}, "media_servicio_triaje"),
        ({"n_servidores_atencion": -1}, "n_servidores_atencion"),
        ({"media_servicio_atencion": -2}, "media_servicio_atencion"),
        ({"duracion_minutos": 0}, "duracion_minutos"),
        ({"semilla": 1.5}, "semilla"),
    ],
)
def test_05_parametros_invalidos_lanzan_value_error(kwargs, campo):
    with pytest.raises(ValueError, match=campo):
        _construir_05(**kwargs)


def test_05_parametro_desconocido_lanza_type_error():
    with pytest.raises(TypeError):
        _construir_05(parametro_inventado=1)


def test_05_estacion_inestable_lanza_value_error():
    # Triaje inestable: λ=60/h, media=2 min, c=2 -> ρ = 1.0
    with pytest.raises(ValueError, match="inestable en la estación 'triaje'"):
        _construir_05(lambda_por_hora=60, n_servidores_triaje=2, media_servicio_triaje=2)

    # Atención inestable: λ=30/h, media=4 min, c=2 -> ρ = 1.0
    with pytest.raises(ValueError, match="inestable en la estación 'atencion'"):
        _construir_05(lambda_por_hora=30, n_servidores_atencion=2, media_servicio_atencion=4)


def test_05_corre_en_el_motor():
    salida = simular(_construir_05())
    clientes = salida["resultado"]["eventos_clientes"]
    assert clientes
    assert len(clientes[0]["paradas"]) == 2


# ==========================================================================
# Variante 06: secuencial con colas múltiples
# ==========================================================================

def _construir_06(**parametros) -> dict:
    return construir_config("secuencial", "colas_multiples_multiples_servidores", **parametros)


def test_06_parametros_cambiados_generan_config_valida():
    config = _construir_06(
        lambda_por_hora=20,
        n_servidores_recepcion=2,
        min_servicio_recepcion=1,
        max_servicio_recepcion=4,
        n_servidores_cajas=3,
        medias_servicio_cajas=(4, 5, 6),
        reparticion="round_robin",
    )
    assert validar_config(config) == []
    cajas = config["estaciones"][1]
    assert [s["id"] for s in cajas["servidores"]] == ["c1", "c2", "c3"]
    assert cajas["colas"] == {
        "tipo": "multiple",
        "cantidad": 3,
        "reparticion": "round_robin",
    }


def test_06_media_unica_para_cajas():
    config = _construir_06(n_servidores_cajas=3, media_servicio_cajas=4)
    assert validar_config(config) == []
    assert [s["servicio"]["media"] for s in config["estaciones"][1]["servidores"]] == [4, 4, 4]


@pytest.mark.parametrize(
    "kwargs,campo",
    [
        ({"lambda_por_hora": 0}, "lambda_por_hora"),
        ({"n_servidores_recepcion": 0}, "n_servidores_recepcion"),
        ({"min_servicio_recepcion": -1}, "min_servicio_recepcion"),
        ({"min_servicio_recepcion": 4, "max_servicio_recepcion": 2}, "min_servicio_recepcion"),
        ({"n_servidores_cajas": 1}, "n_servidores_cajas"),
        ({"reparticion": "inventada"}, "reparticion"),
        ({"medias_servicio_cajas": (5,)}, "medias_servicio_cajas"),
        ({"media_servicio_cajas": 0}, "media_servicio_cajas"),
    ],
)
def test_06_parametros_invalidos_lanzan_value_error(kwargs, campo):
    with pytest.raises(ValueError, match=campo):
        _construir_06(**kwargs)


def test_06_estacion_inestable_lanza_value_error():
    # Recepción inestable: λ=30/h, uniforme [1, 3] (media=2), c=1 -> ρ = 1.0
    with pytest.raises(ValueError, match="inestable en la estación 'recepcion'"):
        _construir_06(lambda_por_hora=30)

    # Cajas inestable: λ=30/h, medias (5, 6) (media=5.5), c=2 -> ρ = 1.375
    with pytest.raises(ValueError, match="inestable en la estación 'cajas'"):
        _construir_06(lambda_por_hora=30, n_servidores_recepcion=2)


def test_06_corre_en_el_motor():
    salida = simular(_construir_06())
    clientes = salida["resultado"]["eventos_clientes"]
    assert clientes
    assert len(clientes[0]["paradas"]) == 2