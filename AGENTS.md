## Proyecto: ControlComparador v2.0.0

**Raíz:** `C:\Users\cdiaz\Desktop\CONTROLCAMBIO`

### Arquitectura (v2, paquete modular)

```
controlcomparador/                    # Paquete Python moderno (14 módulos)
├── __init__.py                       # Versión 2.0.0
├── __main__.py                       # python -m controlcomparador
├── app.py                            # Typer CLI (5 comandos)
├── config.py                         # Constantes, regex, mapeos
├── models.py                         # Dataclasses
├── agent.py                          # AgenteComparacion wrapper
├── detector.py                       # Auto-detecta hipódromo y tipo PDF
├── parsers/
│   ├── pdf.py                        # San Isidro PROGRAMA OFICIAL + Palermo PDF
│   ├── report.py                     # RSM TABLE TXT
│   ├── posting.py                    # CARD POSTING PRICES TXT
│   └── planilla.py                   # La Plata XLS
├── comparators/
│   ├── san_isidro.py
│   ├── palermo.py
│   ├── laplata.py
│   └── posting.py
├── ui/
│   ├── console.py                    # Rich theme
│   ├── tables.py                     # Tablas Rich (soporta tipo_pdf)
│   └── menus.py                      # Menú interactivo
└── utils/
    └── money.py                      # Parseo de montos
```

### CLI Commands

```bash
python -m controlcomparador menu                                # Modo interactivo
python -m controlcomparador version                             # v2.0.0
python -m controlcomparador san-isidro --pdf X --reporte Y      # San Isidro (Oficial o Tela)
python -m controlcomparador palermo --bases X --reporte Y       # Palermo
python -m controlcomparador la-plata --planilla X --reporte Y   # La Plata
```

### Dependencias

```toml
dependencies = ["pypdf>=3.0", "xlrd>=2.0", "rich>=13.0", "typer>=0.9"]
```

### Comando compilar

```bash
pyinstaller ControlComparador.spec
```

### Módulos clave y sus funciones

#### parsers/report.py - RSM TABLE TXT
- `normalizar_reporte(ruta)` → `(dict, set)` — cada carrera tiene `apuestas` (AVAILABLE POOLS, presencia para Ap.R) y `bases` (montos RSM TABLE para B.RSM). `codigos_con_all` trackea códigos con `ALL` race_map.
- `pools_de_carrera()` / `bases_de_carrera()` — helpers de esas dos fuentes.
- `validar_pick_conflict(datos_reporte)` — verifica que ninguna carrera tenga dos apuestas pick (TPL/QTN/QTP/CAD) juntas, ya que son mutuamente excluyentes.

#### parsers/pdf.py - REPORTE PROGRAMA OFICIAL (único formato San Isidro)
- Los formatos viejos (Programa Depurado y OFICIAL legacy `APUESTAS:` / `1ª - Premio … hs.`) se eliminaron en octubre 2026.
- `es_tela_reporte_oficial(ruta)` — "PROGRAMA OFICIAL" + headers `Na PREMIO`/`Na CLÁSICO`
- `es_tela_oficial(ruta)` — alias de `es_tela_reporte_oficial` (menú Resumen / comparación)
- `tipo_tela_oficial(ruta)` — `"PROGRAMA OFICIAL"` | `None`
- `obtener_apuestas_por_carrera(ruta)` — solo REPORTE PROGRAMA OFICIAL; otro PDF → `ValueError` (la app muestra el mensaje y vuelve al menú)
- `_obtener_apuestas_tela_reporte_oficial(ruta)` — `APUESTAS` multilínea (`Exacta $2.000`), carrera `1a PREMIO` / `8a CLÁSICO`, pases `1° Pase`
  - **`es_apuesta_excluida(nombre)`**: excluye pases que no son 1er/1° Pase (2do–6to, último, final) pero mantiene 1er/1° y Final+1er. **Doble** sin pase se incluye; Doble con pase ≠ 1° se excluye.
  - **`APUESTAS_SIN_COMPARAR_VALOR`**: GAN/SEG/TER se extraen con valor vacío (solo presencia)
- **Conteo de caballos** (texto, sin coordenadas):
  - `_bloques_caballos_programa_oficial(lineas)` — parte el documento en bloques `grilla → SUPLENTES → CHAQUETILLAS`. Hay uno por carrera y en el mismo orden que los headers, aunque pypdf los ponga antes/después del header o en otra hoja (exports con dos carreras por hoja). Si la cantidad de bloques ≠ headers, cae a la página (una carrera por hoja) o al segmento entre headers.
  - `_caballos_bloque_programa_oficial(lineas)` — dorsal máximo de CHAQUETILLAS (`- 05 - colores`, 2 dígitos); los dorsales bajo SUPLENTES no cuentan salvo que estén en la grilla; sin CHAQUETILLAS usa la grilla. El regex se aplica sobre el texto de CHAQUETILLAS **unido** (pypdf corta entre el guion y el dorsal: `... verde -` / `15 - s/a`, C5 y C11 del PDF 8269). Si la cola de CHAQUETILLAS queda fuera del bloque (pypdf la deja al final de la página: `- 15 - s/a - 16 - ...`, C15 del sábado 17/10), se completa con los dorsales **consecutivos** de la grilla que siguen al máximo de CHAQUETILLAS, sin suplentes, y frena en el primer hueco. El regex de grilla exige espacio tras el dorsal (`01 NOMBRE`); sin eso `STUD 13HK` se tomaba como dorsal 13 y la completación subía C4 de 12 a 13 (PDF 8404).
- `extraer_pases_tela_oficial(ruta)` — normaliza `1°`→`1er.Pase`. Retorna `{nro_carrera: {codigo: {pase_name, ...}}}`
- `_normalizar_pase(texto)` — "1er.Pase", "2do.Pase", …, "Ultimo Pase"; también `1°`/`2º`/encoding `�`
- `extraer_info_reunion_tela(ruta)` — `Reunión N°` + fecha en español + Hipódromo de San Isidro

#### config.py
- `APUESTAS_SIN_COMPARAR_VALOR = {"GAN", "SEG", "TER"}` — códigos que solo se comparan en existencia
- `APUESTAS_EXTRA_AVISO = {"EXA", "TRI"}` — extra ALL en B.RSM/posting = aviso, no error (Ap.R extra sí es error)
- `APUESTAS_PICK = {"TPL", "QTN", "QTP", "CAD"}` — apuestas pick mutuamente excluyentes por carrera
- `APUESTAS_IGNORAR_LAPLATA = {"GAN", "SEG", "TER", "QTN"}` — ignoradas del lado reporte en La Plata
- `PASES_POR_APUESTA = {"TPL": ["1er.Pase", "2do.Pase", "3er.Pase"], ...}` — dict de código → lista ordenada de pases esperados
- `PASE_ORDER = ["1er.Pase", "2do.Pase", "3er.Pase", "4to.Pase", "5to.Pase", "Último.Pase", "Final.1er.Pase"]` — orden global de todos los pases posibles
- `PATRON_EXCLUIR_PASE_SIN_FINAL` — excluye 2do–6to, `2°`–`6°` y **último** pase; patrón `[úu]?ltimo` tolera encoding corrupto de pypdf
- `PATRON_PASE_TELA` — detecta picks (incluye **doble**); `1°` Pase; `(Final)` opcional; selectivo/jackpot
- `PATRON_FINAL` — detecta "Final"
- `PATRON_PRIMER_PASE` — detecta "1er.Pase" y "1° Pase"
- `PATRON_CARRERA_TELA_REPORTE` — headers `1a PREMIO` / `8a CLÁSICO` del formato nuevo

#### detector.py
- `_clasificar_pdf(ruta)` — orden: encabezado de pozos (`APUESTA CARRERA BASE POZO`) → `"palermo_bases"`; filas viejas con paréntesis (`PATRON_FILA_PALERMO`) → `"palermo_bases"` solo si el PDF **no** dice `PROGRAMA OFICIAL` (el patrón es genérico y matchea programas de San Isidro, ej. 8250); `APUESTAS A ...` → `"palermo_oficial"`; `PROGRAMA OFICIAL` → `"san_isidro"`. El Programa Oficial de Palermo también dice `PROGRAMA OFICIAL`, por eso `APUESTAS A` va antes (antes de v2.0.69 el auto-detect lo mandaba al comparador de San Isidro).

#### agent.py
- `comparar_san_isidro()` — retorna `tipo_pdf` vía `tipo_tela_oficial()` (`PROGRAMA OFICIAL`)

#### app.py
- Menú San Isidro opción 5: "Resumen de programa oficial (PDF)" — acepta solo REPORTE PROGRAMA OFICIAL
- `_resumen_tela_interactivo()` — selecciona PDF tela, muestra tipo detectado, BASES + VALIDACIONES, pregunta ¿Guardar HTML?
- `_comparar_san_isidro_interactivo()` — flujo completo: selecciona PDF + reporte, compara, muestra tipo_pdf
- Extrae pases con `extraer_pases_tela_oficial()` y los mergea en los datos para validación de secuencias

#### ui/tables.py
- Tabla SI izquierda: Ap. (PDF) | Ap.R (AVAILABLE POOLS) | Ofic | B.RSM. Extra en Ap.R = `[ERR]`.
- Tabla SI derecha: RSM (solo RSM TABLE) | Ofic | B.RSM | Post. EXA/TRI ALL no en oficial = `extra` (cyan).
- `imprimir_resumen_tela(datos, ruta)` — muestra archivo + BASES POR APUESTA + RESUMEN BASES ÚNICAS + VALIDACIONES + CONTROL DE PASES (Rich tables)
- `exportar_resumen_html` — incluye panel VALIDACIONES (Carrera/Caballos/Observación) junto a bases, misma altura (`align-items: stretch`). `exportar_comparacion_html` **no** incluye VALIDACIONES (solo consola).
- `_validar_carreras_tela(datos)` — reglas TER/EXA/IMP/pares/picks. Última carrera: no exige EXA (≤11); IMP/CUA con <12 cab. son aviso azul.
- `_agrupar_pases_por_secuencia(datos)` — analiza pases desde cada 1er.Pase, agrupa por código de apuesta, muestra start→end carreras y marca COMPLETA/INCOMPLETA
- `_mostrar_validacion_pases(datos)` — tabla Rich por apuesta (TPL/QTN/QTP/CAD) mostrando secuencias de pases, carreras start→end, y estado COMPLETA (verde) / INCOMPLETA (amarillo con faltantes)
- `_format_carreras_list(carreras, total, cod, unico_valor=)` — rangos `"1-3,5-12"`; EXA/TRI con un solo valor → `"1-3,5-12 (all)"`

### Reglas de negocio importantes

- **Programa San Isidro:** solo REPORTE PROGRAMA OFICIAL — `APUESTAS` multilínea y pases `1° Pase`. Solo `1er`/`1°` Pase con `$` cuenta como pick base; 2do–6to/`2°`–`6°` y último son secuencia.
- **Caballos San Isidro:** cantidad = dorsal máximo de CHAQUETILLAS de la carrera, sin suplentes. No usar coordenadas de pypdf: a veces devuelve matrices rotas (dorsal `07` de C7 del 01/10 con x=0, y=4167) y se perdían caballos. Si CHAQUETILLAS/grilla usan `s/m` (clásicos G1 sin dorsal numérico), se cuenta la cantidad de titulares con `s/m`+nombre (antes de la 2ª tabla de suplentes). Ambos formatos conviven (v2.0.72). El stud `TRAMO 20 (SDE)` no cuenta como dorsal 20.
- **La Plata:** CUATERNA = QTN, CUATRIFECTA = CUA (al revés que otros hipódromos)
- **La Plata — tabla planilla vs reporte:** igual que el comparador, la columna Rep. lee montos de `bases` (RSM TABLE); la presencia en reporte usa `apuestas` (AVAILABLE POOLS). La tabla posting (derecha) ya usaba `bases`; la izquierda quedó alineada en v2.0.64.
- **La Plata — header planilla:** el bloque PROGRAMA DE APUESTAS acepta cabecera `MAN` o `M` + `CAR` (algunos XLS traen solo `M`).
- **San Isidro — dos fuentes del reporte:** `apuestas` = AVAILABLE POOLS (columna Ap.R, presencia). `bases` = RSM TABLE (columnas B.RSM / RSM, montos). Cada columna lee solo su fuente.
- **Extra en Ap.R:** cualquier código en AVAILABLE POOLS que no esté en el oficial es error (`está de más en el reporte, no está en el oficial`), incluido IMP/EXA/TRI.
- **Extra EXA/TRI en posting:** si EXA/TRI están en B.RSM o posting por ALL y no en el oficial, la tabla derecha marca `extra` (aviso cyan) y no compara contra el oficial. Si Post vs B.RSM difiere, sí es error.
- **Columna RSM (derecha):** solo códigos del bloque RSM TABLE. Un IMP agregado solo en AVAILABLE POOLS no aparece ahí.
- **Última carrera:** no se exige EXA con ≤11 caballos. Con <12 caballos, IMP y/o CUA son aviso azul (no error). En el resto de carreras las reglas no cambian. Pares EXA+IMP / TRI+CUA siguen siendo error.
- **HTML:** el resumen de tela incluye VALIDACIONES (Carrera/Caballos/Observación) a la derecha de Bases por apuesta, estirado a la misma altura. El HTML de comparación no las exporta (solo consola).
- **Bases EXA/TRI un valor:** en BASES POR APUESTA, si EXA o TRI tienen un solo monto en la reunión, Carreras muestra el rango y ` (all)` (ej. `1-3,5-12 (all)`). No reemplaza el rango por ALL.
- **San Isidro:** GAN, SEG, TER solo se comparan en existencia, no en valor
- **Palermo:** Si EXA/TRI aparece UNA sola vez en el PDF, se expande a todas las carreras (regla "ALL si única línea")
- **Palermo — PDF de pozos (formato nuevo):** una página por reunión (`REUNIÓN N° 94 - 02/11/ 2026`), filas `Pick Cuatro con POZO MAX 1a $ 2.000 $ 18.000.000` (carrera de inicio + base). `leer_palermo_desde_pdf` devuelve `formato: "pozos"` y `_resolver_fecha_palermo` elige la página por la fecha del reporte. Solo lista apuestas con pozo garantizado: lo listado se valida (falta en reporte o base distinta = error); lo que el pozo no lista **no** es error (Bases `-`, la presencia la controla el Programa Oficial). En la vista con posting, la tabla derecha compara Posting vs Reporte (sin fuente).
- **Palermo no compara caballos ni GAN/SEG/TER** (`MAPEO_RSM_SIN_WPS`); si aparecen esas columnas/errores, el PDF fue al comparador equivocado.
- **Posting:** El segundo archivo TXT sobrescribe al primero en caso de conflicto
- **Apuestas Pick:** TPL, QTN, QTP y CAD son mutuamente excluyentes por carrera. `validar_pick_conflict()` en `parsers/report.py` detecta >1 pick en la misma carrera.
- **ALL race_map en comparación presencia:** Cuando el RSM TABLE usa `ALL` para un código (ej. `ALL --- EXA 2000`), el código se agrega a `codigos_con_all` y se excluye del check `solo_en_reporte`. Aplica en San Isidro, La Plata y Palermo oficial.
- **Resumen de bases únicas (tela oficial):** `_mostrar_resumen_bases_unicas()` en `ui/tables.py` muestra en rojo las apuestas que tienen exactamente un solo valor base en todas las carreras (ej. "EXA: todas son de 2000"). Excluye GAN/SEG/TER (presencia).
- **Secuencias de pases:** Las apuestas pick (TPL=3p, QTN=4p, QTP=5p, CAD=6p) se validan por secuencias. Cada 1er.Pase inicia una secuencia que debe completarse con los pases siguientes (2do, 3er, etc.). Se considera COMPLETA si aparecen todos los pases esperados consecutivamente, INCOMPLETA si faltan algunos.
- **Control XML (HSI/LP):** caballos = cantidad de `<Starter>` (no cambia). Además avisa huecos de `ProgramNumber` (si falta, `PostPosition`) en `1..max` (ej. C13 con 1–7,9–13 → `faltan dorsales 8`). UI: columna Observación + panel AVISOS (v2.0.71).

### Comparadores

#### comparators/san_isidro.py
- `comparar_pdf_y_reporte()` — presencia vs AVAILABLE POOLS; montos vs `bases` (RSM). Extra en Ap.R → `mensaje_extra_ap_r()`. Integra `validar_pick_conflict()`.

#### comparators/palermo.py
- `comparar_oficial_palermo_con_reporte()` — excluye `codigos_con_all` de `solo_en_reporte`.

#### comparators/laplata.py
- `comparar_planilla_con_reporte()` — desempaqueta `normalizar_reporte()` como `(dict, set)`. Excluye `codigos_con_all` y `APUESTAS_IGNORAR_LAPLATA` de `solo_en_reporte`. Integra `validar_pick_conflict()`.

#### comparators/posting.py
- `comparar_posting_con_reporte()` — excluye `codigos_con_all` de ambos lados.

### Bugs fixes conocidos

**Falso positivo EXA/TRI en Carrera 7 (Palermo):**
- `normalizar_reporte_palermo()` retorna tupla `(valores_por_carrera, codigos_con_all)`
- `comparar_oficial_palermo_con_reporte()` excluye `codigos_con_all` de `solo_en_reporte`
- `comparar_posting_con_reporte()` excluye `codigos_con_all` de ambos lados

**Falso positivo EXA/TRI con ALL race_map en San Isidro / La Plata:**
- `normalizar_reporte()` ahora retorna `(dict, set)` como Palermo
- `comparar_pdf_y_reporte()` excluye `codigos_con_all` de `solo_en_reporte`
- `comparar_planilla_con_reporte()` excluye `codigos_con_all` de `solo_en_reporte`

**Detección de apuestas pick conflictivas (TPL/QTN/QTP/CAD):**
- `validar_pick_conflict()` en `parsers/report.py` chequea que ninguna carrera tenga dos o más picks
- Integrado en `comparar_pdf_y_reporte()`, `comparar_planilla_con_reporte()` y `_validar_carreras_tela()`

**Falsos positivos picks en tela oficial (último Pase / encoding PDF) — julio 2026:**
- **Síntoma:** comparación TELA vs REPORTE reportaba picks "solo en PDF" (QTN, CAD, TPL, QTP) en carreras donde la tela no los tenía como apuesta base (ej. C4, C6, C7, C8, C10).
- **Causa:** líneas `extra_bets` (post `Bolsa Total:`) listan pases en una sola línea comma-separated. pypdf extrae "Último Pase" corrupto (`Cuaternaltimo`, `Iltimo`, carácter ``) y el regex `ultimo\s+pase` no excluía esas entradas; `_parsear_bets_tela()` las agregaba como apuestas con valor `None`.
- **Fix:** `PATRON_EXCLUIR_PASE_SIN_FINAL` ampliado (`6to.Pase`, `[úu]?ltimo`); `PATRON_PASE_TELA` con `selectivo` y mismo último flexible; `es_apuesta_excluida()` excluye si `PATRON_PASE_TELA` matchea y el pase ≠ 1er.Pase.
- **Alcance:** `es_apuesta_excluida()` sigue aplicando al REPORTE PROGRAMA OFICIAL (el parser de tela vieja se eliminó).
- **Tests:** `tests/test_tela_oficial.py` (exclusión de pases).

**Conteo de caballos San Isidro (C7 = 6 en vez de 7) — octubre 2026:**
- **Causa:** el conteo leía la columna CABALLO por coordenadas de pypdf; en C7 el dorsal `07` y el header `CABALLO` venían con matriz rota y la banda inferida aceptaba 01–06.
- **Fix:** conteo por texto con bloques CHAQUETILLAS emparejados por orden con los headers. Se borró el conteo por coordenadas y por segmentos con pending/lookahead.
- **Tests:** `tests/test_programa_oficial_caballos.py` (sintéticos + PDF 8250 en `tests/fixtures/`) y el mapa viernes de `tests/test_tela_reporte_oficial.py`.
- **Regla de negocio:** solo `1er.Pase` con `$` en extra_bets cuenta como pick base de esa carrera; 2do–6to y último son solo secuencia de pases (`extraer_pases_tela_oficial()`).

### Próximas mejoras planeadas

- Modo batch para procesar múltiples hipódromos

<!-- gitnexus:start -->
# GitNexus — Code Intelligence

This project is indexed by GitNexus as **CONTROLCAMBIO** (553 symbols, 1213 relationships, 47 execution flows). Use the GitNexus MCP tools to understand code, assess impact, and navigate safely.

> Index stale? Run `node .gitnexus/run.cjs analyze` from the project root — it auto-selects an available runner. No `.gitnexus/run.cjs` yet? `npx gitnexus analyze` (npm 11 crash → `npm i -g gitnexus`; #1939).

## Always Do

- **MUST run impact analysis before editing any symbol.** Before modifying a function, class, or method, run `impact({target: "symbolName", direction: "upstream"})` and report the blast radius (direct callers, affected processes, risk level) to the user.
- **MUST run `detect_changes()` before committing** to verify your changes only affect expected symbols and execution flows. For regression review, compare against the default branch: `detect_changes({scope: "compare", base_ref: "main"})`.
- **MUST warn the user** if impact analysis returns HIGH or CRITICAL risk before proceeding with edits.
- When exploring unfamiliar code, use `query({query: "concept"})` to find execution flows instead of grepping. It returns process-grouped results ranked by relevance.
- When you need full context on a specific symbol — callers, callees, which execution flows it participates in — use `context({name: "symbolName"})`.

## Never Do

- NEVER edit a function, class, or method without first running `impact` on it.
- NEVER ignore HIGH or CRITICAL risk warnings from impact analysis.
- NEVER rename symbols with find-and-replace — use `rename` which understands the call graph.
- NEVER commit changes without running `detect_changes()` to check affected scope.

## Resources

| Resource | Use for |
|----------|---------|
| `gitnexus://repo/CONTROLCAMBIO/context` | Codebase overview, check index freshness |
| `gitnexus://repo/CONTROLCAMBIO/clusters` | All functional areas |
| `gitnexus://repo/CONTROLCAMBIO/processes` | All execution flows |
| `gitnexus://repo/CONTROLCAMBIO/process/{name}` | Step-by-step execution trace |

## CLI

| Task | Read this skill file |
|------|---------------------|
| Understand architecture / "How does X work?" | `.claude/skills/gitnexus/gitnexus-exploring/SKILL.md` |
| Blast radius / "What breaks if I change X?" | `.claude/skills/gitnexus/gitnexus-impact-analysis/SKILL.md` |
| Trace bugs / "Why is X failing?" | `.claude/skills/gitnexus/gitnexus-debugging/SKILL.md` |
| Rename / extract / split / refactor | `.claude/skills/gitnexus/gitnexus-refactoring/SKILL.md` |
| Tools, resources, schema reference | `.claude/skills/gitnexus/gitnexus-guide/SKILL.md` |
| Index, status, clean, wiki CLI commands | `.claude/skills/gitnexus/gitnexus-cli/SKILL.md` |

<!-- gitnexus:end -->
