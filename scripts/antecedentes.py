#!/usr/bin/env python3
"""Antecedentes de un problema antes de ficharlo: qué sabe el cerebro del proyecto y si
esto ya se intentó antes. Cuenta y cita; no opina.

Lo corre el paso de antecedentes de `fichar`, antes de que piense nadie. Resolver el
nombre del proyecto y leer su contexto es trabajo del CLI del cerebro; acá se junta eso
con los tickets que ya existen y con las coincidencias de los términos del problema en el
material archivado, cada una con archivo y línea.

Uso: antecedentes.py --proyecto "<texto>" [--termino <palabra>]... [--tope N]
     [--por-archivo N]
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from publicar_cierre import raiz_cerebro

AMBITOS = ("proyectos", "transversal")

CATEGORIAS_TICKET = ("desarrollo", "soporte", "tickets")

CIERTAS = ("exacta", "alias", "contenido")

TOPE = 15

POR_ARCHIVO = 3

RECORTE = 160


class SinCerebro(Exception):
    pass


def cerebro(raiz, *args):
    """Una consulta al CLI del cerebro, o None si no contestó."""
    binario = Path(raiz) / "bin" / "cerebro"
    if not binario.is_file():
        raise SinCerebro(f"no hay CLI del cerebro en {binario}")
    hecho = subprocess.run(
        [sys.executable, str(binario), *args], capture_output=True, text=True
    )
    if hecho.returncode != 0:
        return None
    try:
        return json.loads(hecho.stdout)
    except json.JSONDecodeError:
        return None


def carpeta_proyecto(raiz, slug):
    """La carpeta del proyecto en el almacén, buscándola en los dos ámbitos."""
    for ambito in AMBITOS:
        candidata = Path(raiz) / ambito / slug
        if candidata.is_dir():
            return candidata
    return None


def tickets_previos(carpeta):
    """Los tickets que el proyecto ya tiene archivados, por categoría."""
    if carpeta is None:
        return []
    previos = []
    for categoria in CATEGORIAS_TICKET:
        for hijo in sorted((carpeta / categoria).glob("*")):
            if hijo.is_dir():
                previos.append((categoria, hijo.name))
    return previos


def coincidencias(carpeta, terminos, tope=TOPE, por_archivo=POR_ARCHIVO):
    """Las líneas del material archivado que nombran alguno de los términos.

    Con tope por archivo, para que un documento largo no se coma el informe entero.
    """
    if carpeta is None or not terminos:
        return []
    buscados = [re.compile(rf"\b{re.escape(t.strip())}\b", re.I) for t in terminos if t.strip()]
    encontradas = []
    for archivo in sorted(carpeta.rglob("*.md")):
        try:
            lineas = archivo.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        del_archivo = 0
        for numero, linea in enumerate(lineas, start=1):
            texto = linea.strip()
            if not texto:
                continue
            if any(b.search(texto) for b in buscados):
                encontradas.append((str(archivo.relative_to(carpeta)), numero, texto[:RECORTE]))
                del_archivo += 1
                if len(encontradas) >= tope:
                    return encontradas
                if del_archivo >= por_archivo:
                    break
    return encontradas


def abiertos(contexto):
    return [p for p in (contexto or {}).get("pendientes", []) if p.get("estado") != "cerrado"]


def informe(texto, resolucion, contexto, previos, hallados, carpeta):
    slug = (resolucion or {}).get("slug", "")
    certeza = (resolucion or {}).get("certeza", "desconocida")
    nombre = (contexto or {}).get("nombre") or slug or texto
    lineas = [f"# Antecedentes — {nombre}", ""]
    lineas.append(f"PROYECTO: {slug or '(no resuelve)'} · certeza {certeza}")
    if certeza not in CIERTAS:
        candidatos = ", ".join((resolucion or {}).get("candidatos", [])) or "ninguno"
        lineas += [f"CANDIDATOS: {candidatos}", "",
                   "El nombre no resuelve contra el catálogo: no hay antecedentes que leer.",
                   "La ficha va a `_sin-clasificar` y queda una entrada en la bandeja."]
        return "\n".join(lineas) + "\n"
    if carpeta is not None:
        lineas.append(f"CARPETA: {carpeta}")
    estado = (contexto or {}).get("estado", "").strip()
    etapa = (contexto or {}).get("etapa", "").strip()
    prioridad = (contexto or {}).get("prioridad", "").strip()
    bloqueado = (contexto or {}).get("bloqueado")
    lineas += ["", "## Estado", ""]
    lineas.append(f"- Etapa: {etapa or 'sin registro'} · prioridad: {prioridad or 'sin registro'}"
                  + (" · BLOQUEADO" if bloqueado else ""))
    lineas.append(f"- {estado or 'sin estado fijado'}")

    pendientes = abiertos(contexto)
    lineas += ["", f"## Pendientes sin cerrar ({len(pendientes)})", ""]
    lineas += [f"- [{p.get('orden')}·{p.get('estado')}] {p.get('texto', '').strip()}"
               for p in pendientes] or ["- ninguno"]

    lineas += ["", f"## Tickets ya archivados ({len(previos)})", ""]
    lineas += [f"- {categoria}/{nombre_carpeta}" for categoria, nombre_carpeta in previos] or ["- ninguno"]

    lineas += ["", f"## Coincidencias con los términos ({len(hallados)})", ""]
    lineas += [f"- `{ruta}:{numero}` — {texto_linea}" for ruta, numero, texto_linea in hallados] or ["- ninguna"]

    artifacts = (contexto or {}).get("artifacts", [])
    lineas += ["", f"## Artifacts registrados ({len(artifacts)})", ""]
    lineas += [f"- {a.get('titulo', '').strip()} — {a.get('url', '').strip()}" for a in artifacts] or ["- ninguno"]

    relaciones = (contexto or {}).get("relaciones", [])
    lineas += ["", f"## Proyectos relacionados ({len(relaciones)})", ""]
    lineas += [f"- {r.get('tipo')}: {r.get('proyecto')}" for r in relaciones] or ["- ninguno"]

    if not previos and not hallados:
        lineas += ["", "SIN ANTECEDENTES: el cerebro no tiene nada de este problema."]
    return "\n".join(lineas) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description="Antecedentes de un problema antes de ficharlo")
    p.add_argument("--proyecto", required=True)
    p.add_argument("--termino", action="append", default=[])
    p.add_argument("--tope", type=int, default=TOPE)
    p.add_argument("--por-archivo", type=int, default=POR_ARCHIVO, dest="por_archivo")
    p.add_argument("--raiz", default="")
    args = p.parse_args(argv)
    raiz = Path(args.raiz).expanduser() if args.raiz else raiz_cerebro()
    try:
        resolucion = cerebro(raiz, "resolver-nombre", args.proyecto)
    except SinCerebro as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    if resolucion is None:
        print(f"ERROR: el cerebro no resolvió '{args.proyecto}'", file=sys.stderr)
        return 2
    slug = resolucion.get("slug", "")
    cierto = resolucion.get("certeza") in CIERTAS
    contexto = cerebro(raiz, "contexto", slug) if cierto and slug else None
    carpeta = carpeta_proyecto(raiz, slug) if cierto and slug else None
    previos = tickets_previos(carpeta)
    hallados = coincidencias(carpeta, args.termino, args.tope, args.por_archivo)
    print(informe(args.proyecto, resolucion, contexto, previos, hallados, carpeta), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
