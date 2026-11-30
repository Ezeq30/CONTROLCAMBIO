# -*- coding: utf-8 -*-

from pathlib import Path

from controlcomparador.control_xml import controlar_xml
from controlcomparador.control_xml.parsers.base import _dorsales_faltantes

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "control_xml"


def test_dorsales_faltantes_c13_sin_ocho():
    assert _dorsales_faltantes([1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13]) == [8]


def test_dorsales_faltantes_sin_numeros():
    assert _dorsales_faltantes([]) == []


def test_dorsales_faltantes_completo():
    assert _dorsales_faltantes([1, 2, 3]) == []


def test_parser_hsi_fixture():
    ruta = FIXTURES / "ARG_HSI_sample.xml"
    resultado = controlar_xml(ruta)
    assert resultado.hipodromo == "Hipódromo de San Isidro"
    assert resultado.fecha == "03/07/2026"
    assert resultado.carreras == [(1, 3), (2, 2)]
    assert resultado.avisos == ["Carrera 1: faltan dorsales 3"]


def test_parser_hsi_archivo_real_si_existe():
    ruta = Path(r"c:\Users\cdiaz\Downloads\ARG_HSI_20260703.xml")
    if not ruta.is_file():
        return
    resultado = controlar_xml(ruta)
    assert len(resultado.carreras) == 11
    assert all(cab > 0 for _, cab in resultado.carreras)


def test_parser_hsi_20261202_carrera_13_falta_ocho():
    ruta = FIXTURES / "ARG_HSI_20261202.xml"
    resultado = controlar_xml(ruta)
    assert (13, 12) in resultado.carreras
    assert "Carrera 13: faltan dorsales 8" in resultado.avisos
