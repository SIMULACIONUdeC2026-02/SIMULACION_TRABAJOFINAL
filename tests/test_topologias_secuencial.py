"""Pruebas de las variantes 05, 06, 07 y 08: método secuencial.

Responsables: Equipo 2 (Topologías).
La comparación con 05_secuencial_cola_unica.json,
06_secuencial_colas_multiples.json, 07_secuencial_preferencial.json y
08_secuencial_servidor_unico.json ya la cubre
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


# ==========================================================================
# Variante 07: secuencial con clientes preferenciales
# ==========================================================================

def _construir_07(**parametros) -> dict:
    return construir_config(
        "secuencial",
        "colas_multiples_preferencial_multiples_servidores",
        **parametros,
    )


def test_07_parametros_cambiados_generan_config_valida():
    config = _construir_07(
        lambda_por_hora=20,
        n_servidores_triaje=2,
        media_servicio_triaje=2,
        n_servidores_especialistas=3,
        media_servicio_especialistas=5,
        proporcion_preferenciales=0.4,
        semilla=99,
    )
    assert validar_config(config) == []
    assert config["simulacion"]["clientes_preferenciales"] == {"proporcion": 0.4}
    assert [s["id"] for s in config["estaciones"][0]["servidores"]] == ["t1", "t2"]
    assert [s["id"] for s in config["estaciones"][1]["servidores"]] == ["e1", "e2", "e3"]
    assert config["estaciones"][1]["colas"] == {"tipo": "preferencial", "cantidad": 2}


@pytest.mark.parametrize(
    "kwargs,campo",
    [
        ({"lambda_por_hora": 0}, "lambda_por_hora"),
        ({"lambda_por_hora": -5}, "lambda_por_hora"),
        ({"n_servidores_triaje": 0}, "n_servidores_triaje"),
        ({"n_servidores_triaje": True}, "n_servidores_triaje"),
        ({"media_servicio_triaje": 0}, "media_servicio_triaje"),
        ({"n_servidores_especialistas": 0}, "n_servidores_especialistas"),
        ({"media_servicio_especialistas": -2}, "media_servicio_especialistas"),
        ({"proporcion_preferenciales": 0}, "proporcion_preferenciales"),
        ({"proporcion_preferenciales": 1}, "proporcion_preferenciales"),
        ({"proporcion_preferenciales": -0.2}, "proporcion_preferenciales"),
        ({"proporcion_preferenciales": "0.3"}, "proporcion_preferenciales"),
        ({"duracion_minutos": 0}, "duracion_minutos"),
        ({"semilla": 1.5}, "semilla"),
    ],
)
def test_07_parametros_invalidos_lanzan_value_error(kwargs, campo):
    with pytest.raises(ValueError, match=campo):
        _construir_07(**kwargs)


def test_07_parametro_desconocido_lanza_type_error():
    with pytest.raises(TypeError):
        _construir_07(parametro_inventado=1)


def test_07_estacion_inestable_lanza_value_error():
    # Triaje inestable: λ=30/h, media=2 min, c=1 -> ρ = 1.0
    with pytest.raises(ValueError, match="inestable en la estación 'triaje'"):
        _construir_07(lambda_por_hora=30, n_servidores_triaje=1, media_servicio_triaje=2)

    # Especialistas inestable: λ=24/h, media=5 min, c=2 -> ρ = 1.0
    with pytest.raises(ValueError, match="inestable en la estación 'especialistas'"):
        _construir_07(
            lambda_por_hora=24,
            n_servidores_triaje=2,
            n_servidores_especialistas=2,
            media_servicio_especialistas=5,
        )


def test_07_corre_en_el_motor():
    salida = simular(_construir_07())
    clientes = salida["resultado"]["eventos_clientes"]
    assert clientes
    assert len(clientes[0]["paradas"]) == 2
    assert any(c["es_preferencial"] is True for c in clientes)


# ==========================================================================
# Variante 08: secuencial con colas múltiples y servidor único
# ==========================================================================

def _construir_08(**parametros) -> dict:
    return construir_config("secuencial", "colas_multiples_servidor_unico", **parametros)


def test_08_parametros_cambiados_generan_config_valida():
    config = _construir_08(
        lambda_por_hora=12,
        n_servidores_filtro=2,
        media_servicio_filtro=1.5,
        n_colas_taquilla=4,
        min_servicio_taquilla=1,
        max_servicio_taquilla=3,
        reparticion="mas_corta",
        semilla=101,
    )
    assert validar_config(config) == []
    assert [s["id"] for s in config["estaciones"][0]["servidores"]] == ["f1", "f2"]
    taquilla = config["estaciones"][1]
    assert [s["id"] for s in taquilla["servidores"]] == ["s_unico"]
    assert taquilla["colas"] == {
        "tipo": "multiple",
        "cantidad": 4,
        "reparticion": "mas_corta",
    }


@pytest.mark.parametrize(
    "kwargs,campo",
    [
        ({"lambda_por_hora": 0}, "lambda_por_hora"),
        ({"n_servidores_filtro": 0}, "n_servidores_filtro"),
        ({"n_servidores_filtro": True}, "n_servidores_filtro"),
        ({"media_servicio_filtro": 0}, "media_servicio_filtro"),
        ({"n_colas_taquilla": 1}, "n_colas_taquilla"),
        ({"n_colas_taquilla": 2.5}, "n_colas_taquilla"),
        ({"min_servicio_taquilla": -1}, "min_servicio_taquilla"),
        ({"max_servicio_taquilla": 0}, "max_servicio_taquilla"),
        ({"min_servicio_taquilla": 4, "max_servicio_taquilla": 2}, "min_servicio_taquilla"),
        ({"reparticion": "inventada"}, "reparticion"),
        ({"duracion_minutos": 0}, "duracion_minutos"),
        ({"semilla": "88"}, "semilla"),
    ],
)
def test_08_parametros_invalidos_lanzan_value_error(kwargs, campo):
    with pytest.raises(ValueError, match=campo):
        _construir_08(**kwargs)


def test_08_parametro_desconocido_lanza_type_error():
    with pytest.raises(TypeError):
        _construir_08(n_servidores_taquilla=2)


def test_08_estacion_inestable_lanza_value_error():
    # Filtro inestable: λ=60/h, media=1 min, c=1 -> ρ = 1.0
    with pytest.raises(ValueError, match="inestable en la estación 'filtro'"):
        _construir_08(lambda_por_hora=60, n_servidores_filtro=1, media_servicio_filtro=1)

    # Taquilla inestable: λ=20/h, uniforme [2, 4] (media=3), c=1 -> ρ = 1.0
    with pytest.raises(ValueError, match="inestable en la estación 'taquilla'"):
        _construir_08(lambda_por_hora=20, n_servidores_filtro=2)


def test_08_corre_en_el_motor():
    salida = simular(_construir_08())
    clientes = salida["resultado"]["eventos_clientes"]
    assert clientes
    assert len(clientes[0]["paradas"]) == 2