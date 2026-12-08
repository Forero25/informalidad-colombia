"""Lectura de la GEIH con archivos sintéticos que imitan el formato del DANE (CSV con ';', latin1 y coma decimal).

Los microdatos reales no se versionan, así que estas pruebas fabrican doce meses pequeños con la misma estructura.
"""
import os, sys

import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from cargar import OCUPADOS, PERSONAS, cargar

MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre",
         "Noviembre", "Diciembre"]


def escribir(raiz, n_meses=12, duplicar_persona=False):
    for i, nombre in enumerate(MESES[:n_meses], start=1):
        csv = raiz / f"{nombre} 2025" / "CSV"
        csv.mkdir(parents=True)
        ocup = {c: ["1", "1"] for c in OCUPADOS}
        ocup.update(DIRECTORIO=["0001", "0002"], MES=[str(i)] * 2, DPTO=["05", "11"], FEX_C18=["1234,5", "10,25"],
                    RAMA2D_R4=["01", "84"], OFICIO_C8=["0921", "2611"], P6430=["4", "1"], P3069=["", "9"])
        ocup["COLUMNA_QUE_SOBRA"] = ["x", "y"]
        pers = {c: ["1", "1"] for c in PERSONAS}
        pers.update(DIRECTORIO=["0001", "0002"], P3271=["2", "1"], P6040=["30", "45"])
        pers = pd.DataFrame(pers)
        if duplicar_persona:
            pers = pd.concat([pers, pers.iloc[[0]]])
        pd.DataFrame(ocup).to_csv(csv / "Ocupados.CSV", sep=";", index=False, encoding="latin1")
        pers.to_csv(csv / "Características generales, seguridad social en salud y educación.CSV", sep=";",
                    index=False, encoding="latin1")
    return raiz


def test_une_los_doce_meses_y_convierte_tipos(tmp_path):
    df = cargar(str(escribir(tmp_path)))
    assert len(df) == 24
    assert sorted(df.MES.unique()) == list(range(1, 13))
    assert set(df.columns) == set(OCUPADOS) | set(PERSONAS)          # solo las columnas pedidas
    assert df.FEX_C18.tolist()[:2] == [1234.5, 10.25]                 # coma decimal
    assert df.P3069.isna().iloc[0] and df.P3069.iloc[1] == 9          # vacío queda faltante
    assert df.P6040.tolist()[:2] == [30, 45]                          # la edad viene de Características
    # los códigos se leen como texto para no perder el cero inicial
    assert df.DPTO.tolist()[:2] == ["05", "11"]
    assert df.RAMA2D_R4.iloc[0] == "01" and df.OFICIO_C8.iloc[0] == "0921"


def test_falla_si_falta_un_mes(tmp_path):
    with pytest.raises(SystemExit, match="12 meses"):
        cargar(str(escribir(tmp_path, n_meses=11)))


def test_falla_si_una_persona_esta_repetida(tmp_path):
    with pytest.raises(pd.errors.MergeError):
        cargar(str(escribir(tmp_path, duplicar_persona=True)))
