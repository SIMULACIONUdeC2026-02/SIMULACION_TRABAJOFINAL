"""Pruebas de las variantes 02 y 04: método paralelo con colas múltiples.

Responsables: Equipo 2 (Topologías).
La comparación con examples/configs_ejemplo/02_paralelo_colas_multiples.json y
04_paralelo_servidor_unico.json ya la cubre
test_variante_por_defecto_coincide_con_su_ejemplo en tests/test_topologias.py;
aquí se prueban parámetros, errores, estabilidad y ejecución en el motor.
"""
import pytest

from src.config import validar_config
from src.engine import simular
from src.topologias import construir_config

METODO = "paralelo"
VARIANTE_MULTIPLES = "colas_multiples_multiples_servidores"
VARIANTE_SERVIDOR_UNICO = "colas_multiples_servidor_unico"


def _construir_multiples(**parametros) -> dict:
    """Atajo para construir la config de la variante 02."""
    return construir_config(METODO, VARIANTE_MULTIPLES, **parametros)


def _construir_servidor_unico(**parametros) -> dict:
    """Atajo para construir la config de la variante 04."""
    return construir_config(METODO, VARIANTE_SERVIDOR_UNICO, **parametros)


# ==========================================================================
# Variante 02: paralelo, colas múltiples, múltiples servidores
# ==========================================================================

def test_02_parametros_cambiados_generan_config_valida():
    """Con 4 servidores, 4 colas y reparto 'mas_corta' la config es válida."""
    config = _construir_multiples(
        n_servidores=4,
        n_colas=4,
        media_servicio=3,
        reparticion="mas_corta",
        duracion_minutos=240,
        semilla=99,
    )
    errores = validar_config(config)
    assert errores == [], f"Errores de validación: {errores}"

    estacion = config["estaciones"][0]
    assert [s["id"] for s in estacion["servidores"]] == ["s1", "s2", "s3", "s4"]
    assert estacion["colas"] == {
        "tipo": "multiple",
        "cantidad": 4,
        "reparticion": "mas_corta",
    }
    assert config["simulacion"]["duracion_minutos"] == 240
    assert config["simulacion"]["semilla"] == 99


@pytest.mark.parametrize("reparticion", ["round_robin", "mas_corta", "aleatoria"])
def test_02_todas_las_reparticiones_validas(reparticion):
    """Acepta las tres políticas de repartición soportadas por el contrato."""
    config = _construir_multiples(reparticion=reparticion)
    assert validar_config(config) == []
    assert config["estaciones"][0]["colas"]["reparticion"] == reparticion


@pytest.mark.parametrize("valor", [0, 1, -2, 2.5, True])
def test_02_n_servidores_invalido_lanza_value_error(valor):
    """n_servidores debe ser un entero >= 2."""
    with pytest.raises(ValueError, match="n_servidores"):
        _construir_multiples(n_servidores=valor)


@pytest.mark.parametrize("valor", [0, 1, -1, 3.5, False])
def test_02_n_colas_invalido_lanza_value_error(valor):
    """n_colas debe ser un entero >= 2."""
    with pytest.raises(ValueError, match="n_colas"):
        _construir_multiples(n_colas=valor)


@pytest.mark.parametrize("n_servidores,n_colas", [(3, 2), (2, 3), (4, 2)])
def test_02_n_colas_distinto_de_n_servidores_lanza_value_error(n_servidores, n_colas):
    """En colas múltiples con múltiples servidores debe haber una cola por servidor."""
    with pytest.raises(ValueError, match="n_colas"):
        _construir_multiples(n_servidores=n_servidores, n_colas=n_colas)


@pytest.mark.parametrize("valor", ["fifo", "", None, 123])
def test_02_reparticion_invalida_lanza_value_error(valor):
    """reparticion debe ser 'round_robin', 'mas_corta' o 'aleatoria'."""
    with pytest.raises(ValueError, match="reparticion"):
        _construir_multiples(reparticion=valor)


@pytest.mark.parametrize("nombre", ["lambda_por_hora", "media_servicio", "duracion_minutos"])
@pytest.mark.parametrize("valor", [0, -5, float("nan"), float("inf")])
def test_02_numeros_positivos_invalidos_lanzan_value_error(nombre, valor):
    """lambda_por_hora, media_servicio y duracion_minutos deben ser > 0."""
    with pytest.raises(ValueError, match=nombre):
        _construir_multiples(**{nombre: valor})


@pytest.mark.parametrize("valor", [1.5, "42", None, True])
def test_02_semilla_invalida_lanza_value_error(valor):
    """semilla debe ser un entero."""
    with pytest.raises(ValueError, match="semilla"):
        _construir_multiples(semilla=valor)


def test_02_sistema_inestable_lanza_value_error():
    """λ=60/h, media=4 min, c=3 → ρ = 1.33 >= 1: el sistema es inestable."""
    with pytest.raises(ValueError, match="inestable"):
        _construir_multiples(lambda_por_hora=60, media_servicio=4, n_servidores=3)


def test_02_rho_exactamente_uno_es_inestable():
    """λ=45/h, media=4 min, c=3 → ρ = 1.0 exacto, también inestable."""
    with pytest.raises(ValueError, match="inestable"):
        _construir_multiples(lambda_por_hora=45, media_servicio=4, n_servidores=3)


def test_02_config_corre_en_el_motor():
    """La config por defecto de la variante 02 corre en simular()."""
    salida = simular(_construir_multiples())
    assert "resultado" in salida
    assert len(salida["resultado"]["eventos_clientes"]) > 0


# ==========================================================================
# Variante 04: paralelo, colas múltiples, servidor único
# ==========================================================================

def test_04_parametros_cambiados_generan_config_valida():
    """Con 3 colas y reparto 'aleatoria' mantiene siempre 1 servidor."""
    config = _construir_servidor_unico(
        lambda_por_hora=30,
        n_colas=3,
        media_servicio=1.5,
        reparticion="aleatoria",
        duracion_minutos=120,
        semilla=7,
    )
    errores = validar_config(config)
    assert errores == [], f"Errores de validación: {errores}"

    estacion = config["estaciones"][0]
    assert estacion["servidores"] == [
        {"id": "s1", "servicio": {"tipo": "exponencial", "media": 1.5}}
    ]
    assert estacion["colas"] == {
        "tipo": "multiple",
        "cantidad": 3,
        "reparticion": "aleatoria",
    }


@pytest.mark.parametrize("valor", [0, 1, -3, 2.5, True])
def test_04_n_colas_invalido_lanza_value_error(valor):
    """n_colas debe ser un entero >= 2."""
    with pytest.raises(ValueError, match="n_colas"):
        _construir_servidor_unico(n_colas=valor)


@pytest.mark.parametrize("valor", ["otra", "", None, 0])
def test_04_reparticion_invalida_lanza_value_error(valor):
    """reparticion debe ser 'round_robin', 'mas_corta' o 'aleatoria'."""
    with pytest.raises(ValueError, match="reparticion"):
        _construir_servidor_unico(reparticion=valor)


def test_04_no_acepta_n_servidores():
    """La variante de servidor único no acepta n_servidores."""
    with pytest.raises(TypeError):
        _construir_servidor_unico(n_servidores=2)


def test_04_sistema_inestable_lanza_value_error():
    """λ=60/h, media=1 min, c=1 → ρ = 1.0 exacto: inestable."""
    with pytest.raises(ValueError, match="inestable"):
        _construir_servidor_unico(lambda_por_hora=60, media_servicio=1)


def test_04_config_corre_en_el_motor():
    """La config por defecto de la variante 04 corre en simular()."""
    salida = simular(_construir_servidor_unico())
    assert "resultado" in salida
    assert len(salida["resultado"]["eventos_clientes"]) > 0
