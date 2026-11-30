#!/usr/bin/env python3
"""El PERT de un lote de fichas: en qué orden se desarrollan, qué depende de qué y cuál es
el camino crítico. Cuenta y cruza; no opina.

Lee de cada ficha su encabezado (`**Depende de:**`, `**Estimación propuesta:**`, el área y
los repos) y su id: el `E##` del nombre del archivo, o el `**Ticket:** T#####` si ya tiene
número. Las dependencias a ids del lote son aristas; las que nombran otro proyecto quedan
aparte, como externas, porque no las ordena este lote.

Uso: pert.py <ficha.md>... [--hecha E01] [--mermaid]

`--hecha` marca una ficha ya entregada: no es trabajo pendiente, no suma dias al camino
critico y satisface a quien dependia de ella. Sirve para fichar algo que entra en un
proyecto a medio desarrollar.

Salida: 0 sin problemas, 1 con ciclos o dependencias que faltan, 2 error de formato.
"""
import argparse
import re
import sys
from pathlib import Path

ID_ARCHIVO = re.compile(r"^(E\d{1,3}|T\d{3,})-")

ID_SUELTO = re.compile(r"\b(E\d{1,3}|T\d{3,})\b")

TITULO = re.compile(r"^#\s+(?:(?:E\d{1,3}|T\d{3,})\s*[—-]\s*)?(.+)$", re.M)

CAMPO = re.compile(r"\*\*(?P<clave>[^*:\n]+):?\*\*:?[ \t]*(?P<valor>(?:(?!\*\*)[^\n])*)")

DIAS = re.compile(r"(\d+(?:[.,]\d+)?)\s*d[ií]as?")

AREA = re.compile(r"Área\s+\*\*([^*]+)\*\*")

REPO = re.compile(r"`([^`]+)`\s*\(`([^`]+)`\)")

EXTERNA = re.compile(r"\bde\s+([a-záéíóúñ][\w\s-]+)$", re.I)

SIN_DEPENDENCIA = ("—", "-", "", "ninguna", "nada")

PARENTESIS = re.compile(r"\([^()]*\)")


class FichaIlegible(Exception):
    pass


def numero(texto):
    return float(texto.replace(",", "."))


def dias_a_texto(valor):
    entero = int(valor)
    return str(entero) if valor == entero else f"{valor:.1f}".replace(".", ",")


def plural_dias(valor):
    return f"{dias_a_texto(valor)} día" + ("" if valor == 1 else "s")


def campos(texto):
    return {m.group("clave").strip().lower(): m.group("valor").strip() for m in CAMPO.finditer(texto)}


def id_de(ruta, datos):
    ticket = ID_SUELTO.search(datos.get("ticket", ""))
    if ticket:
        return ticket.group(1)
    del_archivo = ID_ARCHIVO.match(Path(ruta).stem)
    if del_archivo:
        return del_archivo.group(1)
    return Path(ruta).stem


def dependencias(valor):
    """Las dependencias declaradas: ids del lote, y (id, proyecto) de las externas.

    Lo que va entre paréntesis es explicación, no dependencia: se saca antes de partir, que
    es lo que evita leer "(el adaptador, hoy sin commitear)" como dos dependencias y
    `[E01](E01-ficha.md)` como dos veces E01. Un trozo sin ningún id no es dependencia.
    """
    if valor.strip().lower() in SIN_DEPENDENCIA:
        return [], []
    valor = PARENTESIS.sub(" ", valor)
    internas, externas = [], []
    for parte in re.split(r"[·,;]| y ", valor):
        trozo = parte.strip().strip(".")
        if not trozo or trozo.lower() in SIN_DEPENDENCIA:
            continue
        ids = ID_SUELTO.findall(trozo)
        proyecto = EXTERNA.search(trozo)
        if ids and not proyecto:
            internas.extend(ids)
        elif ids and proyecto:
            externas.append((ids[0], proyecto.group(1).strip()))
    return list(dict.fromkeys(internas)), list(dict.fromkeys(externas))


def leer(ruta):
    p = Path(ruta)
    if not p.is_file():
        raise FichaIlegible(f"no existe {ruta}")
    texto = p.read_text(encoding="utf-8")
    titulo = TITULO.search(texto)
    if titulo is None:
        raise FichaIlegible(f"{p.name} no tiene un título '# …'")
    datos = campos(texto)
    estimacion = DIAS.search(datos.get("estimación propuesta", "") or datos.get("estimación", ""))
    internas, externas = dependencias(datos.get("depende de", ""))
    area = AREA.search(texto)
    return {
        "id": id_de(ruta, datos),
        "archivo": p.name,
        "titulo": titulo.group(1).strip(),
        "dias": numero(estimacion.group(1)) if estimacion else None,
        "depende": internas,
        "externas": externas,
        "coordinar": datos.get("coordinar con", "").strip(" ·-—"),
        "area": area.group(1).strip() if area else "",
        "repos": [r for r, _ in REPO.findall(datos.get("repos (branch base)", "")
                                            or datos.get("repo (branch base)", ""))],
    }


def orden(fichas, hechas=frozenset()):
    """Orden topológico por capas: cada capa puede arrancar junta."""
    conocidos = {f["id"] for f in fichas} | set(hechas)
    pendientes = {f["id"]: set(d for d in f["depende"] if d in conocidos)
                  for f in fichas if f["id"] not in hechas}
    capas, resueltos = [], set(hechas)
    while pendientes:
        libres = sorted(i for i, deps in pendientes.items() if deps <= resueltos)
        if not libres:
            return capas, sorted(pendientes)
        capas.append(libres)
        resueltos.update(libres)
        for i in libres:
            del pendientes[i]
    return capas, []


def camino_critico(fichas, hechas=frozenset()):
    """El camino más largo en días, y su duración. Lo ya hecho no suma."""
    por_id = {f["id"]: f for f in fichas}
    memoria, visitando = {}, set()

    def largo(i):
        if i in memoria:
            return memoria[i]
        if i in visitando or i in hechas:
            return (0.0, [])
        visitando.add(i)
        ficha = por_id[i]
        propio = ficha["dias"] or 0.0
        mejor = (0.0, [])
        for d in ficha["depende"]:
            if d in por_id:
                total, ruta = largo(d)
                if total > mejor[0]:
                    mejor = (total, ruta)
        visitando.discard(i)
        memoria[i] = (mejor[0] + propio, mejor[1] + [i])
        return memoria[i]

    mejor = (0.0, [])
    for f in fichas:
        if f["id"] in hechas:
            continue
        total, ruta = largo(f["id"])
        if total > mejor[0]:
            mejor = (total, ruta)
    return mejor


def faltantes(fichas, hechas=frozenset()):
    conocidos = {f["id"] for f in fichas} | set(hechas)
    return sorted({(f["id"], d) for f in fichas for d in f["depende"]
                   if d not in conocidos and f["id"] not in hechas})


def mermaid(fichas, hechas=frozenset()):
    lineas = ["graph LR"]
    for f in fichas:
        dias = f"{dias_a_texto(f['dias'])}d" if f["dias"] is not None else "sin estimar"
        if f["id"] in hechas:
            dias = "hecha"
        lineas.append(f'  {f["id"]}["{f["id"]} · {f["titulo"][:38]}<br/>{dias}"]')
    for f in fichas:
        for d in f["depende"]:
            lineas.append(f"  {d} --> {f['id']}")
    return "\n".join(lineas)


def informe(fichas, con_mermaid=False, hechas=frozenset()):
    capas, ciclo = orden(fichas, hechas)
    critico, ruta = camino_critico(fichas, hechas)
    pendientes = [f for f in fichas if f["id"] not in hechas]
    secuencial = sum(f["dias"] or 0.0 for f in pendientes)
    sin_estimar = [f["id"] for f in pendientes if f["dias"] is None]
    faltan = faltantes(fichas, hechas)
    lineas = ["# PERT del lote", "",
              f"FICHAS: {len(pendientes)} pendientes"
              + (f" · {len(hechas)} hecha" + ("" if len(hechas) == 1 else "s") if hechas else "")
              + f" · secuencial {plural_dias(secuencial)}"
              + f" · camino crítico {plural_dias(critico)}"]
    lineas.append("ORDEN: " + " | ".join(", ".join(capa) for capa in capas) if capas else "ORDEN: —")
    if ruta:
        lineas.append("CRÍTICO: " + " → ".join(ruta))
    if ciclo:
        lineas.append("CICLO: " + ", ".join(ciclo))
    if faltan:
        lineas.append("FALTAN: " + ", ".join(f"{i} depende de {d}" for i, d in faltan))
    if sin_estimar:
        lineas.append("SIN ESTIMAR: " + ", ".join(sin_estimar))
    lineas += ["", "## Fichas", "",
               "| # | Ficha | Área | Repos | Días | Depende de |",
               "|---|---|---|---|---|---|"]
    for f in fichas:
        lineas.append(
            f"| {f['id']} | {f['titulo']} | {f['area'] or '—'} | "
            f"{', '.join(f['repos']) or '—'} | "
            f"{'hecha' if f['id'] in hechas else dias_a_texto(f['dias']) if f['dias'] is not None else '—'} | "
            f"{', '.join(f['depende']) or '—'} |")
    coordinar = [(f["id"], f["coordinar"]) for f in pendientes if f["coordinar"]]
    externas = [(f["id"], d, p) for f in pendientes for d, p in f["externas"]]
    lineas += ["", f"## Dependencias externas ({len(externas)})", ""]
    lineas += [f"- {i} espera {d}" + (f" de {p}" if p else "") for i, d, p in externas] or ["- ninguna"]
    lineas += ["", f"## A coordinar, sin bloquear ({len(coordinar)})", ""]
    lineas += [f"- {i} con {d}" for i, d in coordinar] or ["- nada"]
    lineas += ["", "## Capas", ""]
    for n, capa in enumerate(capas, start=1):
        dias = max((next(f["dias"] or 0.0 for f in fichas if f["id"] == i) for i in capa), default=0.0)
        lineas.append(f"{n}. {', '.join(capa)} — la capa cierra en {plural_dias(dias)}")
    if con_mermaid:
        lineas += ["", "## Diagrama", "", "```mermaid", mermaid(fichas, hechas), "```"]
    return "\n".join(lineas) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description="PERT de un lote de fichas")
    p.add_argument("fichas", nargs="+")
    p.add_argument("--hecha", action="append", default=[])
    p.add_argument("--mermaid", action="store_true")
    args = p.parse_args(argv)
    hechas = frozenset(i.strip() for valor in args.hecha for i in valor.split(",") if i.strip())
    try:
        fichas = [leer(f) for f in args.fichas]
    except FichaIlegible as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    print(informe(fichas, args.mermaid, hechas), end="")
    _, ciclo = orden(fichas, hechas)
    return 1 if ciclo or faltantes(fichas, hechas) else 0


if __name__ == "__main__":
    sys.exit(main())
