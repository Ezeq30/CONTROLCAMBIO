# -*- coding: utf-8 -*-
"""Palermo: detector (Oficial vs San Isidro) y PDF de pozos (formato nuevo)."""

import copy
from pathlib import Path

import pytest

from controlcomparador.comparators.palermo import comparar_palermo
from controlcomparador.detector import _clasificar_pdf
from controlcomparador.parsers.pdf import leer_palermo_desde_pdf

FIXTURES = Path(__file__).parent / "fixtures"
POZOS = FIXTURES / "palermo_pozos_31oct_2nov.pdf"
OFICIAL = FIXTURES / "palermo_programa_oficial_94.pdf"
REPORTE = FIXTURES / "reporte_palermo_94.txt"
PDFS_SAN_ISIDRO = [
    "programa_oficial_si_8250.pdf",
    "programa_oficial_si_8269.pdf",
    "programa_oficial_si_sabado_17.pdf",
    "tela_reporte_programa_oficial_si.pdf",
]

requiere_fixtures = pytest.mark.skipif(
    not (POZOS.exists() and OFICIAL.exists() and REPORTE.exists()),
    reason="fixtures de Palermo ausentes",
)


@requiere_fixtures
class TestDetectorPalermo:
    def test_programa_oficial_palermo_no_es_san_isidro(self):
        """Dice 'PROGRAMA OFICIAL' como San Isidro; 'APUESTAS A' lo identifica."""
        assert _clasificar_pdf(OFICIAL) == "palermo_oficial"

    def test_pdf_de_pozos_es_bases_palermo(self):
        assert _clasificar_pdf(POZOS) == "palermo_bases"

    @pytest.mark.parametrize("nombre", PDFS_SAN_ISIDRO)
    def test_pdfs_san_isidro_siguen_en_san_isidro(self, nombre):
        ruta = FIXTURES / nombre
        if not ruta.exists():
            pytest.skip(f"{nombre} ausente")
        assert _clasificar_pdf(ruta) == "san_isidro"


@requiere_fixtures
class TestParserPozos:
    def test_fechas_una_por_pagina(self):
        datos = leer_palermo_desde_pdf(POZOS)
        assert datos["formato"] == "pozos"
        assert datos["fechas"] == ["31/10/2026", "02/11/2026"]

    def test_montos_reunion_2_de_noviembre(self):
        aps = leer_palermo_desde_pdf(POZOS)["apuestas_por_fecha"]["02/11/2026"]
        assert aps[1] == {"QTN": 2000.0}
        assert aps[2] == {"CAD": 1000.0}
        assert aps[12] == {"QTN": 2000.0}
        assert aps[13] == {"TPL": 2000.0}
        assert aps[14] == {"DOB": 2000.0}
        assert aps[15] == {"CUA": 1000.0, "IMP": 2000.0}


@requiere_fixtures
class TestComparacionPozos:
    def test_lo_que_el_pozo_no_lista_no_es_error(self):
        coincide, diferencias, *_ = comparar_palermo(POZOS, REPORTE, fecha_objetivo="02/11/2026")
        assert coincide, diferencias

    def test_base_distinta_es_error(self):
        datos = copy.deepcopy(leer_palermo_desde_pdf(POZOS))
        datos["apuestas_por_fecha"]["02/11/2026"][14]["DOB"] = 1000.0
        coincide, diferencias, *_ = comparar_palermo(
            POZOS, REPORTE, fecha_objetivo="02/11/2026", datos_pdf=datos,
        )
        assert not coincide
        assert any("Carrera 14" in d and "DOB" in d for d in diferencias)

    def test_apuesta_del_pozo_faltante_en_reporte_es_error(self):
        datos = copy.deepcopy(leer_palermo_desde_pdf(POZOS))
        datos["apuestas_por_fecha"]["02/11/2026"][3]["CAD"] = 1000.0
        coincide, diferencias, *_ = comparar_palermo(
            POZOS, REPORTE, fecha_objetivo="02/11/2026", datos_pdf=datos,
        )
        assert not coincide
        assert any("Carrera 3" in d and "CAD" in d for d in diferencias)

    def test_formato_viejo_sigue_marcando_lo_que_falta_en_bases(self):
        datos = copy.deepcopy(leer_palermo_desde_pdf(POZOS))
        datos.pop("formato")
        coincide, diferencias, *_ = comparar_palermo(
            POZOS, REPORTE, fecha_objetivo="02/11/2026", datos_pdf=datos,
        )
        assert not coincide
        assert any("presentes en reporte pero no en PDF de Palermo" in d for d in diferencias)
