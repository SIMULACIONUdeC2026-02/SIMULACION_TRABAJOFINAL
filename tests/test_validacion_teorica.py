"""Validación de las métricas contra teoría de colas (Issue #18).

Responsables: Equipo 3 (Métricas).

Corre los ejercicios del curso con simular(config), el mismo recorrido que usa
la interfaz (motor + calcular_metricas), durante 200 000 minutos, y compara las
métricas con los valores teóricos del estado estable. Las configuraciones están
en examples/validacion/ y la tabla de resultados en docs/metricas.md.

Fórmulas (λ y tiempos en minutos):
- M/M/1:  Lq = ρ² / (1 - ρ), con ρ = λ · E[S]
- M/G/1:  Lq = (λ² · Var[S] + ρ²) / (2 · (1 - ρ))      (Pollaczek-Khinchine)
- Little: Wq = Lq / λ,  W = Wq + E[S],  L = λ · W
"""
import json
from pathlib import Path

import pytest

from src.engine import simular

CARPETA = Path(__file__).resolve().parents[1] / "examples" / "validacion_ex_libro"


def _simular(nombre: str) -> dict:
    """Corre un ejercicio de examples/validacion/ y devuelve el resultado completo."""
    config = json.loads((CARPETA / nombre).read_text(encoding="utf-8"))
    return simular(config)["resultado"]


def _lq_mm1(lam: float, media: float) -> float:
    """Clientes promedio en cola de una M/M/1."""
    rho = lam * media
    return rho ** 2 / (1 - rho)


def _lq_mg1(lam: float, media: float, varianza: float) -> float:
    """Clientes promedio en cola de una M/G/1 (fórmula de Pollaczek-Khinchine)."""
    rho = lam * media
    return (lam ** 2 * varianza + rho ** 2) / (2 * (1 - rho))


# --------------------------------------------------------------------------
# Ejercicio 5.12: dos estaciones en serie, λ = 20 clientes/hora
#   estación 1: M/M/1, servicio exponencial de media 2 min    -> ρ1 = 2/3
#   estación 2: M/G/1, servicio uniforme entre 1 y 2 min      -> ρ2 = 1/2
# Por ser Poisson, las salidas de la estación 1 (M/M/1) también son Poisson
# con la misma λ, así que cada estación se analiza por separado.
# --------------------------------------------------------------------------

LAMBDA_512 = 20 / 60
LQ1 = _lq_mm1(LAMBDA_512, 2)                  # 4/3
LQ2 = _lq_mg1(LAMBDA_512, 1.5, (2 - 1) ** 2 / 12)   # 7/27
WQ1 = LQ1 / LAMBDA_512                        # 4 min
WQ2 = LQ2 / LAMBDA_512                        # 7/9 min
W_512 = WQ1 + 2 + WQ2 + 1.5                   # 41/18 + 6 ≈ 8.2778 min


@pytest.fixture(scope="module")
def ejercicio_512():
    return _simular("ejercicio_5_12.json")


def test_5_12_teoria_coincide_con_los_valores_del_engine():
    """Los mismos valores que dejó Engine en tests/test_engine.py."""
    assert LQ1 == pytest.approx(4 / 3)
    assert LQ2 == pytest.approx(7 / 27)
    assert W_512 == pytest.approx(8.2778, abs=1e-4)


@pytest.mark.parametrize("estacion, esperado", [("estacion_1", LQ1), ("estacion_2", LQ2)])
def test_5_12_longitud_promedio_de_cola(ejercicio_512, estacion, esperado):
    datos = ejercicio_512["metricas"]["por_estacion"][estacion]
    assert datos["longitud_promedio_cola"] == pytest.approx(esperado, rel=0.07)
    assert datos["por_cola"]["cola_1"]["longitud_promedio"] == datos["longitud_promedio_cola"]


@pytest.mark.parametrize("estacion, esperado", [("estacion_1", WQ1), ("estacion_2", WQ2)])
def test_5_12_espera_promedio_en_cola(ejercicio_512, estacion, esperado):
    datos = ejercicio_512["metricas"]["por_estacion"][estacion]
    assert datos["tiempo_promedio_espera_cola"] == pytest.approx(esperado, rel=0.07)


@pytest.mark.parametrize("estacion, media, rho", [("estacion_1", 2, 2 / 3),
                                                  ("estacion_2", 1.5, 1 / 2)])
def test_5_12_atencion_y_utilizacion(ejercicio_512, estacion, media, rho):
    datos = ejercicio_512["metricas"]["por_estacion"][estacion]
    assert datos["tiempo_promedio_atencion"] == pytest.approx(media, rel=0.02)
    assert datos["por_servidor"]["servidor_1"]["utilizacion"] == pytest.approx(rho, rel=0.03)


def test_5_12_sistema_completo(ejercicio_512):
    sistema = ejercicio_512["metricas"]["sistema_completo"]
    assert sistema["tiempo_promedio_en_sistema"] == pytest.approx(W_512, rel=0.05)
    assert sistema["clientes_promedio_en_sistema"] == pytest.approx(LAMBDA_512 * W_512, rel=0.05)


def test_5_12_la_cola_mayor_es_la_de_la_estacion_1(ejercicio_512):
    por_estacion = ejercicio_512["metricas"]["por_estacion"]
    assert (por_estacion["estacion_1"]["longitud_promedio_cola"]
            > por_estacion["estacion_2"]["longitud_promedio_cola"])


@pytest.mark.parametrize("estacion", ["estacion_1", "estacion_2"])
def test_5_12_little_en_la_cola(ejercicio_512, estacion):
    """Lq (integrando en el tiempo) = λ efectiva · Wq, porque todos terminan antes de T."""
    datos = ejercicio_512["metricas"]["por_estacion"][estacion]
    lam_efectiva = len(ejercicio_512["eventos_clientes"]) / ejercicio_512["duracion_total_minutos"]
    assert datos["longitud_promedio_cola"] == pytest.approx(
        lam_efectiva * datos["tiempo_promedio_espera_cola"])
