# -*- coding: utf-8 -*-
"""Conteo de caballos del REPORTE PROGRAMA OFICIAL (una carrera por página)."""

from pathlib import Path

import pytest

from controlcomparador.parsers.pdf import (
    _caballos_bloque_programa_oficial,
    normalizar_desde_lista_apuestas,
    obtener_apuestas_por_carrera,
)

FIXTURE_8250 = Path(__file__).parent / "fixtures" / "programa_oficial_si_8250.pdf"
FIXTURE_8269 = Path(__file__).parent / "fixtures" / "programa_oficial_si_8269.pdf"
FIXTURE_SABADO_17 = Path(__file__).parent / "fixtures" / "programa_oficial_si_sabado_17.pdf"
FIXTURE_8404 = Path(__file__).parent / "fixtures" / "programa_oficial_si_8404.pdf"
FIXTURE_113 = Path(__file__).parent / "fixtures" / "programa_oficial_si_reunion_113.pdf"


def _grilla(n: int) -> list[str]:
    return [
        f"STUD X{i} (AR) 1SI-2SI-3SI {i:02d} CABALLO{i} JOCKEY{i} ENTRENADOR{i} Z - 5 - PADRE - MADRE"
        for i in range(1, n + 1)
    ]


def _grilla_sm(n: int, *, stud_tramo20_en: int | None = None) -> list[str]:
    """Grilla de clásico G1: s/m en lugar de dorsal numérico."""
    out = []
    for i in range(1, n + 1):
        if stud_tramo20_en == i:
            stud = "TRAMO 20 (SDE)"
        else:
            stud = f"STUD X{i} (AR)"
        out.append(
            f"{stud} 1SI-2SI-3SI s/mCABALLO{i} JOCKEY{i} ENTRENADOR{i} Z - 5 - PADRE - MADRE"
        )
    return out


def _chaquetillas(nums: list[int]) -> str:
    return "CHAQUETILLAS: " + " ".join(f"- {n:02d} - azul,g.bca." for n in nums)


def _chaquetillas_sm(n: int) -> str:
    return "CHAQUETILLAS: " + " ".join("- s/m - azul,g.bca." for _ in range(n))


class TestCaballosPagina:
    def test_chaquetillas_completo(self):
        lineas = ["16:45 hs", *_grilla(7), "SUPLENTES", _chaquetillas(list(range(1, 8))),
                  "7a CLÁSICO RESUELLO", "APUESTAS", "Exacta $2.000"]
        assert _caballos_bloque_programa_oficial(lineas) == 7

    def test_chaquetillas_en_varias_lineas(self):
        lineas = [
            *_grilla(9),
            "SUPLENTES",
            _chaquetillas([1, 2, 3, 4, 5]),
            "- 06 - oro - 07 - verde - 08 - neg. - 09 - bca.",
            "1a PREMIO EJEMPLO",
        ]
        assert _caballos_bloque_programa_oficial(lineas) == 9

    def test_chaquetillas_cortada_entre_guion_y_dorsal(self):
        """pypdf corta '... verde -' / '15 - s/a' (C5 y C11 del PDF 8269)."""
        lineas = [
            *_grilla(15),
            "SUPLENTES",
            _chaquetillas(list(range(1, 15))) + " - verde y col. visera verde -",
            "15 - s/a",
            "5a PREMIO BAMB CRAF 2022",
        ]
        assert _caballos_bloque_programa_oficial(lineas) == 15

    def test_chaquetillas_cola_fuera_del_bloque_completa_con_grilla(self):
        """pypdf deja '- 15 - s/a - 16 - ...' fuera del bloque (C15 del sábado 17/10)."""
        lineas = [*_grilla(16), "SUPLENTES", _chaquetillas(list(range(1, 15)))]
        assert _caballos_bloque_programa_oficial(lineas) == 16

    def test_completar_con_grilla_no_suma_suplentes(self):
        lineas = [
            *_grilla(10),
            "SUPLENTES",
            "STUD S (AR) 1SI 11 SUPLENTE ONCE JOCKEY ENTRENADOR",
            "STUD S (AR) 1SI 12 SUPLENTE DOCE JOCKEY ENTRENADOR",
            _chaquetillas(list(range(1, 11))),
        ]
        assert _caballos_bloque_programa_oficial(lineas) == 10

    def test_completar_con_grilla_frena_en_el_primer_hueco(self):
        lineas = [
            *_grilla(9),
            "STUD Z (AR) 1SI 20 FALSO POSITIVO JOCKEY",
            "SUPLENTES",
            _chaquetillas(list(range(1, 9))),
        ]
        assert _caballos_bloque_programa_oficial(lineas) == 9

    def test_stud_con_numero_no_suma_dorsal_falso(self):
        """'STUD 13HK' no es dorsal 13 (C4 del PDF 8404: contaba 13 en vez de 12)."""
        lineas = [
            *_grilla(12),
            "STUD 13HK (LP)Debuta 11 ESPIONAJE PEREYRA WILLIAM",
            "SUPLENTES",
            _chaquetillas(list(range(1, 13))),
        ]
        assert _caballos_bloque_programa_oficial(lineas) == 12

    def test_chaquetillas_gana_si_grilla_pierde_dorsales(self):
        """pypdf pega dorsales a otros tokens: la grilla no los ve, CHAQUETILLAS sí."""
        lineas = [
            "STUD AAA01CABALLOPEGADO",
            "STUD BBB02CABALLOPEGADO",
            "SUPLENTES",
            _chaquetillas(list(range(1, 10))),
        ]
        assert _caballos_bloque_programa_oficial(lineas) == 9

    def test_suplentes_con_dorsal_mayor_no_cuentan(self):
        lineas = [
            *_grilla(7),
            "SUPLENTES",
            "STUD S (AR) 1SI 08 SUPLENTE OCHO JOCKEY ENTRENADOR",
            _chaquetillas(list(range(1, 9))),
        ]
        assert _caballos_bloque_programa_oficial(lineas) == 7

    def test_suplentes_numerados_desde_01_no_pisan_titulares(self):
        lineas = [
            *_grilla(8),
            "SUPLENTES",
            "STUD S (AR) 1SI 01 RICHARD JOCKEY ENTRENADOR",
            "STUD S (AR) 1SI 02 MUST NOT JOCKEY ENTRENADOR",
            _chaquetillas(list(range(1, 9))),
        ]
        assert _caballos_bloque_programa_oficial(lineas) == 8

    def test_sin_chaquetillas_usa_grilla(self):
        lineas = [*_grilla(6), "SUPLENTES", "STUD S (AR) 1SI 07 SUPLENTE JOCKEY"]
        assert _caballos_bloque_programa_oficial(lineas) == 6

    def test_dorsal_pegado_a_ultimas(self):
        lineas = [
            "LAS 3 SEMILLAS (SR)4AR-1AR-2SI-0AR01 ANA DE ARMAS LARREA FRUTOS",
            "LA AGUADA (VM) 1LP-1LP-1LP 02 WANDA VILLAGRA JUAN CRUZ",
        ]
        assert _caballos_bloque_programa_oficial(lineas) == 2

    def test_pagina_sin_caballos(self):
        assert _caballos_bloque_programa_oficial(["APUESTAS", "Exacta $2.000"]) is None

    def test_sm_segunda_hoja_hasta_suplentes_ignora_tramo_20(self):
        """2ª hoja sigue titulares; corta en SUPLENTES; TRAMO 20 no es dorsal 20."""
        lineas = [
            "STUD 4 ÚLTIMAS CABALLO JOCKEY ENTRENADOR",
            *_grilla_sm(20, stud_tramo20_en=19),
            "STUD 4 ÚLTIMAS CABALLO RAT JOCKEY ENTRENADOR",
            "FLO-MA LO (SR) 1SI s/mEL RIEL JOCKEY",
            "MACONDO (AR) 1SI s/mFOX EMBRUJADO JOCKEY",
            "CHAJARI (GG) 1SI s/mLE CORNETTE JOCKEY",
            "SUPLENTES",
            "STUD S 1SI s/mNO_CUENTA JOCKEY",
            _chaquetillas_sm(30),
        ]
        assert _caballos_bloque_programa_oficial(lineas) == 23

    def test_sm_corta_en_suplentes_no_sube_por_tramo_20(self):
        lineas = [
            "STUD 4 ÚLTIMAS CABALLO JOCKEY ENTRENADOR",
            *_grilla_sm(18, stud_tramo20_en=12),
            "STUD 4 ÚLTIMAS CABALLO RAT JOCKEY ENTRENADOR",
            "STUD S 1SI s/mCONTINUA JOCKEY",
            "SUPLENTES",
            "STUD S 1SI s/mSUPLENTE_NO JOCKEY",
            _chaquetillas_sm(25),
        ]
        assert _caballos_bloque_programa_oficial(lineas) == 19

    def test_sm_no_rompe_conteo_numerico(self):
        """Con dorsales NN en CHAQUETILLAS sigue valiendo el máximo numérico."""
        lineas = [
            *_grilla(10),
            "SUPLENTES",
            _chaquetillas(list(range(1, 11))),
        ]
        assert _caballos_bloque_programa_oficial(lineas) == 10


@pytest.mark.skipif(not FIXTURE_113.exists(), reason="fixture PDF reunión 113 ausente")
class TestPdfReunion113:
    def test_mapa_caballos_clasicos_sm(self):
        """s/m: 2ª hoja de titulares hasta SUPLENTES; TRAMO 20 no infla."""
        esperado_parcial = {9: 23, 12: 24, 14: 21}
        datos = normalizar_desde_lista_apuestas(obtener_apuestas_por_carrera(FIXTURE_113))
        for n, cab in esperado_parcial.items():
            assert datos[n]["caballos"] == cab, f"C{n}: {datos[n]['caballos']} != {cab}"


@pytest.mark.skipif(not FIXTURE_8250.exists(), reason="fixture PDF 8250 ausente")
class TestPdf8250:
    def test_mapa_caballos(self):
        """Bug: C7 daba 6 (dorsal 07 con coordenadas rotas en pypdf)."""
        esperado = {
            1: 9, 2: 6, 3: 9, 4: 9, 5: 7, 6: 9,
            7: 7, 8: 9, 9: 9, 10: 9, 11: 11, 12: 12,
        }
        datos = normalizar_desde_lista_apuestas(obtener_apuestas_por_carrera(FIXTURE_8250))
        assert {n: d["caballos"] for n, d in datos.items()} == esperado

    def test_rechaza_pdf_que_no_es_programa_oficial(self, tmp_path):
        falso = tmp_path / "otro.pdf"
        falso.write_bytes(b"%PDF-1.4\n%%EOF")
        with pytest.raises(ValueError):
            obtener_apuestas_por_carrera(falso)


@pytest.mark.skipif(not FIXTURE_8269.exists(), reason="fixture PDF 8269 ausente")
class TestPdf8269:
    def test_mapa_caballos(self):
        """Bug: C5=14 y C11=6 (CHAQUETILLAS cortada entre guion y dorsal)."""
        esperado = {
            1: 9, 2: 7, 3: 9, 4: 9, 5: 15, 6: 5, 7: 11, 8: 9, 9: 14,
            10: 5, 11: 7, 12: 6, 13: 14, 14: 8, 15: 8, 16: 9, 17: 13,
        }
        datos = normalizar_desde_lista_apuestas(obtener_apuestas_por_carrera(FIXTURE_8269))
        assert {n: d["caballos"] for n, d in datos.items()} == esperado


@pytest.mark.skipif(not FIXTURE_SABADO_17.exists(), reason="fixture PDF sábado 17 ausente")
class TestPdfSabado17:
    def test_mapa_caballos(self):
        """Bug: C15=14 (cola de CHAQUETILLAS 15-16 al final de la página)."""
        esperado = {
            1: 9, 2: 8, 3: 8, 4: 10, 5: 6, 6: 10, 7: 8, 8: 7,
            9: 11, 10: 8, 11: 8, 12: 8, 13: 8, 14: 10, 15: 16,
        }
        datos = normalizar_desde_lista_apuestas(obtener_apuestas_por_carrera(FIXTURE_SABADO_17))
        assert {n: d["caballos"] for n, d in datos.items()} == esperado


@pytest.mark.skipif(not FIXTURE_8404.exists(), reason="fixture PDF 8404 ausente")
class TestPdf8404:
    def test_mapa_caballos(self):
        """Bug: C4=13 por 'STUD 13HK' tomado como dorsal (son 12)."""
        esperado = {
            1: 12, 2: 6, 3: 7, 4: 12, 5: 6, 6: 10, 7: 10,
            8: 8, 9: 7, 10: 11, 11: 6, 12: 8, 13: 10, 14: 16,
        }
        datos = normalizar_desde_lista_apuestas(obtener_apuestas_por_carrera(FIXTURE_8404))
        assert {n: d["caballos"] for n, d in datos.items()} == esperado
