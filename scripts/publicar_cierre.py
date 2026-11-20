#!/usr/bin/env python3
"""Publica el cerebro al cerrar un ticket: commit y push, diciendo qué arrastró.

Lo corre el último paso de `bajar-entorno`, después de que `cargar-portfolio`
archivó las novedades del ticket. El trabajo de decidir qué anotar es de esa
skill; acá solo se publica lo que ya quedó escrito.

Publicar usa `bin/publicar` del propio cerebro, que commitea y pushea
`catalogo.md`, `bandeja.md` y todo `proyectos/` y `transversal/`. Eso incluye
lo que otras sesiones hayan dejado a medio escribir, así que antes de publicar
se separa lo que es del ticket de lo que viene arrastrado y se informa.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

TICKET = re.compile(r"T\d{4,}")

SUELTOS = ("catalogo.md", "bandeja.md")

AMBITOS = ("proyectos", "transversal")


def raiz_cerebro(entorno=None, home=None):
    """La raíz del cerebro: $CEREBRO_RAIZ, o ~/projects/portfolio."""
    entorno = os.environ if entorno is None else entorno
    declarada = (entorno.get("CEREBRO_RAIZ") or "").strip()
    if declarada:
        return Path(declarada).expanduser()
    base = Path(home) if home else Path.home()
    return base / "projects" / "portfolio"


def rutas_sucias(salida):
    """Las rutas de un `git status --porcelain`, incluido el destino de un rename."""
    rutas = []
    for linea in salida.splitlines():
        if len(linea) < 4:
            continue
        resto = linea[3:].strip()
        if " -> " in resto:
            resto = resto.split(" -> ", 1)[1]
        resto = resto.strip('"')
        if resto:
            rutas.append(resto)
    return rutas


def proyecto_de(ruta):
    """El slug del proyecto al que pertenece una ruta, o None si es un suelto."""
    partes = Path(ruta).parts
    if len(partes) >= 2 and partes[0] in AMBITOS:
        return "%s/%s" % (partes[0], partes[1])
    return None


def separar(rutas, ticket):
    """Parte las rutas sucias en las del ticket y las que se publican de arrastre.

    Una ruta es del ticket si lo nombra. El resto se agrupa por proyecto: es lo
    que otra sesión dejó sin publicar y que `bin/publicar` se va a llevar igual.
    """
    propias, arrastradas = [], {}
    for ruta in rutas:
        if ticket and ticket in ruta:
            propias.append(ruta)
            continue
        if ruta in SUELTOS:
            propias.append(ruta)
            continue
        clave = proyecto_de(ruta) or "(sueltos)"
        arrastradas.setdefault(clave, []).append(ruta)
    return propias, arrastradas


def _git(raiz, *args):
    hecho = subprocess.run(
        ["git", "-C", str(raiz), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    return hecho.returncode, hecho.stdout, hecho.stderr


def estado(raiz):
    # -uall: sin esto git colapsa una carpeta nueva entera en una sola línea
    # (`?? proyectos/alta-cliente/`) y el informe cuenta un archivo donde hay diez.
    codigo, salida, error = _git(raiz, "status", "--porcelain", "-uall", "--", *SUELTOS, *AMBITOS)
    if codigo != 0:
        raise RuntimeError("git status falló: %s" % error.strip())
    return rutas_sucias(salida)


def tiene_remoto(raiz):
    _, salida, _ = _git(raiz, "remote")
    return bool(salida.strip())


def publicar(raiz, mensaje):
    hecho = subprocess.run(
        [sys.executable, str(raiz / "bin" / "publicar"), mensaje],
        capture_output=True,
        text=True,
        check=False,
    )
    return hecho.returncode, (hecho.stdout + hecho.stderr).strip()


def cabeza(raiz):
    _, salida, _ = _git(raiz, "log", "-1", "--format=%h %s")
    return salida.strip()


def sin_pushear(raiz):
    codigo, salida, _ = _git(raiz, "log", "--oneline", "@{u}..HEAD")
    if codigo != 0:
        return None
    return len([l for l in salida.splitlines() if l.strip()])


def informe(ticket, propias, arrastradas, commit, pendientes, publicado, nota):
    lineas = []
    if not publicado:
        lineas.append("cerebro sin cambios: no había nada que publicar")
        return "\n".join(lineas)
    lineas.append("cerebro publicado: %s" % commit)
    lineas.append("  del ticket %s: %d archivo(s)" % (ticket or "(sin ticket)", len(propias)))
    if arrastradas:
        total = sum(len(v) for v in arrastradas.values())
        lineas.append("  arrastrado de otras sesiones: %d archivo(s)" % total)
        for proyecto in sorted(arrastradas):
            lineas.append("    %s (%d)" % (proyecto, len(arrastradas[proyecto])))
    if nota:
        lineas.append("  %s" % nota)
    if pendientes:
        lineas.append("  SIN PUSHEAR: quedan %d commit(s) por delante del remoto" % pendientes)
    return "\n".join(lineas)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Publica el cerebro al cerrar un ticket.")
    parser.add_argument("--ticket", default="", help="T##### del ticket que se cierra")
    parser.add_argument("--mensaje", default="", help="mensaje del commit")
    parser.add_argument("--raiz", default="", help="raíz del cerebro (default: $CEREBRO_RAIZ o ~/projects/portfolio)")
    parser.add_argument("--dry-run", action="store_true", help="informa qué publicaría, sin publicar")
    parser.add_argument("--json", action="store_true", help="salida en JSON")
    args = parser.parse_args(argv)

    if args.ticket and not TICKET.fullmatch(args.ticket):
        print("el ticket tiene que ser T##### (recibí %r)" % args.ticket, file=sys.stderr)
        return 2

    raiz = Path(args.raiz).expanduser() if args.raiz else raiz_cerebro()
    if not (raiz / "bin" / "publicar").exists():
        print("no hay cerebro en %s: no se publicó nada" % raiz)
        return 0

    sucias = estado(raiz)
    propias, arrastradas = separar(sucias, args.ticket)

    if args.dry_run:
        salida = informe(args.ticket, propias, arrastradas, "(dry-run)", 0, bool(sucias), "")
        print(json.dumps({"propias": propias, "arrastradas": arrastradas}, ensure_ascii=False) if args.json else salida)
        return 0

    if not sucias:
        print("cerebro sin cambios: no había nada que publicar")
        return 0

    mensaje = args.mensaje or ("cierra %s" % args.ticket if args.ticket else "actualiza el contexto")
    codigo, salida = publicar(raiz, mensaje)
    if codigo != 0:
        print("bin/publicar falló (%d): %s" % (codigo, salida), file=sys.stderr)
        return 1

    nota = "" if tiene_remoto(raiz) else "sin remoto configurado: quedó commiteado local"
    if salida and "sin remoto" in salida:
        nota = salida
    pendientes = sin_pushear(raiz) or 0

    texto = informe(args.ticket, propias, arrastradas, cabeza(raiz), pendientes, True, nota)
    if args.json:
        print(json.dumps({
            "commit": cabeza(raiz),
            "propias": propias,
            "arrastradas": arrastradas,
            "sin_pushear": pendientes,
            "nota": nota,
        }, ensure_ascii=False))
    else:
        print(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
