import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / 'scripts'))

import publicar_cierre


def git(raiz, *args):
    return subprocess.run(
        ['git', '-C', str(raiz), *args],
        capture_output=True, text=True, check=True,
    ).stdout


def cerebro(tmp, con_remoto=False):
    """Un cerebro de mentira: la estructura mínima que mira el script."""
    raiz = Path(tmp) / 'portfolio'
    (raiz / 'bin').mkdir(parents=True)
    (raiz / 'proyectos' / 'alta-cliente').mkdir(parents=True)
    (raiz / 'transversal' / 'psp').mkdir(parents=True)
    (raiz / 'bin' / 'publicar').write_text('#!/usr/bin/env python3\n', encoding='utf-8')
    (raiz / 'catalogo.md').write_text('# catalogo\n', encoding='utf-8')
    git(raiz.parent, 'init', '-q', str(raiz))
    git(raiz, 'config', 'user.email', 'test@test')
    git(raiz, 'config', 'user.name', 'Test')
    git(raiz, 'add', '-A')
    git(raiz, 'commit', '-q', '-m', 'base')
    return raiz


class RaizCerebro(unittest.TestCase):
    def test_respeta_cerebro_raiz(self):
        self.assertEqual(
            publicar_cierre.raiz_cerebro({'CEREBRO_RAIZ': '/tmp/otro'}),
            Path('/tmp/otro'),
        )

    def test_cae_en_projects_portfolio(self):
        self.assertEqual(
            publicar_cierre.raiz_cerebro({}, home='/home/marcos'),
            Path('/home/marcos/projects/portfolio'),
        )

    def test_ignora_la_variable_vacia(self):
        self.assertEqual(
            publicar_cierre.raiz_cerebro({'CEREBRO_RAIZ': '  '}, home='/home/marcos'),
            Path('/home/marcos/projects/portfolio'),
        )


class RutasSucias(unittest.TestCase):
    def test_lee_modificados_y_sin_trackear(self):
        salida = ' M proyectos/alta-cliente/proyecto.md\n?? proyectos/alta-cliente/desarrollo/T25643-x/\n'
        self.assertEqual(publicar_cierre.rutas_sucias(salida), [
            'proyectos/alta-cliente/proyecto.md',
            'proyectos/alta-cliente/desarrollo/T25643-x/',
        ])

    def test_de_un_rename_toma_el_destino(self):
        salida = 'R  proyectos/_sin-clasificar/a.md -> proyectos/alta-cliente/a.md\n'
        self.assertEqual(publicar_cierre.rutas_sucias(salida), ['proyectos/alta-cliente/a.md'])

    def test_saca_las_comillas_de_una_ruta_con_espacios(self):
        salida = ' M "proyectos/alta cliente/proyecto.md"\n'
        self.assertEqual(publicar_cierre.rutas_sucias(salida), ['proyectos/alta cliente/proyecto.md'])

    def test_descarta_lineas_cortas(self):
        self.assertEqual(publicar_cierre.rutas_sucias(' M\n\n'), [])


class ProyectoDe(unittest.TestCase):
    def test_saca_el_slug_con_su_ambito(self):
        self.assertEqual(
            publicar_cierre.proyecto_de('proyectos/alta-cliente/proyecto.md'),
            'proyectos/alta-cliente',
        )

    def test_tambien_para_transversal(self):
        self.assertEqual(
            publicar_cierre.proyecto_de('transversal/psp/soporte/T25260-x/spec.md'),
            'transversal/psp',
        )

    def test_un_suelto_no_tiene_proyecto(self):
        self.assertIsNone(publicar_cierre.proyecto_de('bandeja.md'))


class Separar(unittest.TestCase):
    def test_lo_que_nombra_al_ticket_es_propio(self):
        propias, arrastradas = publicar_cierre.separar(
            ['proyectos/alta-cliente/desarrollo/T25643-x/plan.md'], 'T25643')
        self.assertEqual(propias, ['proyectos/alta-cliente/desarrollo/T25643-x/plan.md'])
        self.assertEqual(arrastradas, {})

    def test_el_resto_se_agrupa_por_proyecto(self):
        propias, arrastradas = publicar_cierre.separar([
            'proyectos/alta-cliente/desarrollo/T25643-x/plan.md',
            'proyectos/psp-alta-productores/proyecto.md',
            'proyectos/psp-alta-productores/desarrollo/T25425-y/spec.md',
            'transversal/psp/proyecto.md',
        ], 'T25643')
        self.assertEqual(propias, ['proyectos/alta-cliente/desarrollo/T25643-x/plan.md'])
        self.assertEqual(arrastradas, {
            'proyectos/psp-alta-productores': [
                'proyectos/psp-alta-productores/proyecto.md',
                'proyectos/psp-alta-productores/desarrollo/T25425-y/spec.md',
            ],
            'transversal/psp': ['transversal/psp/proyecto.md'],
        })

    def test_los_sueltos_van_con_lo_propio(self):
        propias, arrastradas = publicar_cierre.separar(['bandeja.md', 'catalogo.md'], 'T25643')
        self.assertEqual(propias, ['bandeja.md', 'catalogo.md'])
        self.assertEqual(arrastradas, {})

    def test_sin_ticket_todo_lo_de_un_proyecto_es_arrastre(self):
        propias, arrastradas = publicar_cierre.separar(
            ['proyectos/alta-cliente/proyecto.md'], '')
        self.assertEqual(propias, [])
        self.assertEqual(arrastradas, {'proyectos/alta-cliente': ['proyectos/alta-cliente/proyecto.md']})

    def test_el_proyecto_del_ticket_sin_el_ticket_en_la_ruta_es_arrastre(self):
        """proyecto.md no nombra al ticket, así que se informa: es lo que queremos ver."""
        propias, arrastradas = publicar_cierre.separar(
            ['proyectos/alta-cliente/proyecto.md'], 'T25643')
        self.assertEqual(propias, [])
        self.assertIn('proyectos/alta-cliente', arrastradas)


class Informe(unittest.TestCase):
    def test_avisa_lo_arrastrado_por_proyecto(self):
        texto = publicar_cierre.informe(
            'T25643',
            ['proyectos/alta-cliente/desarrollo/T25643-x/plan.md'],
            {'transversal/psp': ['transversal/psp/proyecto.md']},
            'abc1234 cierra T25643', 0, True, '')
        self.assertIn('cerebro publicado: abc1234 cierra T25643', texto)
        self.assertIn('del ticket T25643: 1 archivo(s)', texto)
        self.assertIn('arrastrado de otras sesiones: 1 archivo(s)', texto)
        self.assertIn('transversal/psp (1)', texto)

    def test_sin_cambios_lo_dice_y_no_miente(self):
        texto = publicar_cierre.informe('T25643', [], {}, '', 0, False, '')
        self.assertEqual(texto, 'cerebro sin cambios: no había nada que publicar')

    def test_marca_lo_que_quedo_sin_pushear(self):
        texto = publicar_cierre.informe('T25643', ['bandeja.md'], {}, 'abc1234 x', 2, True, '')
        self.assertIn('SIN PUSHEAR: quedan 2 commit(s)', texto)


class Main(unittest.TestCase):
    def test_sin_cerebro_no_falla(self):
        with TemporaryDirectory() as tmp:
            codigo = publicar_cierre.main(['--raiz', str(Path(tmp) / 'no-existe')])
            self.assertEqual(codigo, 0)

    def test_rechaza_un_ticket_mal_formado(self):
        self.assertEqual(publicar_cierre.main(['--ticket', 'banana']), 2)

    def test_dry_run_no_publica_y_lista_el_arrastre(self):
        with TemporaryDirectory() as tmp:
            raiz = cerebro(tmp)
            (raiz / 'proyectos' / 'alta-cliente' / 'T25643.md').write_text('x', encoding='utf-8')
            (raiz / 'transversal' / 'psp' / 'otro.md').write_text('y', encoding='utf-8')
            antes = git(raiz, 'rev-parse', 'HEAD')
            codigo = publicar_cierre.main(['--raiz', str(raiz), '--ticket', 'T25643', '--dry-run'])
            self.assertEqual(codigo, 0)
            self.assertEqual(antes, git(raiz, 'rev-parse', 'HEAD'))

    def test_una_carpeta_nueva_se_cuenta_archivo_por_archivo(self):
        """Sin -uall git colapsa la carpeta entera en una línea y el conteo miente."""
        with TemporaryDirectory() as tmp:
            raiz = cerebro(tmp)
            carpeta = raiz / 'proyectos' / 'alta-cliente' / 'desarrollo' / 'T25643-x'
            carpeta.mkdir(parents=True)
            for nombre in ('spec.md', 'plan.md', 'tests.md'):
                (carpeta / nombre).write_text('x', encoding='utf-8')
            sucias = publicar_cierre.estado(raiz)
            propias, arrastradas = publicar_cierre.separar(sucias, 'T25643')
            self.assertEqual(len(propias), 3)
            self.assertEqual(arrastradas, {})

    def test_lo_ajeno_se_agrupa_bajo_su_proyecto_no_en_sueltos(self):
        with TemporaryDirectory() as tmp:
            raiz = cerebro(tmp)
            ajena = raiz / 'transversal' / 'psp' / 'soporte' / 'T25260-y'
            ajena.mkdir(parents=True)
            (ajena / 'spec.md').write_text('y', encoding='utf-8')
            sucias = publicar_cierre.estado(raiz)
            _, arrastradas = publicar_cierre.separar(sucias, 'T25643')
            self.assertEqual(arrastradas, {
                'transversal/psp': ['transversal/psp/soporte/T25260-y/spec.md'],
            })

    def test_sin_cambios_no_commitea(self):
        with TemporaryDirectory() as tmp:
            raiz = cerebro(tmp)
            antes = git(raiz, 'rev-parse', 'HEAD')
            codigo = publicar_cierre.main(['--raiz', str(raiz), '--ticket', 'T25643'])
            self.assertEqual(codigo, 0)
            self.assertEqual(antes, git(raiz, 'rev-parse', 'HEAD'))


if __name__ == '__main__':
    unittest.main()
