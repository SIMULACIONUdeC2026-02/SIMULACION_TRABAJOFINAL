"""Valida el motor contra el ejercicio 5.13 del libro (M/G/3 con cola única).

Enunciado: banco con 3 cajeros, llegadas Poisson de 40 clientes/hora, una sola
cola que alimenta a todos los cajeros, servicio uniforme entre 0 y 1 minuto.
Se pide W (tiempo promedio en el sistema) y L (clientes promedio en el sistema).

Teoría:
- lambda = 40/h = 2/3 por min; E[S] = 0.5 min (mu = 2/min); cv^2 = (1/12)/(1/4) = 1/3
- a = lambda/mu = 1/3; rho por cajero = a/3 = 1/9 ≈ 0.1111
- Erlang C (M/M/3): C = 1/201 ≈ 0.00498
- Wq(M/M/3) = C / (3*mu - lambda) = 1/1072 ≈ 0.000933 min
- Allen-Cunneen (M/G/c): Wq ≈ Wq(M/M/c) * (1 + cv^2)/2 = 0.000933 * 2/3 ≈ 0.000622 min
- W = Wq + E[S] ≈ 0.5006 min (≈ 30 s)
- L = lambda * W ≈ 0.3337 ; Lq = lambda * Wq ≈ 0.0004
Como Wq y Lq son casi cero (carga muy baja), se comparan con cota absoluta.
Los promedios se calculan directo de eventos_clientes, sin usar calcular_metricas.
"""
import copy
import json
from pathlib import Path

import pytest

from src.config import validar_config
from src.contrato_salida import validar_resultado
from src.engine import ejecutar_simulacion

EJEMPLO_01 = (
    Path(__file__).resolve().parents[1]
    / "examples" / "configs_ejemplo" / "01_paralelo_cola_unica.json"
)

W_TEORICO = 0.5006     # min
L_TEORICO = 0.3337     # clientes
RHO_TEORICO = 1 / 9    # utilización por cajero
N_CAJEROS = 3


def _config_513(semilla: int) -> dict:
    """Recibe la semilla y devuelve la config del 5.13 (parte del ejemplo 01)."""
    config = copy.deepcopy(json.loads(EJEMPLO_01.read_text(encoding="utf-8")))
    config["simulacion"]["duracion_minutos"] = 200000
    config["simulacion"]["semilla"] = semilla
    config["simulacion"]["llegada"]["lambda_por_hora"] = 40
    config["estaciones"][0]["servidores"] = [
        {"id": f"s{i}", "servicio": {"tipo": "uniforme", "min": 0, "max": 1}}
        for i in range(1, N_CAJEROS + 1)
    ]
    return config


@pytest.mark.parametrize(
    "semilla", [1, 7, 42, 123, 999, 2024, 31415, 54321, 777, 12345],
)
def test_ejercicio_5_13_convergencia_teorica(semilla):
    """Con 10 semillas distintas, W, L y la utilización coinciden con la teoría (5 %)."""
    config = _config_513(semilla)
    assert validar_config(config) == []

    resultado = ejecutar_simulacion(config)
    assert validar_resultado(resultado, config) == []
    eventos = resultado["eventos_clientes"]
    duracion = resultado["duracion_total_minutos"]

    assert len(eventos) > 100000   # ~133 mil esperados (40/h * 200000/60)

    paradas = [c["paradas"][0] for c in eventos]   # una sola estación
    n = len(paradas)

    w = sum(p["tiempo_fin_servicio"] - p["tiempo_inicio_espera"] for p in paradas) / n
    wq = sum(p["tiempo_inicio_servicio"] - p["tiempo_inicio_espera"] for p in paradas) / n
    servicio_total = sum(p["tiempo_fin_servicio"] - p["tiempo_inicio_servicio"] for p in paradas)

    lam_efectiva = n / duracion
    l_sistema = lam_efectiva * w
    lq = lam_efectiva * wq
    rho = servicio_total / (N_CAJEROS * duracion)

    assert w == pytest.approx(W_TEORICO, rel=0.05)
    assert l_sistema == pytest.approx(L_TEORICO, rel=0.05)
    assert rho == pytest.approx(RHO_TEORICO, rel=0.05)

    # Cola casi inexistente: cota absoluta (el valor teórico es ~0.0006 min)
    assert 0 <= wq < 0.002
    assert 0 <= lq < 0.002