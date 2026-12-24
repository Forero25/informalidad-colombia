"""Coherencia interna de resultados/informalidad_2025.json.

Las cifras del artículo salen de este archivo. Varias se calculan por caminos distintos en src/analisis.py
(tasas por definición, conteo de definiciones, desacuerdos con la oficial, cortes por grupo), así que deben
cuadrar entre sí. Si una edición del análisis rompe una de esas identidades, la prueba falla antes de publicar.
"""
import json, os

import pytest

RUTA = os.path.join(os.path.dirname(__file__), "..", "resultados", "informalidad_2025.json")
with open(RUTA, encoding="utf-8") as _f:
    R = json.load(_f)
DEFS = ["oficial", "pension", "salud", "tamano", "sector"]
CORTES = ["sexo", "edad", "dominio", "rama", "posicion", "dpto"]


def test_conteo_de_definiciones_suma_cien_y_cuadra_con_los_extremos():
    n = {int(k): v for k, v in R["n_definiciones"].items()}
    assert sorted(n) == list(range(6))
    assert sum(n.values()) == pytest.approx(100, abs=1e-6)
    assert n[5] == pytest.approx(R["todas"], abs=1e-9)             # informal con las cinco
    assert 100 - n[0] == pytest.approx(R["al_menos_una"], abs=1e-9)  # informal con alguna


def test_cada_tasa_queda_entre_todas_y_al_menos_una():
    for k in DEFS:
        assert R["todas"] <= R["nacional"][k] <= R["al_menos_una"], k


def test_personas_en_disputa():
    n = {int(k): v for k, v in R["n_definiciones"].items()}
    en_disputa = (100 - n[0] - n[5]) / 100 * R["ocupados_prom_miles"] / 1000
    assert R["en_disputa_millones"] == pytest.approx(en_disputa, rel=1e-9)


@pytest.mark.parametrize("b", [k for k in DEFS if k != "oficial"])
def test_desacuerdos_con_la_oficial(b):
    x = R["desacuerdo_con_oficial"][b]
    ocupados_millones = R["ocupados_prom_miles"] / 1000
    a, c = x["formal_oficial_informal_otra_millones"], x["informal_oficial_formal_otra_millones"]
    # los que cambian de categoría, en porcentaje de los ocupados
    assert 100 * (a + c) / ocupados_millones == pytest.approx(x["pct_ocupados"], rel=1e-9)
    # la diferencia de tasas es lo que entra menos lo que sale
    diferencia = R["nacional"][b] - R["nacional"]["oficial"]
    assert 100 * (a - c) / ocupados_millones == pytest.approx(diferencia, abs=1e-9)


@pytest.mark.parametrize("corte", CORTES)
def test_los_grupos_suman_el_total_y_promedian_la_tasa_nacional(corte):
    grupos = R[corte].values()
    total = sum(g["ocupados_miles"] for g in grupos)
    assert total == pytest.approx(R["ocupados_prom_miles"], rel=1e-9)
    for k in DEFS:
        ponderada = sum(g["ocupados_miles"] * g[k] for g in grupos) / total
        assert ponderada == pytest.approx(R["nacional"][k], abs=1e-6), (corte, k)


def test_promedio_mensual_cercano_al_anual():
    # el factor de expansión pondera cada mes; el promedio simple de los 12 meses no es idéntico al anual,
    # pero debe quedar muy cerca porque los ocupados cambian poco de un mes a otro
    m = R["mensual"]
    assert sorted(int(k) for k in m) == list(range(1, 13))
    for k in DEFS:
        promedio = sum(v[k] for v in m.values()) / 12
        assert promedio == pytest.approx(R["nacional"][k], abs=0.1), k
