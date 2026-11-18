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

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote, urljoin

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


BASE_URL = 'https://alianzarepublica.github.io/iar-laminas/'
REPO_URL = 'https://github.com/AlianzaRepublica/iar-laminas'
LICENCIA = {'nombre': 'CC BY-NC-SA 4.0', 'url': 'https://creativecommons.org/licenses/by-nc-sa/4.0/deed.es'}
ANCHO_PORTADA = 800


# ── PDF y portadas ─────────────────────────────────────────────────────────

CLAVES_PDFINFO = ('Title', 'Subject', 'Keywords', 'Author', 'Creator', 'Producer', 'CreationDate',
                  'ModDate', 'Custom Metadata', 'Metadata Stream', 'Tagged', 'UserProperties',
                  'Suspects', 'Form', 'JavaScript', 'Pages', 'Encrypted', 'Page size', 'Page rot',
                  'File size', 'Optimized', 'PDF version')
RE_LINEA_PDFINFO = re.compile(r'^(' + '|'.join(map(re.escape, CLAVES_PDFINFO)) + r'):\s*(.*)$')


def leer_pdfinfo(pdf: Path) -> Meta:
    r = subprocess.run(['pdfinfo', '-enc', 'UTF-8', str(pdf)], capture_output=True)
    if r.returncode != 0:
        detalle = r.stderr.decode('utf-8', 'replace').strip()
        raise ErrorFatal(f'no pude leer {pdf.name} (¿PDF dañado?): {detalle}')
    campos: dict[str, str] = {}
    ultima = None
    for linea in r.stdout.decode('utf-8', 'replace').splitlines():
        m = RE_LINEA_PDFINFO.match(linea)
        if m:
            ultima = m[1]
            campos.setdefault(ultima, m[2].strip())
        elif ultima:  # un valor con saltos de línea continúa en la línea siguiente
            campos[ultima] = (campos[ultima] + ' ' + linea.strip()).strip()
    try:
        paginas = int(campos.get('Pages', '0'))
    except ValueError:
        paginas = 0
    if paginas < 1:
        raise ErrorFatal(f'{pdf.name} no tiene páginas legibles')
    return Meta(campos.get('Title', ''), campos.get('Author', ''), campos.get('Subject', ''),
                campos.get('Creator', ''), paginas)


def renderizar_portada(pdf: Path, pagina: int, destino: Path) -> tuple[int, int]:
    """Página `pagina` del PDF → WebP de ANCHO_PORTADA px de ancho. Devuelve (ancho, alto)."""
    from PIL import Image  # solo hace falta aquí; las pruebas de reglas no lo necesitan

    with tempfile.TemporaryDirectory() as tmp:
        prefijo = Path(tmp) / 'portada'
        r = subprocess.run(['pdftoppm', '-f', str(pagina), '-l', str(pagina), '-singlefile',
                            '-scale-to-x', str(ANCHO_PORTADA), '-scale-to-y', '-1', '-png',
                            str(pdf), str(prefijo)], capture_output=True)
        png = prefijo.with_suffix('.png')
        if r.returncode != 0 or not png.exists():
            detalle = r.stderr.decode('utf-8', 'replace').strip()
            raise ErrorFatal(f'no pude generar la portada de {pdf.name}: {detalle}')
        with Image.open(png) as imagen:
            rgb = imagen.convert('RGB')
        destino.parent.mkdir(parents=True, exist_ok=True)
        rgb.save(destino, 'WEBP', quality=80, method=6)
        return rgb.size


# ── Salida para GitHub Pages ───────────────────────────────────────────────

@dataclass
class Resultado:
    sermones: list[dict]
    omitidos: list[tuple[str, str]]       # (ruta, motivo)
    avisos_generales: list[str]
    avisos_por_id: dict[str, list[str]]


def buscar_pdfs(raiz: Path, excluir: Path) -> list[Path]:
    """Todos los PDF del repo, en orden, sin entrar a `_*`, `.*`, herramientas/ ni la salida."""
    pdfs = []
    for carpeta, subcarpetas, archivos in os.walk(raiz):
        actual = Path(carpeta)
        subcarpetas[:] = sorted(n for n in subcarpetas
                                if not n.startswith(('_', '.')) and n != 'herramientas'
                                and (actual / n).resolve() != excluir)
        pdfs += [actual / a for a in sorted(archivos) if a.lower().endswith('.pdf')]
    return pdfs


def preparar_salida(raiz: Path, salida: Path) -> None:
    """Vacía la carpeta de salida sin arriesgar nada que no sea una salida anterior."""
    if salida == raiz or raiz.is_relative_to(salida):
        raise ErrorFatal(f'la salida ({salida}) no puede ser el repo ni contenerlo')
    if salida.exists():
        if any(salida.iterdir()) and not (salida / 'catalogo.json').exists():
            raise ErrorFatal(f'{salida} ya existe y no parece una salida anterior; elige otra carpeta')
        shutil.rmtree(salida)
    (salida / 'pdf').mkdir(parents=True)
    (salida / 'portadas').mkdir()


def pagina_indice(total: int) -> str:
    return f'''<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Láminas de nuestros sermones · Iglesia Alianza República</title>
<style>body{{font:17px/1.6 system-ui,sans-serif;max-width:38rem;margin:4rem auto;padding:0 1.25rem;color:#1b1a1a}}a{{color:#B51740}}</style>
</head>
<body>
<h1>Láminas de nuestros sermones</h1>
<p>Aquí se publican las láminas de la Iglesia Alianza República ({total} sermones): cada PDF, su portada y el <a href="catalogo.json">catálogo</a> que usa nuestra web.</p>
<p>Para explorarlas, entra al repositorio: <a href="{REPO_URL}">github.com/AlianzaRepublica/iar-laminas</a>.</p>
<p><small>Licencia <a href="{LICENCIA['url']}">{LICENCIA['nombre']}</a>.</small></p>
</body>
</html>
'''


def construir(raiz: Path, salida: Path, base_url: str) -> Resultado:
    raiz, salida = raiz.resolve(), salida.resolve()
    fichas, avisos_generales = cargar_fichas(raiz / 'fichas.yml')
    pdfs = buscar_pdfs(raiz, salida)
    preparar_salida(raiz, salida)
    sermones: list[dict] = []
    omitidos: list[tuple[str, str]] = []
    avisos_por_id: dict[str, list[str]] = {}
    vistos: dict[str, str] = {}
    for pdf in pdfs:
        id_, ruta = pdf.stem, pdf.relative_to(raiz).as_posix()
        fecha = fecha_del_nombre(id_)
        if fecha is None:
            omitidos.append((ruta, 'el nombre no empieza con la fecha (AAAAMMDD-); no se publica'))
            continue
        if id_ in vistos:
            omitidos.append((ruta, f'ya hay otro PDF con el mismo nombre ({vistos[id_]}); no se publica'))
            continue
        vistos[id_] = ruta
        meta = leer_pdfinfo(pdf)
        entrada, pagina, avisos = armar_entrada(id_, fecha, meta, fichas.sermones.get(id_, {}), fichas)
        ancho, alto = renderizar_portada(pdf, pagina, salida / 'portadas' / f'{id_}.webp')
        shutil.copyfile(pdf, salida / 'pdf' / f'{id_}.pdf')
        origen = entrada.pop('origen')
        sermones.append({
            **entrada,
            'pdf': urljoin(base_url, f'pdf/{quote(id_)}.pdf'),
            'portada': urljoin(base_url, f'portadas/{quote(id_)}.webp'),
            'portadaAncho': ancho,
            'portadaAlto': alto,
            'paginas': meta.paginas,
            'bytes': pdf.stat().st_size,
            'origen': origen,
            'avisos': avisos,
        })
        if avisos:
            avisos_por_id[id_] = avisos
    for id_ in sorted(set(fichas.sermones) - set(vistos)):
        avisos_generales.append(f'la ficha «{id_}» no tiene PDF (¿se renombró o se borró el archivo?)')
    sermones.sort(key=lambda s: s['id'])
    sermones.sort(key=lambda s: s['fecha'], reverse=True)
    presentes = {libro for s in sermones for libro in s['libros']}
    catalogo = {
        'version': 1,
        'generado': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'base': base_url,
        'repo': REPO_URL,
        'licencia': LICENCIA,
        'etiquetas': fichas.etiquetas,
        'libros': [libro for libro in ORDEN_LIBROS if libro in presentes],
        'sermones': sermones,
    }
    (salida / 'catalogo.json').write_text(json.dumps(catalogo, ensure_ascii=False, indent=2) + '\n',
                                         encoding='utf-8')
    (salida / 'index.html').write_text(pagina_indice(len(sermones)), encoding='utf-8')
    return Resultado(sermones, omitidos, avisos_generales, avisos_por_id)


# ── Informe y línea de comandos ────────────────────────────────────────────

def _escapar(texto: str, propiedad: bool = False) -> str:
    """Escapa texto para los comandos de GitHub Actions (::warning …)."""
    texto = texto.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A')
    return texto.replace(':', '%3A').replace(',', '%2C') if propiedad else texto


def informar(res: Resultado, en_actions: bool, resumen: str | None) -> None:
    filas = ([('omitido', ruta, motivo) for ruta, motivo in res.omitidos]
             + [('aviso', 'fichas.yml', a) for a in res.avisos_generales]
             + [('aviso', id_, a) for id_, avisos in res.avisos_por_id.items() for a in avisos])
    total_avisos = sum(1 for tipo, _, _ in filas if tipo == 'aviso')
    print(f'{len(res.sermones)} sermones publicados · {len(res.omitidos)} omitidos · {total_avisos} avisos')
    for tipo, quien, texto in filas:
        print(f'  [{tipo}] {quien}: {texto}')
        if en_actions:
            print(f'::warning title={_escapar(quien, True)}::{_escapar(texto)}')
    if resumen:
        with open(resumen, 'a', encoding='utf-8') as f:
            f.write(f'## Catálogo de láminas\n\n**{len(res.sermones)}** sermones publicados · '
                    f'**{len(res.omitidos)}** omitidos · **{total_avisos}** avisos\n\n')
            if not filas:
                f.write('Todo en orden: ningún aviso. ✅\n')
                return
            f.write('| Tipo | Archivo | Qué pasó |\n|---|---|---|\n')
            for tipo, quien, texto in filas:
                limpio = texto.replace('|', r'\|')
                f.write(f'| {tipo} | `{quien}` | {limpio} |\n')


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description='Arma el catálogo y las portadas de las láminas.')
    ap.add_argument('--raiz', type=Path, default=Path(__file__).resolve().parent.parent,
                    help='carpeta del repo (por defecto, la que contiene herramientas/)')
    ap.add_argument('--salida', type=Path, help='carpeta de salida (por defecto, RAIZ/_site)')
    ap.add_argument('--base-url', default=BASE_URL, help='URL pública donde quedará la salida')
    a = ap.parse_args(argv)
    raiz = a.raiz.resolve()
    salida = (a.salida or raiz / '_site').resolve()
    en_actions = os.environ.get('GITHUB_ACTIONS') == 'true'
    try:
        res = construir(raiz, salida, a.base_url.rstrip('/') + '/')
    except ErrorFatal as e:
        print(f'ERROR: {e}', file=sys.stderr)
        if en_actions:
            print(f'::error title=Catálogo de láminas::{_escapar(str(e))}')
        return 1
    informar(res, en_actions, os.environ.get('GITHUB_STEP_SUMMARY'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
