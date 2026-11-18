"""Pruebas del armado del catálogo. Correr con:  python3 -m unittest discover -s herramientas -v"""
import datetime as dt
import sys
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


if __name__ == '__main__':
    unittest.main()
