"""Read a single-rendition, UTF-8 EPUB into blocks without extracting files."""

import posixpath
import re
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path
from urllib.parse import unquote, urlsplit
from zipfile import ZIP_DEFLATED, ZIP_STORED, BadZipFile, ZipFile

_MAX_ARCHIVE = 128 * 1024**2
_MAX_FILES = 10_000
_MAX_XML = 8 * 1024**2
_MAX_TOTAL_XML = 64 * 1024**2
_HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}


def _local_path(base: str, href: str) -> str:
    url = urlsplit(href)
    path = unquote(url.path, errors="strict")
    if (url.scheme or url.netloc or url.query or url.fragment or not path
            or path.startswith("/") or "\\" in path or "\x00" in path):
        raise ValueError(f"Expected a local EPUB path: {href!r}")
    name = posixpath.normpath(posixpath.join(base, path))
    if name == ".." or name.startswith("../"):
        raise ValueError(f"Path outside the EPUB: {href!r}")
    return name


def _one(parent: ET.Element, tag: str) -> ET.Element:
    elements = parent.findall("{*}" + tag)
    if len(elements) != 1:
        raise ValueError(f"Expected exactly one {tag} element")
    return elements[0]


def _spine(package: ET.Element, base: str) -> list[str]:
    manifest = {}
    for item in _one(package, "manifest").findall("{*}item"):
        key = item.get("id")
        if not key or key in manifest or not item.get("href") or not item.get("media-type"):
            raise ValueError(f"Invalid or duplicate manifest item: {key!r}")
        manifest[key] = item

    paths = []
    seen = set()
    for ref in _one(package, "spine").findall("{*}itemref"):
        key = ref.get("idref")
        if key not in manifest or ref.get("linear", "yes") not in {"yes", "no"}:
            raise ValueError(f"Invalid spine item: {key!r}")
        item = manifest[key]
        if ref.get("linear") == "no" or "nav" in item.get("properties", "").split():
            continue
        if item.get("media-type") != "application/xhtml+xml":
            continue
        name = _local_path(base, item.attrib["href"])
        if name in seen:
            raise ValueError(f"Repeated spine document: {name}")
        seen.add(name)
        paths.append(name)
    return paths


def _blocks(html: ET.Element) -> list[tuple[str, str]]:
    blocks = []
    pending = []

    def flush(kind):
        if pending:
            # Collapse whitespace only in prose, including across formatting tags.
            text = "".join(pending).strip()
            if text:
                blocks.append((kind, text))
            pending.clear()

    def add(text):
        if not text:
            return
        text = re.sub(r"\s+", " ", text)
        if pending and pending[-1].endswith(" "):
            text = text.lstrip()
        if text:
            pending.append(text)

    def visit(node, kind=None, depth=0):
        if depth > 100:
            raise ValueError("XHTML nesting too deep")
        tag = node.tag.rsplit("}", 1)[-1]
        if tag in {"nav", "script", "style"}:
            return
        if tag == "pre":
            flush(kind)
            code = "".join(node.itertext())
            if code:
                blocks.append(("code", code))
            return
        if tag == "code" and kind:
            pending.append("`" + "".join(node.itertext()) + "`")
            return
        block = tag in _HEADINGS or tag in {"p", "li"}
        if block:
            flush(kind)
            kind = "heading" if tag in _HEADINGS else "text"
        if kind:
            add(" " if tag == "br" else node.text)
        for child in node:
            visit(child, kind, depth + 1)
            if kind:
                add(child.tail)
        if block:
            flush(kind)

    visit(_one(html, "body"))
    return blocks


def _read(book: ZipFile) -> list[list[tuple[str, str]]]:
    entries = book.infolist()
    if len(entries) > _MAX_FILES or len({entry.filename for entry in entries}) != len(entries):
        raise ValueError("Too many or duplicate EPUB members")
    remaining = _MAX_TOTAL_XML

    def xml(name: str, root: str) -> ET.Element:
        nonlocal remaining
        try:
            info = book.getinfo(name)
        except KeyError:
            raise ValueError(f"Missing EPUB member: {name}") from None
        if (info.file_size > min(_MAX_XML, remaining) or info.flag_bits & 1
                or info.compress_type not in {ZIP_STORED, ZIP_DEFLATED}):
            raise ValueError(f"Oversized, encrypted or unsupported EPUB member: {name}")
        data = book.read(info)
        remaining -= len(data)
        # Allow the ordinary XHTML doctype, but never expand custom entities.
        if b"<!ENTITY" in data or b"\x00" in data:
            raise ValueError(f"Unsupported XML in {name}")
        element = ET.fromstring(data.decode("utf-8-sig"))
        if element.tag.rsplit("}", 1)[-1] != root:
            raise ValueError(f"Expected {root} in {name}")
        return element

    container = xml("META-INF/container.xml", "container")
    rootfile = _one(_one(container, "rootfiles"), "rootfile")
    opf = _local_path("", rootfile.get("full-path", ""))
    documents = []
    for path in _spine(xml(opf, "package"), posixpath.dirname(opf)):
        blocks = _blocks(xml(path, "html"))
        if blocks:
            documents.append(blocks)
    if not documents:
        raise ValueError("EPUB has no readable XHTML blocks in its linear spine")
    return documents


def read_epub(path: str | Path) -> list[list[tuple[str, str]]]:
    """Return nonempty linear documents in spine order, each as (kind, text) pairs."""
    if Path(path).stat().st_size > _MAX_ARCHIVE:
        raise ValueError("EPUB archive is too large")
    try:
        with ZipFile(path) as book:
            return _read(book)
    except (BadZipFile, ET.ParseError, zlib.error, NotImplementedError, EOFError) as exc:
        raise ValueError(f"Invalid EPUB: {exc}") from exc
