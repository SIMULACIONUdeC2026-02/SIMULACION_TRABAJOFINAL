"""Pruebas de la vista previa del sistema (src/estilo.py · esquema_sistema)."""
import json

import pytest

from src.config import validar_config
from src.estilo import _niveles, esquema_sistema
from src.app import DIRECTORIO_EJEMPLOS

EJEMPLOS = sorted(DIRECTORIO_EJEMPLOS.glob("*.json"))


def _exponencial(media):
    return {"tipo": "exponencial", "media": media}


def _config_ramificada():
    """recepcion → caja (0.7) o asesoria (0.3); asesoria → caja. Asesoria tiene 8 servidores."""
    return {
        "simulacion": {
            "metodo": "secuencial", "duracion_minutos": 480, "semilla": 1,
            "llegada": {"distribucion": "poisson", "lambda_por_hora": 30},
            "estacion_entrada": "recepcion",
        },
        "estaciones": [
            {"id": "recepcion",
             "servidores": [{"id": f"s{i}", "servicio": _exponencial(1)} for i in (1, 2)],
             "colas": {"tipo": "unica", "cantidad": 1},
             "salidas": [{"hacia": "caja", "probabilidad": 0.7},
                         {"hacia": "asesoria", "probabilidad": 0.3}]},
            {"id": "asesoria",
             "servidores": [{"id": f"s{i}", "servicio": _exponencial(5)} for i in range(1, 9)],
             "colas": {"tipo": "unica", "cantidad": 1},
             "salidas": [{"hacia": "caja", "probabilidad": 1.0}]},
            {"id": "caja",
             "servidores": [{"id": "s1", "servicio": {"tipo": "uniforme", "min": 1, "max": 3}}],
             "colas": {"tipo": "multiple", "cantidad": 2, "reparticion": "aleatoria"}},
        ],
    }


@pytest.mark.parametrize("ruta", EJEMPLOS, ids=lambda ruta: ruta.stem)
def test_vista_previa_dibuja_cada_ejemplo(ruta):
    config = json.loads(ruta.read_text(encoding="utf-8"))
    svg = esquema_sistema(config)

    assert svg.startswith("<svg") and svg.endswith("</svg>")
    for estacion in config["estaciones"]:
        assert estacion["id"] in svg
    lam = config["simulacion"]["llegada"]["lambda_por_hora"]
    assert f"λ = {lam:g}/h" in svg
    servidores = sum(min(len(e["servidores"]), 6) for e in config["estaciones"])
    assert svg.count("class='srv'") == servidores
    if config["simulacion"]["metodo"] == "secuencial":
        assert "p = 1" in svg


def test_vista_previa_muestra_preferenciales_y_reparticion():
    preferencial = json.loads((DIRECTORIO_EJEMPLOS / "03_paralelo_preferencial.json").read_text())
    multiples = json.loads((DIRECTORIO_EJEMPLOS / "02_paralelo_colas_multiples.json").read_text())

    assert "preferencial" in esquema_sistema(preferencial)
    assert "round_robin" in esquema_sistema(multiples)


def test_niveles_ponen_cada_estacion_despues_de_las_que_la_alimentan():
    config = _config_ramificada()
    assert validar_config(config) == []
    assert _niveles(config) == {"recepcion": 0, "asesoria": 1, "caja": 2}


def test_vista_previa_ramificada_muestra_probabilidades_y_limita_servidores():
    svg = esquema_sistema(_config_ramificada())

    assert "p = 0.7" in svg and "p = 0.3" in svg
    assert "+2" in svg                      # 8 servidores: se dibujan 6 y se anota el resto
    assert svg.count("class='srv'") == 2 + 6 + 1
    assert "unif. 1–3" in svg


def test_vista_previa_escapa_los_nombres():
    config = _config_ramificada()
    config["estaciones"][2]["id"] = "caja<b>"
    config["estaciones"][0]["salidas"][0]["hacia"] = "caja<b>"
    config["estaciones"][1]["salidas"][0]["hacia"] = "caja<b>"

    svg = esquema_sistema(config)
    assert "caja&lt;b&gt;" in svg and "caja<b>" not in svg
