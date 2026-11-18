#!/usr/bin/env python3
"""Arma el catálogo y las portadas de las láminas para publicarlos en GitHub Pages.

Recorre los PDF del repo y completa los datos de cada sermón con esta prioridad:
fichas.yml → metadatos del PDF (solo si lo generó /sermon) → nombre del archivo.
Deja en la carpeta de salida:

    index.html · catalogo.json · portadas/<id>.webp · pdf/<id>.pdf

Uso:
    python3 herramientas/catalogo.py [--raiz RAIZ] [--salida _site] [--base-url URL]

Requiere Python 3.12+, pyyaml, pillow y poppler-utils (pdfinfo, pdftoppm).
"""
from __future__ import annotations

import datetime as dt
import re
import unicodedata

MAX_ETIQUETAS = 3
DIAS = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo']


class ErrorFatal(Exception):
    """Algo impide publicar con confianza: fichas.yml roto o un PDF dañado."""


# ── Texto ──────────────────────────────────────────────────────────────────

def sin_tildes(texto: str) -> str:
    return ''.join(ch for ch in unicodedata.normalize('NFD', texto) if unicodedata.category(ch) != 'Mn')


def clave(texto: str) -> str:
    """Forma comparable: minúsculas, sin tildes y con espacios simples."""
    return re.sub(r'\s+', ' ', sin_tildes(texto).lower()).strip()


def slug(texto: str) -> str:
    return re.sub(r'[^a-z0-9]+', '-', clave(texto)).strip('-')


RE_TITULO = re.compile(r'^(?:pr|pra|ps|pastor|pastora|hno|hna|dr|dra|lcdo|lcda|ing|rev)\.?\s+', re.I)


def quitar_titulo(nombre: str) -> str:
    """«Pr. Luis Solís» → «Luis Solís»."""
    return RE_TITULO.sub('', nombre.strip())


def unicos(valores) -> list:
    salida = []
    for v in valores:
        if v not in salida:
            salida.append(v)
    return salida


# ── Nombre del archivo ─────────────────────────────────────────────────────

RE_NOMBRE = re.compile(r'^(\d{4})(\d{2})(\d{2})-(.+)$')


def fecha_del_nombre(id_: str) -> dt.date | None:
    """«20261108-Titulo-Predicador» → date(2026, 11, 8); None si no empieza con una fecha válida."""
    m = RE_NOMBRE.match(id_)
    if not m:
        return None
    try:
        return dt.date(int(m[1]), int(m[2]), int(m[3]))
    except ValueError:
        return None


def titulo_desde_nombre(id_: str, predicadores: list[str]) -> str:
    """Último recurso para el título: el nombre sin fecha ni predicador, con espacios."""
    m = RE_NOMBRE.match(id_)
    partes = (m[4] if m else id_).split('-')
    for nombre in predicadores:
        cola = slug(quitar_titulo(nombre)).split('-')
        if cola != [''] and len(partes) > len(cola) and [slug(p) for p in partes[-len(cola):]] == cola:
            partes = partes[:-len(cola)]
            break
    texto = ' '.join(p for p in partes if p).strip()
    return texto[:1].upper() + texto[1:]


# ── Libros de la Biblia ────────────────────────────────────────────────────

# (nombre canónico, número, variantes del nombre sin número: minúsculas y sin tildes)
LIBROS: list[tuple[str, int | None, tuple[str, ...]]] = [
    ('Génesis', None, ('genesis',)), ('Éxodo', None, ('exodo',)),
    ('Levítico', None, ('levitico',)), ('Números', None, ('numeros',)),
    ('Deuteronomio', None, ('deuteronomio',)), ('Josué', None, ('josue',)),
    ('Jueces', None, ('jueces',)), ('Rut', None, ('rut', 'ruth')),
    ('1 Samuel', 1, ('samuel',)), ('2 Samuel', 2, ('samuel',)),
    ('1 Reyes', 1, ('reyes',)), ('2 Reyes', 2, ('reyes',)),
    ('1 Crónicas', 1, ('cronicas',)), ('2 Crónicas', 2, ('cronicas',)),
    ('Esdras', None, ('esdras',)), ('Nehemías', None, ('nehemias',)),
    ('Ester', None, ('ester',)), ('Job', None, ('job',)),
    ('Salmos', None, ('salmos', 'salmo')), ('Proverbios', None, ('proverbios',)),
    ('Eclesiastés', None, ('eclesiastes',)),
    ('Cantares', None, ('cantar de los cantares', 'cantares')),
    ('Isaías', None, ('isaias',)), ('Jeremías', None, ('jeremias',)),
    ('Lamentaciones', None, ('lamentaciones',)), ('Ezequiel', None, ('ezequiel',)),
    ('Daniel', None, ('daniel',)), ('Oseas', None, ('oseas',)), ('Joel', None, ('joel',)),
    ('Amós', None, ('amos',)), ('Abdías', None, ('abdias',)), ('Jonás', None, ('jonas',)),
    ('Miqueas', None, ('miqueas',)), ('Nahúm', None, ('nahum',)),
    ('Habacuc', None, ('habacuc',)), ('Sofonías', None, ('sofonias',)),
    ('Hageo', None, ('hageo',)), ('Zacarías', None, ('zacarias',)),
    ('Malaquías', None, ('malaquias',)),
    ('Mateo', None, ('mateo',)), ('Marcos', None, ('marcos',)), ('Lucas', None, ('lucas',)),
    ('Juan', None, ('juan',)), ('Hechos', None, ('hechos de los apostoles', 'hechos')),
    ('Romanos', None, ('romanos',)),
    ('1 Corintios', 1, ('corintios',)), ('2 Corintios', 2, ('corintios',)),
    ('Gálatas', None, ('galatas',)), ('Efesios', None, ('efesios',)),
    ('Filipenses', None, ('filipenses',)), ('Colosenses', None, ('colosenses',)),
    ('1 Tesalonicenses', 1, ('tesalonicenses',)), ('2 Tesalonicenses', 2, ('tesalonicenses',)),
    ('1 Timoteo', 1, ('timoteo',)), ('2 Timoteo', 2, ('timoteo',)),
    ('Tito', None, ('tito',)), ('Filemón', None, ('filemon',)),
    ('Hebreos', None, ('hebreos',)), ('Santiago', None, ('santiago',)),
    ('1 Pedro', 1, ('pedro',)), ('2 Pedro', 2, ('pedro',)),
    ('1 Juan', 1, ('juan',)), ('2 Juan', 2, ('juan',)), ('3 Juan', 3, ('juan',)),
    ('Judas', None, ('judas',)), ('Apocalipsis', None, ('apocalipsis',)),
]
ORDEN_LIBROS = [nombre for nombre, _, _ in LIBROS]
_LIBRO_POR = {(num, v): nombre for nombre, num, variantes in LIBROS for v in variantes}
_VARIANTES = sorted({v for _, _, variantes in LIBROS for v in variantes}, key=len, reverse=True)
_PALABRAS_NUM = {'primera': 1, 'primero': 1, 'primer': 1, 'segunda': 2, 'segundo': 2,
                 'tercera': 3, 'tercero': 3, 'i': 1, 'ii': 2, 'iii': 3}
RE_LIBRO = re.compile(
    r'(?<!\w)(?:(?P<num>[123])\s*(?:ra|era|er|da|do|ro|a|o|ª|º)?\.?\s+'
    r'|(?P<pal>primera|primero|primer|segunda|segundo|tercera|tercero|iii|ii|i)\s+(?:de\s+)?)?'
    r'(?P<libro>' + '|'.join(re.escape(v).replace(r'\ ', r'\s+') for v in _VARIANTES) + r')(?!\w)'
)


def libros_de(pasaje: str) -> list[str]:
    """Libros citados en un pasaje, sin repetir y en orden bíblico."""
    encontrados = set()
    for m in RE_LIBRO.finditer(clave(pasaje or '')):
        num = int(m['num']) if m['num'] else _PALABRAS_NUM.get(m['pal'] or '')
        # Si el número no forma un libro («1 Romanos»), era un versículo pegado: se prueba sin número.
        nombre = _LIBRO_POR.get((num, m['libro'])) or _LIBRO_POR.get((None, m['libro']))
        if nombre:
            encontrados.add(nombre)
    return [n for n in ORDEN_LIBROS if n in encontrados]


# ── Predicadores y etiquetas ───────────────────────────────────────────────

RE_SEPARADOR = re.compile(r'\s+y\s+|\s*,\s*|\s*&\s*')


def _con_alias(nombre: str, alias: dict[str, str]) -> str:
    nombre = re.sub(r'\s+', ' ', nombre).strip()
    return alias.get(clave(nombre), nombre)


def separar_predicadores(texto: str, alias: dict[str, str]) -> list[str]:
    """«Pr. Luis Solís y Jacqueline Hernández» → dos nombres, con el alias aplicado.

    `alias` va indexado por clave(nombre original) → nombre para mostrar."""
    return unicos(_con_alias(p, alias) for p in RE_SEPARADOR.split(texto or '') if p.strip())


def normalizar_etiquetas(etiquetas: list[str], vocabulario: list[str]) -> tuple[list[str], list[str]]:
    """Etiquetas con la forma del vocabulario, sin repetir y como máximo MAX_ETIQUETAS.

    Devuelve (etiquetas, avisos)."""
    por_clave = {clave(e): e for e in vocabulario}
    salida, avisos = [], []
    for e in etiquetas:
        canon = por_clave.get(clave(str(e)))
        if canon is None:
            avisos.append(f'etiqueta desconocida «{e}» (no está en la lista de fichas.yml); se descarta')
        elif canon not in salida:
            salida.append(canon)
    if len(salida) > MAX_ETIQUETAS:
        avisos.append(f'tiene {len(salida)} etiquetas; se usan las {MAX_ETIQUETAS} primeras')
        salida = salida[:MAX_ETIQUETAS]
    return salida, avisos
