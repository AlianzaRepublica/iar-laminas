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
from dataclasses import dataclass, field
from pathlib import Path

import yaml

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


CAMPOS_FICHA = {'titulo', 'predicador', 'predicadores', 'pasaje', 'etiquetas', 'portada'}


# ── fichas.yml ─────────────────────────────────────────────────────────────

@dataclass
class Fichas:
    etiquetas: list[str] = field(default_factory=list)
    alias: dict[str, str] = field(default_factory=dict)       # clave(nombre) → nombre para mostrar
    sermones: dict[str, dict] = field(default_factory=dict)   # id → ficha


def _es_texto(valor) -> bool:
    return isinstance(valor, str) and valor.strip() != ''


def _validar_ficha(id_: str, ficha: dict, archivo: str) -> None:
    for campo in ('titulo', 'predicador', 'pasaje'):
        if campo in ficha and not _es_texto(ficha[campo]):
            raise ErrorFatal(f'{archivo}: en {id_}, «{campo}» debe ser un texto')
    for campo in ('predicadores', 'etiquetas'):
        if campo in ficha and not (isinstance(ficha[campo], list) and all(_es_texto(x) for x in ficha[campo])):
            raise ErrorFatal(f'{archivo}: en {id_}, «{campo}» debe ser una lista de textos, p. ej. [Familia, Fe]')
    portada = ficha.get('portada', 1)
    if isinstance(portada, bool) or not isinstance(portada, int) or portada < 1:
        raise ErrorFatal(f'{archivo}: en {id_}, «portada» debe ser un número de página (1, 2, …)')


def cargar_fichas(ruta: Path) -> tuple[Fichas, list[str]]:
    """Lee y valida fichas.yml. Devuelve (fichas, avisos); lanza ErrorFatal si está roto."""
    if not ruta.exists():
        return Fichas(), [f'no existe {ruta.name}: ningún sermón tendrá etiquetas']
    try:
        datos = yaml.safe_load(ruta.read_text(encoding='utf-8')) or {}
    except yaml.YAMLError as e:
        raise ErrorFatal(f'{ruta.name} no es YAML válido: {e}') from e
    if not isinstance(datos, dict):
        raise ErrorFatal(f'{ruta.name} debe tener las secciones etiquetas, predicadores y sermones')
    avisos = []
    sobrantes = set(datos) - {'etiquetas', 'predicadores', 'sermones'}
    if sobrantes:
        avisos.append(f'{ruta.name}: secciones desconocidas {sorted(sobrantes)} (se ignoran)')
    etiquetas = datos.get('etiquetas') or []
    if not isinstance(etiquetas, list) or not all(_es_texto(e) for e in etiquetas):
        raise ErrorFatal(f'{ruta.name}: «etiquetas» debe ser una lista de textos')
    alias = datos.get('predicadores') or {}
    if not isinstance(alias, dict) or not all(_es_texto(k) and _es_texto(v) for k, v in alias.items()):
        raise ErrorFatal(f'{ruta.name}: «predicadores» debe ser un mapa «nombre en el PDF: nombre para mostrar»')
    sermones = datos.get('sermones') or {}
    if not isinstance(sermones, dict):
        raise ErrorFatal(f'{ruta.name}: «sermones» debe ser un mapa «nombre del PDF: ficha»')
    limpias = {}
    for id_, ficha in sermones.items():
        id_ = str(id_)
        ficha = {} if ficha is None else ficha
        if not isinstance(ficha, dict):
            raise ErrorFatal(f'{ruta.name}: la ficha de {id_} debe ser un mapa de campos')
        _validar_ficha(id_, ficha, ruta.name)
        extras = set(ficha) - CAMPOS_FICHA
        if extras:
            avisos.append(f'{id_}: campos desconocidos {sorted(extras)} en su ficha (se ignoran)')
        limpias[id_] = ficha
    return Fichas([e.strip() for e in etiquetas],
                  {clave(k): v.strip() for k, v in alias.items()},
                  limpias), avisos


# ── Armado de un sermón ────────────────────────────────────────────────────

@dataclass
class Meta:
    """Lo que interesa de `pdfinfo`."""
    titulo: str = ''
    autor: str = ''
    asunto: str = ''
    creador: str = ''
    paginas: int = 0


RE_PASAJE = re.compile(r'Pasaje:\s*(.+?)\s*\.?\s*$', re.S)


def armar_entrada(id_: str, fecha: dt.date, meta: Meta, ficha: dict,
                  fichas: Fichas) -> tuple[dict, int, list[str]]:
    """Datos de un sermón: ficha → metadatos de /sermon → nombre del archivo.

    Devuelve (entrada, página de la portada, avisos). No toca el disco."""
    avisos: list[str] = []
    origen = 'sermon' if '/sermon' in meta.creador else 'otro'
    de_sermon = origen == 'sermon'

    if 'predicadores' in ficha:
        predicadores = unicos(_con_alias(n, fichas.alias) for n in ficha['predicadores'])
    elif 'predicador' in ficha:
        predicadores = separar_predicadores(ficha['predicador'], fichas.alias)
    elif de_sermon and meta.autor.strip():
        predicadores = separar_predicadores(meta.autor, fichas.alias)
    else:
        predicadores = []
        avisos.append('falta el predicador (agrégalo en su ficha)')

    if 'titulo' in ficha:
        titulo = ficha['titulo'].strip()
    elif de_sermon and meta.titulo.strip():
        titulo = meta.titulo.strip()
    else:
        titulo = titulo_desde_nombre(id_, predicadores)
        avisos.append('título tomado del nombre del archivo (escríbelo con tildes en su ficha)')

    pasaje = ficha['pasaje'].strip() if 'pasaje' in ficha else None
    if pasaje is None and de_sermon:
        m = RE_PASAJE.search(meta.asunto)
        pasaje = m[1].strip() if m else None
    if not pasaje:
        pasaje = None
        avisos.append('falta el pasaje (sin él no aparece en el filtro por libro)')
    libros = libros_de(pasaje or '')
    if pasaje and not libros:
        avisos.append(f'no reconocí ningún libro de la Biblia en el pasaje «{pasaje}»')

    etiquetas, avisos_etiquetas = normalizar_etiquetas(ficha.get('etiquetas', []), fichas.etiquetas)
    avisos += avisos_etiquetas
    if not etiquetas:
        avisos.append('sin etiquetas (agrégalas en su ficha)')

    pagina = ficha.get('portada', 1)
    if pagina > meta.paginas:
        avisos.append(f'la portada pide la página {pagina}, pero el PDF tiene {meta.paginas}; se usa la 1')
        pagina = 1

    entrada = {
        'id': id_,
        'titulo': titulo,
        'predicadores': predicadores,
        'fecha': fecha.isoformat(),
        'dia': DIAS[fecha.weekday()],
        'pasaje': pasaje,
        'libros': libros,
        'etiquetas': etiquetas,
        'origen': origen,
    }
    return entrada, pagina, avisos
