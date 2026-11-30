# -*- coding: utf-8 -*-

from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

from controlcomparador.control_xml.models import ResultadoControlXml


def leer_meeting(ruta: Path, *, encoding: str) -> ET.Element:
    texto = ruta.read_text(encoding=encoding)
    return ET.fromstring(texto)


def _formatear_fecha(iso: str) -> str:
    if not iso:
        return ""
    try:
        return datetime.strptime(iso.strip(), "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        return iso


def _numero_carrera(race: ET.Element) -> int:
    raw = race.get("raceNumber")
    if raw and str(raw).strip().isdigit():
        return int(raw)
    nodo = race.find("RaceNumber")
    if nodo is not None and (nodo.text or "").strip().isdigit():
        return int(nodo.text.strip())
    raise ValueError("Carrera sin número válido en el XML")


def _contar_starters(race: ET.Element) -> int:
    starters = race.find("Starters")
    if starters is None:
        return 0
    return len(starters.findall("Starter"))


def _entero_nodo(starter: ET.Element, tag: str) -> int | None:
    nodo = starter.find(tag)
    if nodo is None:
        return None
    texto = (nodo.text or "").strip()
    if texto.isdigit():
        return int(texto)
    return None


def _numeros_programa(race: ET.Element) -> list[int]:
    """ProgramNumber de cada starter; si falta, PostPosition."""
    starters = race.find("Starters")
    if starters is None:
        return []
    nums: list[int] = []
    for starter in starters.findall("Starter"):
        num = _entero_nodo(starter, "ProgramNumber")
        if num is None:
            num = _entero_nodo(starter, "PostPosition")
        if num is not None:
            nums.append(num)
    return nums


def _dorsales_faltantes(nums: list[int]) -> list[int]:
    """Huecos en 1..max(nums). Lista vacía si no hay números."""
    if not nums:
        return []
    presentes = set(nums)
    return [n for n in range(1, max(presentes) + 1) if n not in presentes]


def _formato_faltantes(faltan: list[int]) -> str:
    return ", ".join(str(n) for n in faltan)


def extraer_resultado(root: ET.Element) -> ResultadoControlXml:
    hipodromo = (root.get("track") or "").strip() or "Desconocido"
    fecha = _formatear_fecha(root.get("date") or "")
    carreras: list[tuple[int, int]] = []
    avisos: list[str] = []
    races = root.find("Races")
    if races is not None:
        for race in races.findall("Race"):
            nro = _numero_carrera(race)
            carreras.append((nro, _contar_starters(race)))
            faltan = _dorsales_faltantes(_numeros_programa(race))
            if faltan:
                avisos.append(f"Carrera {nro}: faltan dorsales {_formato_faltantes(faltan)}")
    carreras.sort(key=lambda x: x[0])
    return ResultadoControlXml(hipodromo=hipodromo, fecha=fecha, carreras=carreras, avisos=avisos)
