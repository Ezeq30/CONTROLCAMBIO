# -*- coding: utf-8 -*-

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ResultadoControlXml:
    hipodromo: str
    fecha: str
    carreras: list[tuple[int, int]]
    avisos: list[str] = field(default_factory=list)
