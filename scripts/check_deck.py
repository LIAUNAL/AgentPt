#!/usr/bin/env python3
"""Comprueba que el deck está íntegro antes de publicarlo.

    python3 scripts/check_deck.py                     # todas las comprobaciones
    python3 scripts/check_deck.py --no-browser        # solo las estáticas
    python3 scripts/check_deck.py --base origin/main  # y que ?v= cambió con el CSS o el JS

Solo usa la biblioteca estándar de Python 3. Dos comprobaciones se apoyan en
programas que, si faltan, se omiten con un aviso: que cada diapositiva cabe en
la ventana (Chrome, Chromium o Edge) y la sintaxis de app.js (Node.js). Con
--strict, que falte alguno de los dos es un fallo.

Termina con código 1 si alguna comprobación falla.
"""

import argparse
import functools
import http.server
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit

VOID_TAGS = {
    "area",
    "base",
    "br",
    "col",
    "embed",
    "hr",
    "img",
    "input",
    "link",
    "meta",
    "source",
    "track",
    "wbr",
}

# Tamaños de ventana en los que cada diapositiva debe caber sin scroll. El
# primero es la referencia del diseño; los otros dos, un portátil y un
# proyector habituales.
FIT_VIEWPORTS = [(1440, 900), (1280, 720), (1920, 1080)]


# ---------------------------------------------------------------- informe ---


class Report:
    """Acumula el resultado de cada grupo de comprobaciones y lo imprime."""

    def __init__(self):
        self.failed = False

    def section(self, title, problems, notes=(), detail=""):
        label = f"{title} ({detail})" if detail else title
        print(f"{'FALLA' if problems else 'ok   '}  {label}")
        for problem in problems:
            print(f"       - {problem}")
        for note in notes:
            print(f"       aviso: {note}")
        self.failed = self.failed or bool(problems)

    def skipped(self, title, reason):
        print(f"omite  {title}: {reason}")


# ------------------------------------------------------------ árbol HTML ---


class Node:
    def __init__(self, tag, attrs, parent, line):
        self.tag = tag
        self.attrs = attrs
        self.parent = parent
        self.line = line
        self.children = []  # nodos y cadenas de texto, en orden

    def get(self, name, default=None):
        return self.attrs.get(name, default)

    def classes(self):
        return (self.attrs.get("class") or "").split()

    def has_class(self, name):
        return name in self.classes()

    def iter(self):
        """Este nodo y todos sus descendientes, en orden de documento."""
        yield self
        for child in self.children:
            if isinstance(child, Node):
                yield from child.iter()

    def find_all(self, tag=None, cls=None):
        return [
            node
            for node in self.iter()
            if node is not self
            and (tag is None or node.tag == tag)
            and (cls is None or node.has_class(cls))
        ]

    def find(self, tag=None, cls=None):
        found = self.find_all(tag, cls)
        return found[0] if found else None

    def text(self):
        parts = []
        for child in self.children:
            parts.append(child.text() if isinstance(child, Node) else child)
        return re.sub(r"\s+", " ", "".join(parts)).strip()

    def inside(self, tag):
        node = self.parent
        while node is not None:
            if node.tag == tag:
                return True
            node = node.parent
        return False


class TreeBuilder(HTMLParser):
    """Construye el árbol y anota cada etiqueta sin cerrar o sin abrir.

    Es más estricto que un navegador a propósito: el navegador repara en
    silencio un </div> que falta, y la diapositiva siguiente queda dentro de
    la anterior.
    """

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#document", {}, None, 0)
        self.stack = [self.root]
        self.problems = []
        self.has_doctype = False

    def handle_decl(self, decl):
        if decl.lower().startswith("doctype"):
            self.has_doctype = True

    def _open(self, tag, attrs):
        node = Node(tag, dict(attrs), self.stack[-1], self.getpos()[0])
        self.stack[-1].children.append(node)
        return node

    def handle_starttag(self, tag, attrs):
        node = self._open(tag, attrs)
        if tag not in VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self._open(tag, attrs)

    def handle_endtag(self, tag):
        if tag in VOID_TAGS:
            return
        line = self.getpos()[0]
        open_tags = [node.tag for node in self.stack[1:]]
        if tag not in open_tags:
            self.problems.append(
                f"línea {line}: </{tag}> no cierra ninguna etiqueta abierta"
            )
            return
        while self.stack[-1].tag != tag:
            unclosed = self.stack.pop()
            self.problems.append(
                f"línea {unclosed.line}: <{unclosed.tag}> sigue abierta cuando "
                f"llega </{tag}> (línea {line})"
            )
        self.stack.pop()

    def handle_data(self, data):
        self.stack[-1].children.append(data)

    def close(self):
        super().close()
        for node in self.stack[1:]:
            self.problems.append(f"línea {node.line}: <{node.tag}> no se cierra")


def parse_html(source):
    builder = TreeBuilder()
    builder.feed(source)
    builder.close()
    return builder


# ------------------------------------------------------------- utilidades ---


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def exists_exact_case(root, relative):
    """True si la ruta existe con esas mismas mayúsculas y minúsculas.

    GitHub Pages distingue Logo.png de logo.png; macOS y Windows no, así que
    el error no se ve en local.
    """
    current = root
    for part in relative.split("/"):
        if part in ("", "."):
            continue
        try:
            if part not in os.listdir(current):
                return False
        except OSError:
            return False
        current = os.path.join(current, part)
    return True


def is_local(url):
    return bool(url) and not re.match(r"^(?:[a-z][a-z0-9+.-]*:|//|#)", url, re.I)


def local_path(url):
    return unquote(urlsplit(url).path)


def image_size(path):
    """(ancho, alto) de un PNG, JPEG, GIF o WebP; None si no se reconoce."""
    with open(path, "rb") as handle:
        head = handle.read(32)
        if head.startswith(b"\x89PNG\r\n\x1a\n"):
            return struct.unpack(">II", head[16:24])
        if head[:6] in (b"GIF87a", b"GIF89a"):
            return struct.unpack("<HH", head[6:10])
        if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
            handle.seek(12)
            chunk = handle.read(30)
            if chunk[:4] == b"VP8X":
                width = int.from_bytes(chunk[12:15], "little") + 1
                height = int.from_bytes(chunk[15:18], "little") + 1
                return width, height
            if chunk[:4] == b"VP8 ":
                width, height = struct.unpack("<HH", chunk[14:18])
                return width & 0x3FFF, height & 0x3FFF
            if chunk[:4] == b"VP8L":
                bits = int.from_bytes(chunk[9:13], "little")
                return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
            return None
        if head[:2] == b"\xff\xd8":
            handle.seek(2)
            while True:
                byte = handle.read(1)
                while byte and byte != b"\xff":
                    byte = handle.read(1)
                if not byte:
                    return None
                # JPEG permite bytes 0xFF de relleno antes del código de marcador
                while byte == b"\xff":
                    byte = handle.read(1)
                    if not byte:
                        return None
                code = byte[0]
                if code in (0xD8, 0x01) or 0xD0 <= code <= 0xD7:
                    continue
                if code in (0xD9, 0xDA):
                    return None
                size = handle.read(2)
                if len(size) < 2:
                    return None
                length = struct.unpack(">H", size)[0]
                if length < 2:
                    return None
                is_frame = 0xC0 <= code <= 0xCF and code not in (0xC4, 0xC8, 0xCC)
                if is_frame:
                    data = handle.read(5)
                    if len(data) < 5:
                        return None
                    height, width = struct.unpack(">HH", data[1:5])
                    return width, height
                handle.seek(length - 2, os.SEEK_CUR)
    return None


def fold(text):
    """Solo letras y cifras, sin tildes ni mayúsculas: clave para ordenar."""
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", plain.lower())


# ---------------------------------------------------------- comprobaciones ---


def check_structure(builder):
    problems = list(builder.problems)
    root = builder.root
    if not builder.has_doctype:
        problems.append("falta <!doctype html>")
    html_node = root.find("html")
    if html_node is None or not html_node.get("lang"):
        problems.append("<html> no declara el idioma (lang)")
    seen = {}
    for node in root.iter():
        node_id = node.get("id")
        if node_id is None:
            continue
        if node_id in seen:
            problems.append(
                f"id «{node_id}» repetido (líneas {seen[node_id]} y {node.line})"
            )
        seen[node_id] = node.line
    return problems


def check_slides(root):
    problems = []
    slides = root.find_all("article", "slide")
    if not slides:
        return ['no hay ninguna <article class="slide">'], slides, []

    modules = []  # en orden de aparición
    first_of = {}
    for position, slide in enumerate(slides):
        where = f"diapositiva {position + 1} (línea {slide.line})"
        if slide.get("data-index") != str(position):
            problems.append(
                f'{where}: data-index="{slide.get("data-index")}", debería ser "{position}"'
            )
        module = slide.get("data-module")
        if module is None:
            problems.append(f"{where}: falta data-module")
        elif module not in first_of:
            first_of[module] = position
            modules.append(module)
        elif modules[-1] != module:
            problems.append(f"{where}: el módulo «{module}» ya había terminado antes")

        is_cover = slide.has_class("is-cover")
        headings = slide.find_all("h1" if is_cover else "h2")
        if len(headings) != 1:
            problems.append(
                f"{where}: tiene {len(headings)} títulos <{'h1' if is_cover else 'h2'}>, debe tener uno"
            )
        if is_cover:
            continue
        kicker = slide.find("p", "slide-kicker")
        number = re.match(r"(\d+)\b", kicker.text()) if kicker else None
        if not number:
            problems.append(f"{where}: falta el rótulo numerado (slide-kicker)")
        elif int(number.group(1)) != position + 1:
            problems.append(f"{where}: el rótulo dice {number.group(1)}")

    active = [slide for slide in slides if slide.has_class("is-active")]
    if active != slides[:1]:
        problems.append("solo la primera diapositiva debe llevar is-active en el HTML")
    if len(root.find_all("h1")) != 1:
        problems.append(
            f"hay {len(root.find_all('h1'))} <h1>; debe haber uno, en la portada"
        )

    # Barra de módulos: cada botón lleva a la primera diapositiva de su módulo
    numbered = [module for module in modules if module != "cover"]
    rail = root.find_all("div", "rail-module")
    if [node.get("data-module") for node in rail] != numbered:
        problems.append(
            f"la barra lista los módulos {[node.get('data-module') for node in rail]} "
            f"y las diapositivas usan {numbered}"
        )
    for node in rail:
        module = node.get("data-module")
        if module not in first_of:
            continue  # ya se avisó arriba: la barra y las diapositivas no coinciden
        title = node.find("button", "rail-title")
        if title is None:
            name = f'barra, módulo data-module="{module}"'
            problems.append(f'{name}: falta su <button class="rail-title">')
        else:
            name = f"barra, módulo «{title.text()}»"
            if title.get("data-first") != str(first_of[module]):
                problems.append(
                    f'{name}: data-first="{title.get("data-first")}", '
                    f"su primera diapositiva es la de data-index {first_of[module]}"
                )
        dots = node.find("div", "rail-dots")
        if dots is None or dots.get("id") != f"dots-{module}":
            problems.append(f"{name}: falta el contenedor dots-{module}")

    counter = next((node for node in root.iter() if node.get("id") == "counter"), None)
    total = re.search(r"/\s*(\d+)", counter.text()) if counter else None
    if not total:
        problems.append("falta el contador (#counter) con el total de diapositivas")
    elif int(total.group(1)) != len(slides):
        problems.append(
            f"el contador dice «{counter.text()}» y hay {len(slides)} diapositivas"
        )

    # «Fuentes (2/3)»: numeración de las diapositivas de referencias
    parts = []
    for slide in slides:
        heading = slide.find("h2")
        match = (
            re.fullmatch(r"Fuentes \((\d+)/(\d+)\)", heading.text())
            if heading
            else None
        )
        if match:
            parts.append((int(match.group(1)), int(match.group(2))))
    if parts and parts != [(i + 1, len(parts)) for i in range(len(parts))]:
        problems.append(f"las diapositivas de Fuentes se numeran {parts}")

    return problems, slides, numbered


YEAR = r"(?:\d{4}[a-z]?|s\. f\.(?:-[a-z])?)"


# Las iniciales que siguen a un apellido: «, J.», «, M. N.», «, J.-P.»
INITIALS = r",\s(?:[A-ZÀ-ÖØ-Þ]\.[\s-]?)+"
# Lo que puede seguir a las iniciales sin ser otro autor: «Jr.», «(Eds.)»
NOT_A_NAME = r"\(.*|Jr|Sr|II|III|IV"


def parse_reference(text):
    """«Autores. (año). Título…» -> dict, o None si no sigue ese formato."""
    match = re.match(rf"^(.*?)\s\(({YEAR})(?:,[^)]*)?\)\.", text)
    if not match:
        return None
    authors = match.group(1).strip()
    if re.search(INITIALS, authors):
        # «Pérez, J., & García, M.» -> ["Pérez", "García"]
        pieces = re.split(INITIALS + r"(?:,\s)?(?:(?:&|y)\s)?", authors)
        names = [piece.strip(" .…") for piece in pieces]
        names = [name for name in names if name and not re.fullmatch(NOT_A_NAME, name)]
    else:
        # Una organización: su nombre entero, tenga o no comas o una «y»
        names = [authors.rstrip(".")]
    if not names or not names[0]:
        return None  # sin ningún apellido ni nombre de organización
    return {
        "authors": authors,
        "names": names,
        "first": names[0],
        "year": match.group(2),
        # Más de veinte autores se abrevian con puntos suspensivos
        "count": 99 if ". . ." in authors or "…" in authors else len(names),
        "text": text,
    }


def citation_forms(reference):
    """Cómo se cita una fuente en el texto según cuántos autores tiene (APA).

    Uno: «Pérez». Dos: los dos apellidos, «Pérez & García» o «Pérez y García».
    Tres o más: «Pérez et al.».
    """
    names = reference["names"]
    if reference["count"] >= 3:
        return [f"{names[0]} et al."]
    if reference["count"] == 2:
        return [f"{names[0]} & {names[1]}", f"{names[0]} y {names[1]}"]
    return [names[0]]


def parse_citation(text):
    """«(Hou et al., 2024; Fly.io, s. f.-a, s. f.-b)» -> [(autor, año), …]."""
    pairs = []
    for group in text.strip().strip("()").split(";"):
        match = re.match(rf"^\s*(.+?),\s*({YEAR}(?:,\s*{YEAR})*)\s*$", group)
        if not match:
            return None
        for year in re.findall(YEAR, match.group(2)):
            pairs.append((match.group(1).strip(), year))
    return pairs


def check_citations(root):
    problems = []
    references = []
    for block in root.find_all("ul", "slide-references"):
        for item in block.find_all("li"):
            reference = parse_reference(item.text())
            if reference is None:
                problems.append(
                    f"línea {item.line}: fuente sin el formato «Autor. (año). Título»: "
                    f"{item.text()[:60]}…"
                )
            else:
                references.append(reference)

    # Las fuentes, por la forma en que se citan: (autores, año) -> sus posiciones
    by_form = {}
    for position, reference in enumerate(references):
        forms = citation_forms(reference)
        clash = [form for form in forms if (form, reference["year"]) in by_form]
        if clash:
            problems.append(
                f"dos fuentes se citarían igual, ({clash[0]}, {reference['year']}): "
                "hay que distinguirlas (con a, b, c… tras el año si son del mismo autor)"
            )
        for form in forms:
            by_form.setdefault((form, reference["year"]), []).append(position)

    cited = set()
    total = 0
    for cite in root.find_all("cite"):
        if any(node.has_class("slide-references") for node in ancestors(cite)):
            continue
        pairs = parse_citation(cite.text())
        if pairs is None:
            problems.append(
                f"línea {cite.line}: cita sin el formato «(Autor, año)»: {cite.text()}"
            )
            continue
        for author, year in pairs:
            total += 1
            if (author, year) in by_form:
                cited.update(by_form[(author, year)])
                continue
            # No coincide con ninguna: ¿es una fuente de ese año mal citada?
            lead = re.split(r"\s(?:&|y)\s|\set al\.$", author)[0]
            close = [
                position
                for position, reference in enumerate(references)
                if reference["year"] == year and reference["first"] in (lead, author)
            ]
            cited.update(close)
            if close:
                right = " o ".join(
                    f"({citation_forms(references[position])[0]}, {year})"
                    for position in close
                )
                problems.append(
                    f"línea {cite.line}: la cita ({author}, {year}) debe escribirse "
                    f"{right}, por los autores de su fuente"
                )
            else:
                problems.append(
                    f"línea {cite.line}: la cita ({author}, {year}) no tiene fuente"
                )

    for position, reference in enumerate(references):
        if position not in cited:
            problems.append(
                f"la fuente ({citation_forms(reference)[0]}, {reference['year']}) "
                "no se cita en ninguna diapositiva"
            )

    # Orden APA: por autores; del mismo autor, primero las sin fecha
    def order(reference):
        year = reference["year"]
        return (
            fold(reference["first"]),
            fold(reference["authors"]),
            0 if year.startswith("s. f.") else 1,
            year,
        )

    for previous, current in zip(references, references[1:]):
        if order(previous) > order(current):
            problems.append(
                f"orden alfabético: «{current['authors'][:40]} ({current['year']})» "
                f"va antes que «{previous['authors'][:40]} ({previous['year']})»"
            )

    return problems, f"{len(references)} fuentes, {total} citas"


def ancestors(node):
    node = node.parent
    while node is not None:
        yield node
        node = node.parent


def check_assets(root_dir, root, css, base_ref):
    problems = []
    used = set()

    def check_file(url, origin):
        path = local_path(url)
        used.add(os.path.normpath(path))
        if not exists_exact_case(root_dir, path):
            problems.append(f"{origin}: no existe «{path}» (se distinguen mayúsculas)")
            return None
        return os.path.join(root_dir, path)

    for node in root.iter():
        for attribute in ("src", "href", "poster"):
            url = node.get(attribute)
            if not is_local(url):
                continue
            path = check_file(url, f"línea {node.line}, <{node.tag} {attribute}>")
            if path is None or node.tag != "img":
                continue
            size = image_size(path)
            if size is None:
                continue
            # Con width y height el navegador reserva la caja antes de cargar
            expected = f'width="{size[0]}" height="{size[1]}"'
            declared = (node.get("width"), node.get("height"))
            if None in declared:
                problems.append(
                    f"línea {node.line}: al <img> de {url} le falta {expected}"
                )
            elif declared != (str(size[0]), str(size[1])):
                problems.append(
                    f"línea {node.line}: el <img> de {url} declara {declared[0]} x "
                    f"{declared[1]} y el archivo mide {size[0]} x {size[1]}: {expected}"
                )

    css_no_comments = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    for url in re.findall(r"url\(\s*[\"']?([^\"')]+)[\"']?\s*\)", css_no_comments):
        if is_local(url):
            check_file(
                os.path.normpath(os.path.join("assets/css", url)).replace(os.sep, "/"),
                "styles.css",
            )

    # El CSS y el JS se sirven con ?v=…: sin cambiarlo, quien ya visitó el
    # deck sigue viendo la versión que tiene en caché.
    links = linked_versions(root)
    for path, version, line in links:
        if version is None:
            problems.append(f"línea {line}: {path} se enlaza sin ?v=")

    if base_ref:
        problems.extend(check_version_bump(root_dir, base_ref, links))
    return problems, used


def linked_versions(root):
    """[(ruta, valor de ?v=, línea)] de cada hoja de estilo y script local.

    El valor es None si el archivo se enlaza sin ?v=.
    """
    links = []
    for node in root.iter():
        url = None
        if node.tag == "link" and "stylesheet" in (node.get("rel") or ""):
            url = node.get("href")
        elif node.tag == "script":
            url = node.get("src")
        if not is_local(url):
            continue
        version = re.search(r"[?&]v=([^&#]+)", url)
        path = os.path.normpath(local_path(url)).replace(os.sep, "/")
        links.append((path, version.group(1) if version else None, node.line))
    return links


def unused_assets(root_dir, used):
    """Aviso, no fallo: archivos de assets/ que el deck no enlaza."""
    unused, size = [], 0
    for folder, _dirs, files in os.walk(os.path.join(root_dir, "assets")):
        for name in files:
            relative = os.path.relpath(os.path.join(folder, name), root_dir)
            if relative in used or name.startswith((".", "LICENSE")):
                continue
            unused.append(relative.replace(os.sep, "/"))
            size += os.path.getsize(os.path.join(folder, name))
    if not unused:
        return []
    listed = ", ".join(sorted(unused)[:3]) + ("…" if len(unused) > 3 else "")
    return [
        f"{len(unused)} archivos de assets/ no se usan en el deck "
        f"({size / 1e6:.1f} MB): {listed}"
    ]


def check_version_bump(root_dir, base_ref, links):
    """Si el CSS o el JS cambiaron respecto a base_ref, su ?v= también."""

    def git(*args):
        return subprocess.run(
            ["git", "-C", root_dir, *args],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )

    try:
        # «./index.html»: la ruta es relativa a --root, no a la raíz del repositorio
        old_index = git("show", f"{base_ref}:./index.html")
    except OSError:
        return ["--base necesita git, y no se encontró"]
    if old_index.returncode != 0:
        return [
            f"no se puede leer index.html en «{base_ref}»: {old_index.stderr.strip()}"
        ]
    # El index.html de antes se lee igual que el de ahora
    old_links = linked_versions(parse_html(old_index.stdout).root)
    before = {(path, version) for path, version, _line in old_links}
    problems = []
    # Un enlace sin ?v= ya se avisó; aquí solo cuentan los que lo llevan
    now = {(path, version) for path, version, _line in links if version is not None}
    for path, version in sorted(now & before):
        changed = git("diff", "--quiet", base_ref, "--", path)
        if changed.returncode == 1:
            problems.append(
                f"{path} cambió respecto a {base_ref} y sigue enlazado con ?v={version}: "
                "hay que cambiar ese valor en index.html"
            )
        elif changed.returncode != 0:
            problems.append(
                f"git no pudo comparar {path} con «{base_ref}»: {changed.stderr.strip()}"
            )
    return problems


def check_metadata(root_dir, root, slides, used):
    problems = []
    head = root.find("head")
    metas = {}
    for node in head.find_all("meta") if head else []:
        key = node.get("name") or node.get("property")
        if key:
            metas[key] = node.get("content") or ""

    title = head.find("title") if head else None
    if title is None or not title.text():
        problems.append("falta <title>")
    for name in ("description", "og:title", "og:description", "og:image", "og:url"):
        if not metas.get(name):
            problems.append(f"falta el metadato «{name}»")

    canonical = next(
        (
            node.get("href")
            for node in root.find_all("link")
            if node.get("rel") == "canonical"
        ),
        None,
    )
    if not canonical:
        problems.append('falta <link rel="canonical">')
        return problems

    if metas.get("og:url") and metas["og:url"] != canonical:
        problems.append(
            f"og:url ({metas['og:url']}) no coincide con la dirección canónica ({canonical})"
        )

    readme = read(os.path.join(root_dir, "README.md"))
    live = re.search(r"Presentación en vivo:\s*(\S+?)\*\*", readme)
    if live and live.group(1) != canonical:
        problems.append(
            f"el README anuncia {live.group(1)} y la dirección canónica es {canonical}"
        )

    image = metas.get("og:image", "")
    if image:
        if not image.startswith(canonical):
            problems.append(
                f"og:image debe ser una dirección absoluta bajo {canonical}"
            )
        else:
            relative = image[len(canonical) :]
            used.add(os.path.normpath(relative))
            if not exists_exact_case(root_dir, relative):
                problems.append(f"og:image apunta a «{relative}», que no existe")
            else:
                size = image_size(os.path.join(root_dir, relative))
                declared = (metas.get("og:image:width"), metas.get("og:image:height"))
                if size and declared != (str(size[0]), str(size[1])):
                    problems.append(
                        f"og:image mide {size[0]} x {size[1]} y los metadatos declaran "
                        f"{declared[0]} x {declared[1]}"
                    )

    # Enlaces del propio deck a una diapositiva: «…/#12»
    for position, slide in enumerate(slides):
        for link in slide.find_all("a"):
            href = link.get("href") or ""
            target = re.fullmatch(
                re.escape(canonical) + r"#(\d+)", href
            ) or re.fullmatch(r"#(\d+)", href)
            if not target:
                continue
            number = int(target.group(1))
            if not 1 <= number <= len(slides):
                problems.append(
                    f"línea {link.line}: enlace a la diapositiva {number}, que no existe"
                )
            elif link.parent.has_class("video-note") and number != position + 1:
                problems.append(
                    f"línea {link.line}: la nota del video enlaza la diapositiva {number} "
                    f"y está en la {position + 1}"
                )
    return problems


def check_accessibility(root):
    problems, notes = [], []
    for node in root.iter():
        where = f"línea {node.line}"
        if node.tag == "img":
            # alt="" es válido: marca una imagen decorativa, que el lector de
            # pantalla debe saltarse. Lo que no puede faltar es el atributo.
            alt = node.get("alt")
            if "alt" not in node.attrs:
                problems.append(f'{where}: <img> sin alt (si es decorativa, alt="")')
            elif alt and not alt.strip():
                problems.append(
                    f'{where}: el alt del <img> solo tiene espacios (si es decorativa, alt="")'
                )
        elif node.tag == "abbr" and not (node.get("title") or "").strip():
            problems.append(f"{where}: <abbr> sin definición (title)")
        elif node.tag == "svg":
            hidden = node.get("aria-hidden") == "true"
            named = node.get("role") == "img" and (node.get("aria-label") or "").strip()
            if not hidden and not named:
                problems.append(
                    f'{where}: <svg> sin role="img" y aria-label (o aria-hidden="true" si es decorativo)'
                )
        elif node.tag == "button" and not node.inside("svg"):
            if not node.text() and not (node.get("aria-label") or "").strip():
                problems.append(f"{where}: <button> sin texto ni aria-label")
        elif (
            node.tag == "a"
            and not node.text()
            and not (node.get("aria-label") or "").strip()
        ):
            problems.append(f"{where}: enlace sin texto")
        elif node.tag == "video":
            if not (node.get("aria-label") or node.get("title") or "").strip():
                problems.append(f"{where}: <video> sin aria-label")
            if not any(
                track.get("kind") in ("captions", "subtitles")
                for track in node.find_all("track")
            ):
                notes.append(
                    f'{where}: el video no tiene subtítulos (<track kind="captions">)'
                )
    return problems, notes


def check_css(css, source):
    problems = []
    bare = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    bare = re.sub(r"\"[^\"\n]*\"|'[^'\n]*'", '""', bare)
    depth = 0
    for line_number, line in enumerate(bare.split("\n"), 1):
        depth += line.count("{") - line.count("}")
        if depth < 0:
            problems.append(
                f"styles.css, línea {line_number}: sobra una llave de cierre"
            )
            depth = 0
    if depth:
        problems.append(f"styles.css: llaves sin cerrar: {depth}")

    # Una variable sin definir no da error: el navegador descarta la
    # declaración entera y el elemento se queda sin ese color o medida.
    defined = set(re.findall(r"(--[\w-]+)\s*:", bare)) | set(
        re.findall(r"(--[\w-]+)\s*:", source)
    )
    for name in sorted(set(re.findall(r"var\(\s*(--[\w-]+)\s*\)", bare))):
        if name not in defined:
            problems.append(
                f"styles.css usa var({name}), que no se define en ningún sitio"
            )
    return problems


def check_readme(root_dir, slides, modules):
    problems = []
    readme = read(os.path.join(root_dir, "README.md"))
    for count in re.findall(r"(\d+) slides", readme):
        if int(count) != len(slides):
            problems.append(f"el README habla de {count} slides y hay {len(slides)}")
    for count in re.findall(r"(\d+) módulos", readme):
        if int(count) != len(modules):
            problems.append(f"el README habla de {count} módulos y hay {len(modules)}")
    for count in re.findall(r"portada \+ (\d+) diapositivas", readme):
        if int(count) != len(slides) - 1:
            problems.append(
                f"el README dice «portada + {count} diapositivas» y son {len(slides) - 1}"
            )

    structure = re.search(r"## Estructura\s+```\n(.*?)```", readme, re.S)
    for line in structure.group(1).splitlines() if structure else []:
        path = line.split("#")[0].strip()
        if path and not exists_exact_case(root_dir, path.rstrip("/")):
            problems.append(f"el README lista «{path}» en Estructura y no existe")
    return problems


def check_javascript(root_dir, report, strict):
    node = shutil.which("node")
    if not node and strict:
        report.section("Sintaxis de app.js", ["no se encontró Node.js"])
        return
    if not node:
        report.skipped("Sintaxis de app.js", "no se encontró Node.js")
        return
    path = os.path.join(root_dir, "assets/js/app.js")
    result = subprocess.run(
        [node, "--check", path],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    problems = []
    if result.returncode != 0:
        # node escribe «ruta:línea», el fragmento y, más abajo, «SyntaxError: …»
        lines = result.stderr.strip().splitlines()
        where = re.match(re.escape(path) + r":(\d+)$", lines[0]) if lines else None
        error = next((line for line in lines if re.match(r"\w*Error:", line)), "error")
        problems.append(f"línea {where.group(1)}: {error}" if where else error)
    report.section("Sintaxis de app.js", problems)


# ---------------------------------------------------- ajuste a la ventana ---

FIT_TIMEOUT = 120  # segundos que se espera la medición del navegador

# Página auxiliar que el propio script sirve en /__fit__: carga el deck en un
# <iframe> de cada tamaño, mide diapositiva por diapositiva si algo no cabe y
# devuelve el resultado al script con un POST. Su imagen /__fit__/done no
# recibe respuesta hasta entonces: mientras tanto la página sigue «cargando»,
# y el navegador, lanzado con --dump-dom, se cierra solo al acabar la carga.
FIT_PAGE = r"""<!doctype html>
<meta charset="utf-8">
<title>Ajuste a la ventana</title>
<iframe id="deck" style="position:absolute;left:0;top:0;border:0"></iframe>
<img src="/__fit__/done" alt="" hidden>
<script>
const TOLERANCE = 1.5;

function measure(win, slide) {
  const box = slide.getBoundingClientRect();
  const found = [];
  const clips = (el) => {
    const cs = win.getComputedStyle(el);
    return cs.overflowX !== 'visible' || cs.overflowY !== 'visible';
  };
  const describe = (el) =>
    el.tagName.toLowerCase() + (el.classList.length ? '.' + Array.from(el.classList).join('.') : '');

  for (const el of [slide, ...slide.querySelectorAll('*')]) {
    // De una figura SVG solo cuenta su caja, no cada trazo
    if (el.parentElement.closest('svg')) continue;
    const cs = win.getComputedStyle(el);
    if (cs.display === 'none') continue;

    // 1) Una caja que recorta o hace scroll tiene más contenido que tamaño
    if (clips(el)) {
      const over = Math.max(el.scrollHeight - el.clientHeight, el.scrollWidth - el.clientWidth);
      if (over > TOLERANCE) {
        found.push(describe(el) + ' necesita scroll (' + Math.round(over) + ' px)');
      } else if (cs.overflowY === 'auto') {
        // Debe caber también con la barra de desplazamiento puesta. Si la barra
        // llega a aparecer (mientras carga la tipografía, o al agrandar una
        // ventana pequeña), le quita ancho al texto; si entonces ya no cabe,
        // la barra se queda aunque la diapositiva cupiera sin ella.
        el.style.overflowY = 'scroll';
        const tight = el.scrollHeight - el.clientHeight;
        el.style.overflowY = '';
        if (tight > TOLERANCE) {
          found.push(describe(el) + ' solo cabe sin barra de desplazamiento (' + Math.round(tight) + ' px)');
        }
      }
    }

    // 2) Algo sobresale de la diapositiva sin que nada lo recorte
    const r = el.getBoundingClientRect();
    if (r.width || r.height) {
      const out = Math.max(r.bottom - box.bottom, r.right - box.right, box.left - r.left, box.top - r.top);
      let clipped = false;
      for (let p = el.parentElement; p && p !== slide.parentElement; p = p.parentElement) {
        if (clips(p)) { clipped = true; break; }
      }
      if (out > TOLERANCE && !clipped) {
        found.push(describe(el) + ' se sale de la diapositiva (' + Math.round(out) + ' px)');
      }
    }

    // 3) El contenido de una caja invade su propio relleno inferior
    const pad = parseFloat(cs.paddingBottom) || 0;
    if (pad > 0 && !clips(el) && /^(block|flex|grid|flow-root|list-item)$/.test(cs.display)) {
      const inner = r.bottom - pad - (parseFloat(cs.borderBottomWidth) || 0);
      let lowest = -Infinity;
      for (const child of el.children) {
        const ccs = win.getComputedStyle(child);
        if (ccs.display === 'none' || ccs.position === 'absolute' || ccs.position === 'fixed') continue;
        lowest = Math.max(lowest, child.getBoundingClientRect().bottom);
      }
      if (lowest - inner > TOLERANCE) {
        found.push(describe(el) + ' no tiene alto para su contenido (' + Math.round(lowest - inner) + ' px)');
      }
    }
  }
  return found;
}

async function run() {
  const sizes = new URLSearchParams(location.search).get('sizes').split(',').map((s) => s.split('x').map(Number));
  const frame = document.getElementById('deck');
  const results = {};
  for (const [w, h] of sizes) {
    frame.style.width = w + 'px';
    frame.style.height = h + 'px';
    await new Promise((resolve) => {
      frame.onload = resolve;
      frame.src = '/index.html?fit=' + w + 'x' + h;
    });
    const win = frame.contentWindow;
    const doc = frame.contentDocument;
    await doc.fonts.ready;
    await Promise.all(Array.from(doc.images).map((img) =>
      img.complete ? null : new Promise((done) => { img.onload = img.onerror = done; })));
    const bad = {};
    const slides = Array.from(doc.querySelectorAll('.slide'));
    slides.forEach((slide, i) => {
      const found = measure(win, slide);
      if (found.length) bad[i + 1] = found;
    });
    results[w + 'x' + h] = {
      slides: slides.length,
      fonts: Array.from(doc.fonts).filter((font) => font.status === 'loaded').length,
      bad,
    };
  }
  return results;
}

run()
  .then((results) => ({results}), (error) => ({error: String(error)}))
  .then((answer) => fetch('/__fit__', {method: 'POST', body: JSON.stringify(answer)}));
</script>
"""


class CheckServer(http.server.ThreadingHTTPServer):
    """Sirve el repositorio y recibe la medición que devuelve el navegador."""

    daemon_threads = True

    def __init__(self, root_dir):
        handler = functools.partial(CheckHandler, directory=root_dir)
        super().__init__(("127.0.0.1", 0), handler)
        self.answer = None
        self.answered = threading.Event()

    def handle_error(self, request, client_address):
        # Al cerrarse, el navegador corta las descargas en curso: no es un error
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client_address)


class CheckHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        route = self.path.split("?")[0]
        if route == "/__fit__":
            body = FIT_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif route == "/__fit__/done":
            self.server.answered.wait(FIT_TIMEOUT)
            self.send_response(204)
            self.end_headers()
        else:
            super().do_GET()

    def do_POST(self):
        if self.path != "/__fit__":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length") or 0)
        self.server.answer = json.loads(self.rfile.read(length).decode("utf-8"))
        self.server.answered.set()
        self.send_response(204)
        self.end_headers()

    def log_message(self, *_args):
        pass


def find_browser(explicit):
    names = (
        "google-chrome",
        "google-chrome-stable",
        "chromium",
        "chromium-browser",
        "chrome",
        "microsoft-edge",
        "msedge",
    )
    candidates = [explicit, os.environ.get("CHROME")]
    candidates += [shutil.which(name) for name in names]
    candidates += [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ]
    for candidate in candidates:
        if candidate and os.path.isfile(candidate):
            return candidate
    return None


def stop_browser(process, grace):
    """Espera a que el navegador termine por su cuenta y, si no, lo cierra.

    Devuelve False si sigue abierto: un Chromium empaquetado (snap) puede
    rechazar las señales de quien lo lanzó.
    """
    for stop, wait in ((None, grace), (process.terminate, 10), (process.kill, 10)):
        try:
            if stop:
                stop()
            process.wait(timeout=wait)
            return True
        except (OSError, subprocess.TimeoutExpired):
            continue
    return False


def measure_with(browser, server, url, extra):
    """Abre la página auxiliar sin ventana y espera su medición.

    Devuelve (resultados, None) o (None, motivo).
    """
    server.answer = None
    server.answered.clear()
    profile = tempfile.mkdtemp(prefix="deck-check-")
    command = [
        browser,
        "--headless",
        "--disable-gpu",
        # Sin ventana, Chrome no dibuja las barras de desplazamiento; con
        # ventana ocupan sitio (la de la barra de módulos le quita alto a la
        # diapositiva), y eso es lo que hay que medir.
        "--blink-settings=hideScrollbars=false",
        "--mute-audio",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-extensions",
        f"--user-data-dir={profile}",
        "--window-size=1280,800",
        *extra,
        url,
    ]
    try:
        with tempfile.TemporaryFile() as log:
            process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=log)
            deadline = time.monotonic() + FIT_TIMEOUT
            try:
                while not server.answered.wait(0.1):
                    if process.poll() is not None or time.monotonic() > deadline:
                        break
            finally:
                closes_itself = "--dump-dom" in extra and server.answered.is_set()
                if not stop_browser(process, grace=10 if closes_itself else 0):
                    print(
                        f"aviso: el navegador sigue abierto (proceso {process.pid})",
                        file=sys.stderr,
                    )
            if server.answer is None:
                if time.monotonic() > deadline:
                    return None, f"no terminó de medir en {FIT_TIMEOUT} s"
                log.seek(0)
                lines = log.read().decode("utf-8", "replace").strip().splitlines()
                return None, lines[-1] if lines else "se cerró sin medir"
    finally:
        shutil.rmtree(profile, ignore_errors=True)
    if "error" in server.answer:
        return None, server.answer["error"]
    return server.answer["results"], None


def check_fit(root_dir, browser, expected_slides):
    server = CheckServer(root_dir)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        sizes = ",".join(f"{w}x{h}" for w, h in FIT_VIEWPORTS)
        url = f"http://127.0.0.1:{server.server_address[1]}/__fit__?sizes={sizes}"
        # Con --dump-dom el navegador se cierra solo cuando la página acaba
        results, error = measure_with(browser, server, url, ("--dump-dom",))
        if results is None:
            # Segundo intento: sin el aislamiento de Chrome, que en contenedores
            # no siempre arranca, y cerrando el navegador desde aquí
            results, error = measure_with(browser, server, url, ("--no-sandbox",))
    finally:
        server.shutdown()
        server.server_close()
    if results is None:
        return [f"no se pudo medir con {browser}: {error}"]

    problems = []
    for size, data in results.items():
        if data["slides"] != expected_slides:
            problems.append(
                f"{size}: el navegador ve {data['slides']} diapositivas, no {expected_slides}"
            )
        if not data["fonts"]:
            problems.append(f"{size}: no cargó ninguna tipografía del deck")
        for number, found in sorted(data["bad"].items(), key=lambda item: int(item[0])):
            problems.append(f"{size}, diapositiva {number}: {'; '.join(found[:3])}")
    return problems


# -------------------------------------------------------------- principal ---


def main():
    parser = argparse.ArgumentParser(description="Comprueba que el deck está íntegro.")
    parser.add_argument(
        "--root",
        default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        help="carpeta del repositorio (por defecto, la de este script)",
    )
    parser.add_argument(
        "--base",
        metavar="REF",
        help="rama o commit de referencia: si el CSS o el JS cambiaron desde ahí, exige un ?v= nuevo",
    )
    parser.add_argument(
        "--no-browser", action="store_true", help="no medir el ajuste a la ventana"
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="fallar si falta el navegador o Node.js, en vez de omitir su comprobación",
    )
    parser.add_argument(
        "--chrome", metavar="RUTA", help="ejecutable de Chrome, Chromium o Edge"
    )
    args = parser.parse_args()

    # Un terminal sin UTF-8 no debe convertir un aviso en un error de Python
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")

    root_dir = os.path.abspath(args.root)
    required = ("index.html", "assets/css/styles.css", "README.md")
    missing = [
        name for name in required if not os.path.isfile(os.path.join(root_dir, name))
    ]
    if missing:
        parser.error(f"en {root_dir} falta {', '.join(missing)}")
    source = read(os.path.join(root_dir, "index.html"))
    css = read(os.path.join(root_dir, "assets/css/styles.css"))
    builder = parse_html(source)
    root = builder.root
    report = Report()

    report.section("Estructura del HTML", check_structure(builder))
    problems, slides, modules = check_slides(root)
    report.section(
        "Diapositivas", problems, detail=f"{len(slides)}, en {len(modules)} módulos"
    )
    problems, detail = check_citations(root)
    report.section("Citas y fuentes", problems, detail=detail)
    problems, used = check_assets(root_dir, root, css, args.base)
    meta_problems = check_metadata(root_dir, root, slides, used)
    report.section("Archivos enlazados", problems, unused_assets(root_dir, used))
    report.section("Metadatos y enlaces internos", meta_problems)
    problems, notes = check_accessibility(root)
    report.section("Accesibilidad básica", problems, notes)
    report.section("Hoja de estilos", check_css(css, source))
    report.section("README", check_readme(root_dir, slides, modules))
    check_javascript(root_dir, report, args.strict)

    title = "Cada diapositiva cabe en la ventana"
    if args.no_browser:
        report.skipped(title, "--no-browser")
    else:
        browser = find_browser(args.chrome)
        if args.chrome and browser != args.chrome:
            report.section(title, [f"--chrome: no existe «{args.chrome}»"])
        elif browser is None and args.strict:
            report.section(
                title, ["no se encontró Chrome, Chromium ni Edge (--chrome RUTA)"]
            )
        elif browser is None:
            report.skipped(
                title, "no se encontró Chrome, Chromium ni Edge (--chrome RUTA)"
            )
        else:
            sizes = ", ".join(f"{w} x {h}" for w, h in FIT_VIEWPORTS)
            report.section(
                title, check_fit(root_dir, browser, len(slides)), detail=sizes
            )

    print("\nRESULTADO:", "hay fallos" if report.failed else "todo en orden")
    return 1 if report.failed else 0


if __name__ == "__main__":
    sys.exit(main())
