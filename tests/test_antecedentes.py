import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / 'scripts'))

import antecedentes

SCRIPT = RAIZ / 'scripts' / 'antecedentes.py'

CLI_FALSO = '''
import json
import sys

RESPUESTAS = %s

print(json.dumps(RESPUESTAS[sys.argv[1]]))
'''


def cerebro(tmp, respuestas, con_cli=True):
    """Un cerebro de mentira: un CLI que contesta lo pactado y la carpeta del proyecto."""
    raiz = Path(tmp) / 'portfolio'
    (raiz / 'bin').mkdir(parents=True)
    if con_cli:
        (raiz / 'bin' / 'cerebro').write_text(CLI_FALSO % repr(respuestas), encoding='utf-8')
    return raiz


def proyecto(raiz, slug, archivos=(), tickets=()):
    carpeta = raiz / 'proyectos' / slug
    carpeta.mkdir(parents=True, exist_ok=True)
    for nombre, texto in archivos:
        destino = carpeta / nombre
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding='utf-8')
    for categoria, nombre in tickets:
        (carpeta / categoria / nombre).mkdir(parents=True, exist_ok=True)
    return carpeta


class Coincidencias(unittest.TestCase):
    def test_busca_palabra_entera_y_no_pedazos(self):
        with TemporaryDirectory() as tmp:
            carpeta = proyecto(Path(tmp), 'plaft', [
                ('proyecto.md', 'etapa: Desarrollo\nFalta definir el rol del oficial\n'),
            ])
            self.assertEqual(
                antecedentes.coincidencias(carpeta, ['rol']),
                [('proyecto.md', 2, 'Falta definir el rol del oficial')],
            )

    def test_no_distingue_mayusculas(self):
        with TemporaryDirectory() as tmp:
            carpeta = proyecto(Path(tmp), 'plaft', [('notas.md', 'El ROL va en Keycloak\n')])
            self.assertEqual(len(antecedentes.coincidencias(carpeta, ['rol'])), 1)

    def test_respeta_el_tope(self):
        with TemporaryDirectory() as tmp:
            carpeta = proyecto(Path(tmp), 'plaft', [('notas.md', 'rol\n' * 20)])
            self.assertEqual(len(antecedentes.coincidencias(carpeta, ['rol'], tope=3)), 3)

    def test_un_archivo_largo_no_se_come_el_informe(self):
        with TemporaryDirectory() as tmp:
            carpeta = proyecto(Path(tmp), 'plaft', [
                ('largo.md', 'rol\n' * 20),
                ('otro.md', 'el rol del oficial\n'),
            ])
            hallados = antecedentes.coincidencias(carpeta, ['rol'], tope=10, por_archivo=2)
            self.assertEqual([r for r, _, _ in hallados], ['largo.md', 'largo.md', 'otro.md'])

    def test_sin_terminos_no_busca(self):
        with TemporaryDirectory() as tmp:
            carpeta = proyecto(Path(tmp), 'plaft', [('notas.md', 'rol\n')])
            self.assertEqual(antecedentes.coincidencias(carpeta, []), [])


class TicketsPrevios(unittest.TestCase):
    def test_lista_las_tres_categorias(self):
        with TemporaryDirectory() as tmp:
            carpeta = proyecto(Path(tmp), 'plaft', tickets=[
                ('desarrollo', 'T25643-listado'),
                ('soporte', 'T25999-rol-faltante'),
                ('tickets', 'F-2026-11-29-01-rol-faltante'),
                ('notas', 'reunion'),
            ])
            self.assertEqual(antecedentes.tickets_previos(carpeta), [
                ('desarrollo', 'T25643-listado'),
                ('soporte', 'T25999-rol-faltante'),
                ('tickets', 'F-2026-11-29-01-rol-faltante'),
            ])

    def test_sin_carpeta_no_hay_previos(self):
        self.assertEqual(antecedentes.tickets_previos(None), [])


class Informe(unittest.TestCase):
    def test_avisa_cuando_el_nombre_no_resuelve(self):
        texto = antecedentes.informe(
            'eso de los pagos', {'certeza': 'ambigua', 'slug': '', 'candidatos': ['a', 'b']},
            None, [], [], None,
        )
        self.assertIn('certeza ambigua', texto)
        self.assertIn('CANDIDATOS: a, b', texto)
        self.assertIn('_sin-clasificar', texto)
        self.assertNotIn('## Estado', texto)

    def test_dice_sin_antecedentes_cuando_no_hay_nada(self):
        texto = antecedentes.informe(
            'plaft', {'certeza': 'alias', 'slug': 'plaft'}, {'nombre': 'PLAFT'}, [], [], None,
        )
        self.assertIn('SIN ANTECEDENTES', texto)

    def test_no_lo_dice_cuando_hay_un_ticket_previo(self):
        texto = antecedentes.informe(
            'plaft', {'certeza': 'alias', 'slug': 'plaft'}, {'nombre': 'PLAFT'},
            [('desarrollo', 'T25643-listado')], [], None,
        )
        self.assertNotIn('SIN ANTECEDENTES', texto)
        self.assertIn('T25643-listado', texto)

    def test_los_pendientes_cerrados_no_cuentan(self):
        contexto = {'nombre': 'PLAFT', 'pendientes': [
            {'orden': 1, 'estado': 'abierto', 'texto': 'confirmar con compliance'},
            {'orden': 2, 'estado': 'cerrado', 'texto': 'avisar a infra'},
        ]}
        texto = antecedentes.informe(
            'plaft', {'certeza': 'alias', 'slug': 'plaft'}, contexto, [], [], None,
        )
        self.assertIn('Pendientes sin cerrar (1)', texto)
        self.assertIn('confirmar con compliance', texto)
        self.assertNotIn('avisar a infra', texto)


class Cli(unittest.TestCase):
    def correr(self, raiz, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), '--raiz', str(raiz), *args],
            capture_output=True, text=True,
        )

    def test_informe_completo(self):
        with TemporaryDirectory() as tmp:
            raiz = cerebro(tmp, {
                'resolver-nombre': {'certeza': 'alias', 'slug': 'plaft', 'candidatos': []},
                'contexto': {'nombre': 'PLAFT', 'etapa': 'Desarrollo', 'prioridad': 'Crítica',
                             'estado': 'avance 33%', 'pendientes': [], 'artifacts': [
                                 {'titulo': 'Módulo PLAFT', 'url': 'https://claude.ai/artifact/x'}],
                             'relaciones': [{'tipo': 'relacionado-con', 'proyecto': 'psp'}]},
            })
            proyecto(raiz, 'plaft', [('proyecto.md', 'falta el rol del oficial\n')],
                     [('soporte', 'T25999-rol')])
            hecho = self.correr(raiz, '--proyecto', 'PLAFT', '--termino', 'rol')
            self.assertEqual(hecho.returncode, 0, hecho.stderr)
            self.assertIn('# Antecedentes — PLAFT', hecho.stdout)
            self.assertIn('T25999-rol', hecho.stdout)
            self.assertIn('proyecto.md:1', hecho.stdout)
            self.assertIn('Módulo PLAFT', hecho.stdout)
            self.assertIn('relacionado-con: psp', hecho.stdout)

    def test_sin_cerebro_falla_con_2(self):
        with TemporaryDirectory() as tmp:
            raiz = cerebro(tmp, {}, con_cli=False)
            hecho = self.correr(raiz, '--proyecto', 'PLAFT')
            self.assertEqual(hecho.returncode, 2)
            self.assertIn('no hay CLI del cerebro', hecho.stderr)


if __name__ == '__main__':
    unittest.main()
