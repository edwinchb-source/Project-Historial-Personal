from __future__ import annotations

import base64
from io import BytesIO
import re
import unicodedata
from typing import Any
from zipfile import BadZipFile, ZipFile
from xml.etree import ElementTree as ET


class XlsxImportError(ValueError):
    pass


def _text(cell: ET.Element, shared: list[str], ns: dict[str, str]) -> str:
    cell_type = cell.attrib.get("t", "")
    if cell_type == "inlineStr":
        return "".join(node.text or "" for node in cell.findall(".//m:t", ns)).strip()
    value = cell.find("m:v", ns)
    raw = "" if value is None else str(value.text or "").strip()
    if cell_type == "s" and raw:
        try:
            return shared[int(raw)]
        except (ValueError, IndexError):
            return ""
    return raw


def parse_first_sheet(file_base64: str, max_rows: int = 5000) -> list[dict[str, str]]:
    try:
        binary = base64.b64decode(file_base64, validate=True)
    except Exception as exc:
        raise XlsxImportError("El archivo recibido no tiene un formato válido.") from exc
    if len(binary) > 15 * 1024 * 1024:
        raise XlsxImportError("El archivo supera el límite de 15 MB.")
    try:
        with ZipFile(BytesIO(binary)) as book:
            ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
            shared: list[str] = []
            if "xl/sharedStrings.xml" in book.namelist():
                root = ET.fromstring(book.read("xl/sharedStrings.xml"))
                shared = [
                    "".join(node.text or "" for node in item.findall(".//m:t", ns))
                    for item in root.findall("m:si", ns)
                ]
            sheets = sorted(
                name for name in book.namelist()
                if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", name)
            )
            if not sheets:
                raise XlsxImportError("El Excel no contiene una hoja de trabajo.")
            root = ET.fromstring(book.read(sheets[0]))
            rows: list[dict[int, str]] = []
            for row in root.findall(".//m:sheetData/m:row", ns):
                values: dict[int, str] = {}
                for cell in row.findall("m:c", ns):
                    ref = cell.attrib.get("r", "A1")
                    letters = re.match(r"[A-Z]+", ref)
                    if not letters:
                        continue
                    index = 0
                    for letter in letters.group(0):
                        index = index * 26 + ord(letter) - 64
                    values[index - 1] = _text(cell, shared, ns)
                rows.append(values)
                if len(rows) > max_rows + 1:
                    raise XlsxImportError(f"El archivo supera el máximo de {max_rows} filas.")
    except (BadZipFile, KeyError, ET.ParseError) as exc:
        raise XlsxImportError("No se pudo leer el archivo. Utiliza un Excel .xlsx válido.") from exc
    if not rows:
        return []
    width = max(rows[0].keys(), default=-1) + 1
    headers = [str(rows[0].get(i, "")).strip().lower() for i in range(width)]
    headers = [
        re.sub(
            r"[^a-z0-9]+", "_",
            unicodedata.normalize("NFKD", item).encode("ascii", "ignore").decode("ascii"),
        ).strip("_")
        for item in headers
    ]
    result: list[dict[str, str]] = []
    for source in rows[1:]:
        item = {headers[i]: str(source.get(i, "")).strip() for i in range(width) if headers[i]}
        if any(item.values()):
            result.append(item)
    return result


def aliases(row: dict[str, Any], mapping: dict[str, tuple[str, ...]]) -> dict[str, str]:
    normalized: dict[str, str] = {}
    for target, options in mapping.items():
        normalized[target] = next((str(row.get(key, "")).strip() for key in options if str(row.get(key, "")).strip()), "")
    return normalized
