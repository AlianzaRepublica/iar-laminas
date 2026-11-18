"""Pruebas del armado del catálogo. Correr con:  python3 -m unittest discover -s herramientas -v"""
import datetime as dt
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import catalogo as c  # noqa: E402


class FechaDelNombre(unittest.TestCase):
    def test_fecha_valida(self):
        self.assertEqual(c.fecha_del_nombre('20261108-La-Grandeza-de-Tomar-la-Toalla-Lenin-Garcia'),
                         dt.date(2026, 11, 8))

    def test_sin_fecha(self):
        self.assertIsNone(c.fecha_del_nombre('Predica-del-domingo'))

    def test_fecha_imposible(self):
        self.assertIsNone(c.fecha_del_nombre('20261340-Algo'))


class LibrosDe(unittest.TestCase):
    def test_un_libro(self):
        self.assertEqual(c.libros_de('Juan 3:1-21 (RV60)'), ['Juan'])

    def test_1_juan_no_es_juan(self):
        self.assertEqual(c.libros_de('1 Juan 4:8'), ['1 Juan'])

    def test_juan_y_1_juan(self):
        self.assertEqual(c.libros_de('Juan 3:16; 1 Juan 4:8'), ['Juan', '1 Juan'])

    def test_varios_en_orden_biblico(self):
        self.assertEqual(c.libros_de('Proverbios 10:1; Génesis 27:41 (NTV)'), ['Génesis', 'Proverbios'])

    def test_continuaciones_sin_libro(self):
        self.assertEqual(c.libros_de('1 Samuel 18:20–29; 25:44; 2 Samuel 3:13–16; 6:16, 20–23 (RV60)'),
                         ['1 Samuel', '2 Samuel'])

    def test_base_expositiva(self):
        self.assertEqual(c.libros_de('Mateo 18:1-5 (RV60) · base expositiva: 1 Crónicas 28–29'),
                         ['1 Crónicas', 'Mateo'])

    def test_tres_libros(self):
        self.assertEqual(c.libros_de('Marcos 7:9-13; Génesis 45:9-11; Juan 19:25-27 (NTV)'),
                         ['Génesis', 'Marcos', 'Juan'])

    def test_sin_tildes(self):
        self.assertEqual(c.libros_de('Genesis 1:1; Isaias 53'), ['Génesis', 'Isaías'])

    def test_salmo_singular(self):
        self.assertEqual(c.libros_de('Salmo 23'), ['Salmos'])

    def test_cantar_de_los_cantares(self):
        self.assertEqual(c.libros_de('Cantar de los Cantares 2:15'), ['Cantares'])
        self.assertEqual(c.libros_de('Cantares 2:15 (RV60)'), ['Cantares'])

    def test_numerales_romanos_y_ordinales(self):
        self.assertEqual(c.libros_de('II Samuel 7; 1ra. Corintios 13; Primera de Pedro 2'),
                         ['2 Samuel', '1 Corintios', '1 Pedro'])

    def test_libro_numerado_sin_numero_no_se_adivina(self):
        self.assertEqual(c.libros_de('Samuel 3'), [])

    def test_versiculo_pegado_a_otro_libro(self):
        self.assertEqual(c.libros_de('Juan 3:1 Romanos 5:8'), ['Juan', 'Romanos'])

    def test_vacio(self):
        self.assertEqual(c.libros_de(''), [])


class Predicadores(unittest.TestCase):
    def test_dos_con_y(self):
        self.assertEqual(c.separar_predicadores('Pr. Luis Solís y Jacqueline Hernández', {}),
                         ['Pr. Luis Solís', 'Jacqueline Hernández'])

    def test_alias(self):
        alias = {c.clave('Jonathan Ricardo Proaño Alcívar'): 'Jonathan Proaño'}
        self.assertEqual(c.separar_predicadores('Jonathan Ricardo Proaño Alcívar', alias), ['Jonathan Proaño'])

    def test_coma_y_ampersand(self):
        self.assertEqual(c.separar_predicadores('A, B & C y D', {}), ['A', 'B', 'C', 'D'])

    def test_sin_repetidos(self):
        self.assertEqual(c.separar_predicadores('Ana y Ana', {}), ['Ana'])


class Etiquetas(unittest.TestCase):
    VOCAB = ['Familia', 'Padres', 'Fe', 'Restauración']

    def test_normaliza_mayusculas_y_tildes(self):
        self.assertEqual(c.normalizar_etiquetas(['familia', 'restauracion'], self.VOCAB),
                         (['Familia', 'Restauración'], []))

    def test_desconocida_se_descarta(self):
        etiquetas, avisos = c.normalizar_etiquetas(['Familia', 'Viajes'], self.VOCAB)
        self.assertEqual(etiquetas, ['Familia'])
        self.assertEqual(len(avisos), 1)
        self.assertIn('Viajes', avisos[0])

    def test_maximo_tres(self):
        etiquetas, avisos = c.normalizar_etiquetas(['Familia', 'Padres', 'Fe', 'Restauración'], self.VOCAB)
        self.assertEqual(etiquetas, ['Familia', 'Padres', 'Fe'])
        self.assertEqual(len(avisos), 1)

    def test_repetidas(self):
        self.assertEqual(c.normalizar_etiquetas(['Fe', 'fe'], self.VOCAB), (['Fe'], []))


class TituloDesdeNombre(unittest.TestCase):
    def test_quita_predicador_conocido(self):
        self.assertEqual(c.titulo_desde_nombre('20261122-Un-PowerPoint-Juan-Perez', ['Pr. Juan Pérez']),
                         'Un PowerPoint')

    def test_sin_predicador(self):
        self.assertEqual(c.titulo_desde_nombre('20261122-un-powerpoint', []), 'Un powerpoint')


FICHAS = c.Fichas(etiquetas=['Familia', 'Servicio', 'Iglesia'],
                  alias={c.clave('Jonathan Ricardo Proaño Alcívar'): 'Jonathan Proaño'},
                  sermones={})
META_SERMON = c.Meta(
    titulo='La grandeza de tomar la toalla', autor='Pr. Lenin García',
    asunto='Láminas del sermón «La grandeza de tomar la toalla», predicado por Pr. Lenin García en la '
           'Iglesia Alianza República el domingo 8 de noviembre de 2026. Pasaje: Juan 13:1-17 (RV60).',
    creador='Jonathan Proaño, con asistencia de Claude Code (skill /sermon v1.4.1)', paginas=15)
META_POWERPOINT = c.Meta(titulo='Presentación1', autor='HP', asunto='',
                         creador='Microsoft® PowerPoint® para Microsoft 365', paginas=20)
ID = '20261108-La-Grandeza-de-Tomar-la-Toalla-Lenin-Garcia'
FECHA = dt.date(2026, 11, 8)


class ArmarEntrada(unittest.TestCase):
    def test_pdf_de_sermon_usa_sus_metadatos(self):
        e, pagina, avisos = c.armar_entrada(ID, FECHA, META_SERMON, {'etiquetas': ['Servicio']}, FICHAS)
        self.assertEqual(e['titulo'], 'La grandeza de tomar la toalla')
        self.assertEqual(e['predicadores'], ['Pr. Lenin García'])
        self.assertEqual(e['pasaje'], 'Juan 13:1-17 (RV60)')
        self.assertEqual(e['libros'], ['Juan'])
        self.assertEqual((e['fecha'], e['dia']), ('2026-11-08', 'domingo'))
        self.assertEqual(e['etiquetas'], ['Servicio'])
        self.assertEqual(e['origen'], 'sermon')
        self.assertEqual(pagina, 1)
        self.assertEqual(avisos, [])

    def test_la_ficha_gana(self):
        ficha = {'titulo': 'Otro título', 'predicador': 'Jonathan Ricardo Proaño Alcívar',
                 'pasaje': 'Hechos 2:42-47', 'etiquetas': ['Iglesia']}
        e, _, avisos = c.armar_entrada(ID, FECHA, META_SERMON, ficha, FICHAS)
        self.assertEqual((e['titulo'], e['predicadores'], e['pasaje'], e['libros']),
                         ('Otro título', ['Jonathan Proaño'], 'Hechos 2:42-47', ['Hechos']))
        self.assertEqual(avisos, [])

    def test_powerpoint_no_usa_title_ni_author(self):
        e, _, avisos = c.armar_entrada('20261122-Un-PowerPoint-Juan-Perez', dt.date(2026, 11, 22),
                                       META_POWERPOINT, {}, FICHAS)
        self.assertEqual(e['origen'], 'otro')
        self.assertEqual(e['predicadores'], [])
        self.assertEqual(e['titulo'], 'Un PowerPoint Juan Perez')
        self.assertIsNone(e['pasaje'])
        self.assertEqual(len(avisos), 4)  # predicador, título, pasaje y etiquetas

    def test_powerpoint_con_ficha_completa(self):
        ficha = {'titulo': 'Un PowerPoint', 'predicador': 'Juan Pérez', 'pasaje': 'Hechos 2:42-47',
                 'etiquetas': ['Iglesia'], 'portada': 2}
        e, pagina, avisos = c.armar_entrada('20261122-Un-PowerPoint-Juan-Perez', dt.date(2026, 11, 22),
                                            META_POWERPOINT, ficha, FICHAS)
        self.assertEqual((e['titulo'], e['predicadores'], pagina, avisos),
                         ('Un PowerPoint', ['Juan Pérez'], 2, []))

    def test_portada_fuera_de_rango(self):
        _, pagina, avisos = c.armar_entrada(ID, FECHA, META_SERMON, {'etiquetas': ['Servicio'], 'portada': 99}, FICHAS)
        self.assertEqual(pagina, 1)
        self.assertEqual(len(avisos), 1)

    def test_dos_predicadores_en_author(self):
        meta = c.Meta(titulo='El mejor papá del mundo', autor='Pr. Luis Solís y Jacqueline Hernández',
                      asunto='… Pasaje: Mateo 1:18–25 (RV60).', creador='… (skill /sermon v1.4.1)', paginas=38)
        e, _, _ = c.armar_entrada('20260621-El-Mejor-Papa-del-Mundo-Luis-Solis', dt.date(2026, 6, 21),
                                  meta, {'etiquetas': ['Familia']}, FICHAS)
        self.assertEqual(e['predicadores'], ['Pr. Luis Solís', 'Jacqueline Hernández'])


class CargarFichas(unittest.TestCase):
    def escribir(self, texto):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        ruta = Path(carpeta.name) / 'fichas.yml'
        ruta.write_text(texto, encoding='utf-8')
        return ruta

    def test_valida(self):
        fichas, avisos = c.cargar_fichas(self.escribir(
            'etiquetas: [Familia]\n'
            'predicadores:\n  Jonathan Ricardo Proaño Alcívar: Jonathan Proaño\n'
            'sermones:\n  20261108-X:\n    etiquetas: [Familia]\n'))
        self.assertEqual(fichas.etiquetas, ['Familia'])
        self.assertEqual(fichas.alias[c.clave('Jonathan Ricardo Proaño Alcívar')], 'Jonathan Proaño')
        self.assertEqual(fichas.sermones['20261108-X'], {'etiquetas': ['Familia']})
        self.assertEqual(avisos, [])

    def test_yaml_roto_es_fatal(self):
        with self.assertRaises(c.ErrorFatal):
            c.cargar_fichas(self.escribir('etiquetas: [Familia\n'))

    def test_etiquetas_no_lista_es_fatal(self):
        with self.assertRaises(c.ErrorFatal):
            c.cargar_fichas(self.escribir('sermones:\n  20261108-X:\n    etiquetas: Familia\n'))

    def test_portada_invalida_es_fatal(self):
        with self.assertRaises(c.ErrorFatal):
            c.cargar_fichas(self.escribir('sermones:\n  20261108-X:\n    portada: cero\n'))

    def test_campo_desconocido_avisa(self):
        _, avisos = c.cargar_fichas(self.escribir('sermones:\n  20261108-X:\n    tema: Familia\n'))
        self.assertEqual(len(avisos), 1)

    def test_sin_archivo_avisa(self):
        fichas, avisos = c.cargar_fichas(Path('/no/existe/fichas.yml'))
        self.assertEqual(fichas.sermones, {})
        self.assertEqual(len(avisos), 1)

    def test_ficha_vacia_es_valida(self):
        fichas, _ = c.cargar_fichas(self.escribir('sermones:\n  20261108-X:\n'))
        self.assertEqual(fichas.sermones['20261108-X'], {})


def pdf_minimo(titulo=None, autor=None, asunto=None, creador=None) -> bytes:
    """Un PDF válido de una página en blanco (160×90 pt), con metadatos ASCII opcionales."""
    objetos = [b'<< /Type /Catalog /Pages 2 0 R >>',
               b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
               b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 160 90] >>']
    info = {'Title': titulo, 'Author': autor, 'Subject': asunto, 'Creator': creador}
    campos = ' '.join(f'/{k} ({v})' for k, v in info.items() if v)
    if campos:
        objetos.append(f'<< {campos} >>'.encode('ascii'))
    pdf = bytearray(b'%PDF-1.4\n')
    posiciones = []
    for n, cuerpo in enumerate(objetos, start=1):
        posiciones.append(len(pdf))
        pdf += f'{n} 0 obj\n'.encode() + cuerpo + b'\nendobj\n'
    xref = len(pdf)
    pdf += f'xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n'.encode()
    for p in posiciones:
        pdf += f'{p:010d} 00000 n \n'.encode()
    info_ref = f' /Info {len(objetos)} 0 R' if campos else ''
    pdf += f'trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R{info_ref} >>\nstartxref\n{xref}\n%%EOF\n'.encode()
    return bytes(pdf)


@unittest.skipUnless(shutil.which('pdfinfo') and shutil.which('pdftoppm'), 'requiere poppler-utils')
class Construir(unittest.TestCase):
    def test_arma_catalogo_portadas_y_pdf(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / 'repo'
            mes = raiz / '2026' / '11 Noviembre 2026'
            mes.mkdir(parents=True)
            (mes / '20261108-Prueba-Ana-Paz.pdf').write_bytes(pdf_minimo(
                titulo='Prueba', autor='Ana Paz', asunto='Pasaje: Juan 1:1 (RV60).', creador='skill /sermon v9'))
            (mes / 'sin-fecha.pdf').write_bytes(pdf_minimo())
            (raiz / 'fichas.yml').write_text(
                'etiquetas: [Fe]\nsermones:\n'
                '  20261108-Prueba-Ana-Paz:\n    etiquetas: [Fe]\n'
                '  20990101-Huerfana:\n    etiquetas: [Fe]\n', encoding='utf-8')
            salida = raiz / '_site'
            res = c.construir(raiz, salida, 'https://ejemplo.org/laminas/')
            cat = json.loads((salida / 'catalogo.json').read_text(encoding='utf-8'))
            self.assertEqual(cat['version'], 1)
            self.assertEqual([s['id'] for s in cat['sermones']], ['20261108-Prueba-Ana-Paz'])
            s = cat['sermones'][0]
            self.assertEqual((s['titulo'], s['predicadores'], s['libros'], s['etiquetas']),
                             ('Prueba', ['Ana Paz'], ['Juan'], ['Fe']))
            self.assertEqual(s['pdf'], 'https://ejemplo.org/laminas/pdf/20261108-Prueba-Ana-Paz.pdf')
            self.assertEqual(s['portada'], 'https://ejemplo.org/laminas/portadas/20261108-Prueba-Ana-Paz.webp')
            self.assertEqual((s['portadaAncho'], s['portadaAlto'], s['paginas']), (800, 450, 1))
            self.assertEqual(list(s), ['id', 'titulo', 'predicadores', 'fecha', 'dia', 'pasaje', 'libros',
                                       'etiquetas', 'pdf', 'portada', 'portadaAncho', 'portadaAlto',
                                       'paginas', 'bytes', 'origen', 'avisos'])
            self.assertEqual((cat['libros'], cat['etiquetas']), (['Juan'], ['Fe']))
            self.assertTrue((salida / 'pdf' / '20261108-Prueba-Ana-Paz.pdf').exists())
            self.assertEqual((salida / 'portadas' / '20261108-Prueba-Ana-Paz.webp').read_bytes()[8:12], b'WEBP')
            self.assertTrue((salida / 'index.html').exists())
            self.assertEqual([r for r, _ in res.omitidos], ['2026/11 Noviembre 2026/sin-fecha.pdf'])
            self.assertTrue(any('20990101-Huerfana' in a for a in res.avisos_generales))

    def test_pdf_danado_es_fatal(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / 'repo'
            raiz.mkdir()
            (raiz / '20261108-Roto.pdf').write_bytes(b'esto no es un pdf')
            with self.assertRaises(c.ErrorFatal):
                c.construir(raiz, raiz / '_site', 'https://ejemplo.org/')

    def test_no_borra_una_carpeta_ajena(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / 'repo'
            raiz.mkdir()
            ajena = Path(tmp) / 'ajena'
            ajena.mkdir()
            (ajena / 'importante.txt').write_text('no me borres')
            with self.assertRaises(c.ErrorFatal):
                c.construir(raiz, ajena, 'https://ejemplo.org/')
            self.assertTrue((ajena / 'importante.txt').exists())


if __name__ == '__main__':
    unittest.main()
