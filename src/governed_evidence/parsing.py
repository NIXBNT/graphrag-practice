import csv
import hashlib
import io
import json
from email import policy
from email.parser import BytesParser
from pathlib import Path
from typing import Any

from docx import Document
from openpyxl import load_workbook
from pypdf import PdfReader

SUPPORTED_FORMATS = {"pdf", "docx", "xlsx", "csv", "json", "eml", "email", "txt"}


def sha256(data: bytes | str) -> str:
    if isinstance(data, str):
        data = data.encode()
    return hashlib.sha256(data).hexdigest()


def _item(text: str, locator: dict[str, Any]) -> dict[str, Any]:
    return {"text": text, "locator": locator, "content_hash": sha256(text)}


def _parse_pdf(content: bytes) -> list[dict[str, Any]]:
    items = []
    for page_number, page in enumerate(PdfReader(io.BytesIO(content)).pages, 1):
        for paragraph, text in enumerate((page.extract_text() or "").splitlines(), 1):
            if text.strip():
                items.append(_item(text, {"kind": "document", "page": page_number, "paragraph": paragraph}))
    return items


def _parse_docx(content: bytes) -> list[dict[str, Any]]:
    document = Document(io.BytesIO(content))
    items = [
        _item(p.text, {"kind": "document", "page": 1, "paragraph": index})
        for index, p in enumerate(document.paragraphs, 1)
        if p.text.strip()
    ]
    for table_index, table in enumerate(document.tables, 1):
        for row_index, row in enumerate(table.rows, 1):
            text = " | ".join(cell.text for cell in row.cells)
            items.append(
                _item(
                    text,
                    {"kind": "document", "page": 1, "table": table_index, "row": row_index},
                )
            )
    return items


def _parse_xlsx(content: bytes) -> list[dict[str, Any]]:
    workbook = load_workbook(io.BytesIO(content), data_only=True, read_only=True)
    items = []
    for worksheet in workbook.worksheets:
        rows = list(worksheet.iter_rows())
        headers = (
            [str(cell.value) if cell.value is not None else f"column_{index + 1}" for index, cell in enumerate(rows[0])]
            if rows
            else []
        )
        for row_number, row in enumerate(rows, 1):
            for cell in row:
                if cell.value is not None:
                    text = str(cell.value)
                    items.append(_item(text, {"kind": "xlsx", "worksheet": worksheet.title, "cell": cell.coordinate}))
            if row_number > 1:
                record = {headers[index]: cell.value for index, cell in enumerate(row) if cell.value is not None}
                if record:
                    items.append(
                        _item(
                            " | ".join(f"{key}={value}" for key, value in record.items()),
                            {
                                "kind": "xlsx",
                                "worksheet": worksheet.title,
                                "row": row_number,
                                "range": f"{row[0].coordinate}:{row[-1].coordinate}",
                            },
                        )
                    )
    return items


def _parse_csv(content: bytes) -> list[dict[str, Any]]:
    text = content.decode("utf-8-sig")
    items = []
    for row_number, row in enumerate(csv.DictReader(io.StringIO(text)), 2):
        stable_key = next((str(value) for value in row.values() if value), str(row_number))
        for field, value in row.items():
            if value not in (None, ""):
                items.append(
                    _item(
                        str(value),
                        {"kind": "csv", "row": row_number, "record_key": stable_key, "fields": [field]},
                    )
                )
        populated = {field: value for field, value in row.items() if value not in (None, "")}
        if populated:
            items.append(
                _item(
                    " | ".join(f"{key}={value}" for key, value in populated.items()),
                    {"kind": "csv", "row": row_number, "record_key": stable_key, "fields": list(populated)},
                )
            )
    return items


def _escape_pointer(part: str) -> str:
    return part.replace("~", "~0").replace("/", "~1")


def _parse_json(content: bytes) -> list[dict[str, Any]]:
    value = json.loads(content)
    items = []

    def walk(node: Any, pointer: str) -> None:
        if isinstance(node, dict):
            for key, child in node.items():
                walk(child, f"{pointer}/{_escape_pointer(str(key))}")
        elif isinstance(node, list):
            for index, child in enumerate(node):
                walk(child, f"{pointer}/{index}")
                if isinstance(child, dict):
                    items.append(
                        _item(
                            " | ".join(
                                f"{key}={json.dumps(value, ensure_ascii=False)}" for key, value in child.items()
                            ),
                            {"kind": "json", "pointer": f"{pointer}/{index}", "record": True},
                        )
                    )
        else:
            text = json.dumps(node, ensure_ascii=False, separators=(",", ":"))
            items.append(_item(text, {"kind": "json", "pointer": pointer or ""}))

    walk(value, "")
    return items


def _parse_email(content: bytes) -> list[dict[str, Any]]:
    message = BytesParser(policy=policy.default).parsebytes(content)
    message_id = message.get("Message-ID", "missing-message-id")
    items = []
    for header in ("From", "To", "Subject", "Date"):
        if message.get(header):
            items.append(
                _item(str(message[header]), {"kind": "email", "message_id": message_id, "header": header.lower()})
            )
    body = message.get_body(preferencelist=("plain",)) if message.is_multipart() else message
    body_text = body.get_content() if body else ""
    for paragraph, text in enumerate(str(body_text).splitlines(), 1):
        if text.strip():
            items.append(_item(text, {"kind": "email", "message_id": message_id, "body_paragraph": paragraph}))
    return items


def parse(content: bytes, filename: str) -> dict[str, Any]:
    source_format = Path(filename).suffix.lower().lstrip(".")
    if source_format not in SUPPORTED_FORMATS:
        msg = f"Unsupported source format: {source_format}"
        raise ValueError(msg)
    parsers = {
        "pdf": _parse_pdf,
        "docx": _parse_docx,
        "xlsx": _parse_xlsx,
        "csv": _parse_csv,
        "json": _parse_json,
        "eml": _parse_email,
        "email": _parse_email,
        "txt": lambda raw: [
            _item(line, {"kind": "document", "page": 1, "paragraph": i})
            for i, line in enumerate(raw.decode().splitlines(), 1)
            if line
        ],
    }
    items = parsers[source_format](content)
    return {
        "schema_version": "1.0",
        "format": source_format,
        "items": items,
        "item_count": len(items),
        "source_hash": sha256(content),
    }


def claims_from_parse(canonical: dict[str, Any]) -> list[dict[str, Any]]:
    claims = []
    for item in canonical["items"]:
        text = item["text"]
        lowered = text.lower()
        locator = item["locator"]
        locator_terms = " ".join(str(value) for value in locator.get("fields", []))
        pointer = str(locator.get("pointer", "")).lower()
        claim_type = "source_fact"
        if "instrument_id=" in lowered and ("status=" in lowered or "due_on=" in lowered):
            claim_type = "instrument_calibration"
        elif "assay_id=" in lowered and ("status=" in lowered or "result=" in lowered):
            claim_type = "assay_result"
        elif "batch_id=" in lowered and "material_lot=" in lowered:
            claim_type = "material_traceability"
        elif any(term in locator_terms.lower() or term in pointer for term in ("sample", "result", "report", "assay")):
            claim_type = "evidence_relationship"
        elif "calibrat" in lowered:
            claim_type = "instrument_calibration"
        elif "training" in lowered or "trained" in lowered:
            claim_type = "analyst_training"
        elif "deviation" in lowered:
            claim_type = "deviation_disposition"
        elif "approval" in lowered or "approved" in lowered:
            claim_type = "approval"
        elif "sample" in lowered or "result" in lowered or "report" in lowered:
            claim_type = "evidence_relationship"
        claims.append(
            {
                "claim_type": claim_type,
                "value": {"text": text},
                "locator": item["locator"],
                "cited_content_hash": item["content_hash"],
            }
        )
    return claims


def resolve_locator(canonical: dict[str, Any], locator: dict[str, Any], content_hash: str) -> dict[str, Any] | None:
    for item in canonical.get("items", []):
        if item["locator"] == locator and item["content_hash"] == content_hash:
            return item
    return None
