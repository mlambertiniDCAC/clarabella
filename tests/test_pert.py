import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / 'scripts'))

import pert

SCRIPT = RAIZ / 'scripts' / 'pert.py'

E01 = """# E01 — Guardar y exponer la contraparte

**Repos (branch base):** `ms-psp` (`migracion-psp`) · Área **Back**
**Depende de:** — · **Coordinar con:** E11 de listados por cursor
**Estimación propuesta:** 2,5 días — propuesta mía, no acordada con el equipo
**Sin número de ticketera todavía.**
"""

E02 = """# E02 — Búsqueda de destinatario

**Repos (branch base):** `dcp-frontend` (`feature/psp`) · Área **Front**
**Depende de:** E01 · E14 de permisos PSP
**Estimación propuesta:** 1 día — propuesta mía
**Sin número de ticketera todavía.**
"""

E03 = """# Mi Actividad: contraparte y banco

**Repos (branch base):** `dcp-frontend` (`feature/psp`) · Área **Front**
**Depende de:** E01 y E02
**Estimación propuesta:** 1,5 días
**Ticket:** T25999
"""


def fichas(tmp, archivos):
    rutas = []
    for nombre, texto in archivos:
        ruta = Path(tmp) / nombre
        ruta.write_text(texto, encoding='utf-8')
        rutas.append(ruta)
    return rutas


def leidas(tmp, archivos):
    return [pert.leer(r) for r in fichas(tmp, archivos)]


class Leer(unittest.TestCase):
    def test_el_id_sale_del_nombre_del_archivo(self):
        with TemporaryDirectory() as tmp:
            f = leidas(tmp, [('E01-contraparte.md', E01)])[0]
            self.assertEqual(f['id'], 'E01')
            self.assertEqual(f['titulo'], 'Guardar y exponer la contraparte')

    def test_si_ya_tiene_numero_el_id_es_el_ticket(self):
        with TemporaryDirectory() as tmp:
            f = leidas(tmp, [('mi-actividad.md', E03)])[0]
            self.assertEqual(f['id'], 'T25999')

    def test_lee_dias_con_coma_area_y_repos(self):
        with TemporaryDirectory() as tmp:
            f = leidas(tmp, [('E01-contraparte.md', E01)])[0]
            self.assertEqual(f['dias'], 2.5)
            self.assertEqual(f['area'], 'Back')
            self.assertEqual(f['repos'], ['ms-psp'])

    def test_un_guion_en_depende_de_no_es_una_dependencia(self):
        with TemporaryDirectory() as tmp:
            f = leidas(tmp, [('E01-contraparte.md', E01)])[0]
            self.assertEqual(f['depende'], [])

    def test_la_coordinacion_no_se_mezcla_con_la_dependencia(self):
        with TemporaryDirectory() as tmp:
            f = leidas(tmp, [('E01-contraparte.md', E01)])[0]
            self.assertEqual(f['externas'], [])
            self.assertEqual(f['coordinar'], 'E11 de listados por cursor')

    def test_una_dependencia_de_otro_proyecto_es_externa(self):
        with TemporaryDirectory() as tmp:
            f = leidas(tmp, [('E02-busqueda.md', E02)])[0]
            self.assertEqual(f['depende'], ['E01'])
            self.assertEqual(f['externas'], [('E14', 'permisos PSP')])

    def test_dos_dependencias_separadas_por_y(self):
        with TemporaryDirectory() as tmp:
            f = leidas(tmp, [('mi-actividad.md', E03)])[0]
            self.assertEqual(f['depende'], ['E01', 'E02'])

    def test_sin_estimacion_queda_en_none(self):
        with TemporaryDirectory() as tmp:
            f = leidas(tmp, [('E09-x.md', '# E09 — x\n\n**Depende de:** —\n')])[0]
            self.assertIsNone(f['dias'])

    def test_una_ficha_sin_titulo_es_ilegible(self):
        with TemporaryDirectory() as tmp:
            ruta = Path(tmp) / 'E09-x.md'
            ruta.write_text('sin titulo\n', encoding='utf-8')
            with self.assertRaises(pert.FichaIlegible):
                pert.leer(ruta)


class Orden(unittest.TestCase):
    def test_las_capas_son_lo_que_puede_arrancar_junto(self):
        with TemporaryDirectory() as tmp:
            fs = leidas(tmp, [('E01-a.md', E01), ('E02-b.md', E02), ('mi-actividad.md', E03)])
            capas, ciclo = pert.orden(fs)
            self.assertEqual(capas, [['E01'], ['E02'], ['T25999']])
            self.assertEqual(ciclo, [])

    def test_dos_fichas_sin_dependencias_arrancan_en_la_misma_capa(self):
        with TemporaryDirectory() as tmp:
            fs = leidas(tmp, [
                ('E01-a.md', E01),
                ('E07-c.md', '# E07 — c\n\n**Depende de:** —\n**Estimación propuesta:** 1 día\n'),
            ])
            self.assertEqual(pert.orden(fs)[0], [['E01', 'E07']])

    def test_un_ciclo_no_tiene_orden_y_se_reporta(self):
        with TemporaryDirectory() as tmp:
            fs = leidas(tmp, [
                ('E04-a.md', '# E04 — a\n\n**Depende de:** E05\n**Estimación propuesta:** 1 día\n'),
                ('E05-b.md', '# E05 — b\n\n**Depende de:** E04\n**Estimación propuesta:** 1 día\n'),
            ])
            capas, ciclo = pert.orden(fs)
            self.assertEqual(capas, [])
            self.assertEqual(ciclo, ['E04', 'E05'])


class CaminoCritico(unittest.TestCase):
    def test_suma_la_cadena_mas_larga(self):
        with TemporaryDirectory() as tmp:
            fs = leidas(tmp, [('E01-a.md', E01), ('E02-b.md', E02), ('mi-actividad.md', E03)])
            total, ruta = pert.camino_critico(fs)
            self.assertEqual(total, 5.0)
            self.assertEqual(ruta, ['E01', 'E02', 'T25999'])

    def test_una_rama_mas_corta_no_gana(self):
        with TemporaryDirectory() as tmp:
            fs = leidas(tmp, [
                ('E01-a.md', E01),
                ('E08-corta.md', '# E08 — corta\n\n**Depende de:** E01\n**Estimación propuesta:** 0,5 días\n'),
            ])
            total, ruta = pert.camino_critico(fs)
            self.assertEqual(total, 3.0)
            self.assertEqual(ruta, ['E01', 'E08'])


class Faltantes(unittest.TestCase):
    def test_una_dependencia_que_no_esta_en_el_lote_falta(self):
        with TemporaryDirectory() as tmp:
            fs = leidas(tmp, [('E02-b.md', E02)])
            self.assertEqual(pert.faltantes(fs), [('E02', 'E01')])

    def test_con_el_lote_completo_no_falta_nada(self):
        with TemporaryDirectory() as tmp:
            fs = leidas(tmp, [('E01-a.md', E01), ('E02-b.md', E02)])
            self.assertEqual(pert.faltantes(fs), [])


class Informe(unittest.TestCase):
    def test_tiene_orden_critico_y_la_tabla(self):
        with TemporaryDirectory() as tmp:
            fs = leidas(tmp, [('E01-a.md', E01), ('E02-b.md', E02), ('mi-actividad.md', E03)])
            texto = pert.informe(fs, con_mermaid=True)
            self.assertIn('ORDEN: E01 | E02 | T25999', texto)
            self.assertIn('CRÍTICO: E01 → E02 → T25999', texto)
            self.assertIn('camino crítico 5 días', texto)
            self.assertIn('| E02 | Búsqueda de destinatario | Front | dcp-frontend | 1 | E01 |', texto)
            self.assertIn('- E02 espera E14 de permisos PSP', texto)
            self.assertIn('- E01 con E11 de listados por cursor', texto)
            self.assertIn('```mermaid', texto)
            self.assertIn('E01 --> E02', texto)

    def test_la_capa_de_un_dia_no_dice_dias(self):
        with TemporaryDirectory() as tmp:
            fs = leidas(tmp, [('E07-c.md', '# E07 — c\n\n**Depende de:** —\n**Estimación propuesta:** 1 día\n')])
            self.assertIn('la capa cierra en 1 día\n', pert.informe(fs))


class Hechas(unittest.TestCase):
    def fichas(self, tmp):
        return leidas(tmp, [('E01-a.md', E01), ('E02-b.md', E02), ('mi-actividad.md', E03)])

    def test_una_ficha_hecha_sale_del_orden(self):
        with TemporaryDirectory() as tmp:
            capas, ciclo = pert.orden(self.fichas(tmp), hechas={'E01'})
            self.assertEqual(capas, [['E02'], ['T25999']])
            self.assertEqual(ciclo, [])

    def test_una_ficha_hecha_satisface_a_quien_dependia(self):
        with TemporaryDirectory() as tmp:
            fs = leidas(tmp, [('E02-b.md', E02)])
            self.assertEqual(pert.faltantes(fs, hechas={'E01'}), [])
            self.assertEqual(pert.orden(fs, hechas={'E01'})[0], [['E02']])

    def test_lo_hecho_no_suma_al_camino_critico(self):
        with TemporaryDirectory() as tmp:
            total, ruta = pert.camino_critico(self.fichas(tmp), hechas={'E01'})
            self.assertEqual(total, 2.5)
            self.assertEqual(ruta, ['E02', 'T25999'])

    def test_el_informe_la_muestra_como_hecha_y_no_la_cuenta(self):
        with TemporaryDirectory() as tmp:
            texto = pert.informe(self.fichas(tmp), hechas={'E01'})
            self.assertIn('FICHAS: 2 pendientes · 1 hecha · secuencial 2,5 días', texto)
            self.assertIn('| ms-psp | hecha |', texto)

    def test_por_cli_con_hecha_repetida_y_con_comas(self):
        with TemporaryDirectory() as tmp:
            rutas = fichas(tmp, [('E01-a.md', E01), ('E02-b.md', E02), ('mi-actividad.md', E03)])
            hecho = subprocess.run(
                [sys.executable, str(SCRIPT), *[str(r) for r in rutas], '--hecha', 'E01,E02'],
                capture_output=True, text=True)
            self.assertEqual(hecho.returncode, 0, hecho.stderr)
            self.assertIn('FICHAS: 1 pendientes · 2 hechas', hecho.stdout)
            self.assertIn('ORDEN: T25999', hecho.stdout)


class Cli(unittest.TestCase):
    def correr(self, *rutas):
        return subprocess.run([sys.executable, str(SCRIPT), *[str(r) for r in rutas]],
                              capture_output=True, text=True)

    def test_un_lote_sano_sale_con_cero(self):
        with TemporaryDirectory() as tmp:
            rutas = fichas(tmp, [('E01-a.md', E01), ('E02-b.md', E02)])
            hecho = self.correr(*rutas)
            self.assertEqual(hecho.returncode, 0, hecho.stderr)
            self.assertIn('FICHAS: 2', hecho.stdout)

    def test_un_ciclo_sale_con_uno(self):
        with TemporaryDirectory() as tmp:
            rutas = fichas(tmp, [
                ('E04-a.md', '# E04 — a\n\n**Depende de:** E05\n**Estimación propuesta:** 1 día\n'),
                ('E05-b.md', '# E05 — b\n\n**Depende de:** E04\n**Estimación propuesta:** 1 día\n'),
            ])
            hecho = self.correr(*rutas)
            self.assertEqual(hecho.returncode, 1)
            self.assertIn('CICLO: E04, E05', hecho.stdout)

    def test_una_dependencia_faltante_sale_con_uno(self):
        with TemporaryDirectory() as tmp:
            rutas = fichas(tmp, [('E02-b.md', E02)])
            hecho = self.correr(*rutas)
            self.assertEqual(hecho.returncode, 1)
            self.assertIn('FALTAN: E02 depende de E01', hecho.stdout)

    def test_una_ficha_que_no_existe_sale_con_dos(self):
        hecho = self.correr('/tmp/no-existe-jamas.md')
        self.assertEqual(hecho.returncode, 2)
        self.assertIn('no existe', hecho.stderr)


if __name__ == '__main__':
    unittest.main()


class ProsaEnDependeDe(unittest.TestCase):
    def leer_dep(self, valor):
        with TemporaryDirectory() as tmp:
            texto = f'# E30 — x\n\n**Depende de:** {valor}\n**Estimación propuesta:** 1 día\n'
            return pert.leer(fichas(tmp, [('E30-x.md', texto)])[0])

    def test_lo_que_esta_entre_parentesis_es_explicacion(self):
        f = self.leer_dep('E01 (el código en el ítem) · T25874 (el adaptador, hoy sin commitear)')
        self.assertEqual(f['depende'], ['E01', 'T25874'])
        self.assertEqual(f['externas'], [])

    def test_un_link_markdown_no_cuenta_dos_veces(self):
        self.assertEqual(self.leer_dep('[E01](E01-contraparte.md)')['depende'], ['E01'])

    def test_un_trozo_sin_id_no_es_dependencia(self):
        f = self.leer_dep('— · El motor que reusa ya landeó, y las rutas existen')
        self.assertEqual((f['depende'], f['externas']), ([], []))

    def test_la_externa_con_proyecto_se_sigue_detectando(self):
        self.assertEqual(self.leer_dep('E01 · E14 de permisos PSP')['externas'],
                         [('E14', 'permisos PSP')])
