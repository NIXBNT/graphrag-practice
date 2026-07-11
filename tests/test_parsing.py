import io
import json
from email.message import EmailMessage

from docx import Document
from openpyxl import Workbook
from reportlab.pdfgen.canvas import Canvas

from governed_evidence.parsing import parse, resolve_locator


def fixture_files() -> list[tuple[str, bytes, str]]:
    pdf = io.BytesIO()
    canvas = Canvas(pdf)
    canvas.drawString(10, 800, "Calibration valid until 2030")
    canvas.save()

    docx = io.BytesIO()
    document = Document()
    document.add_paragraph("Analyst training completed")
    document.save(docx)

    xlsx = io.BytesIO()
    workbook = Workbook()
    workbook.active["A1"] = "Deviation approved"
    workbook.save(xlsx)

    email = EmailMessage()
    email["Message-ID"] = "<mock-1@example.test>"
    email["Subject"] = "Approval record"
    email.set_content("Final approval was recorded.")

    return [
        ("record.pdf", pdf.getvalue(), "document"),
        ("record.docx", docx.getvalue(), "document"),
        ("record.xlsx", xlsx.getvalue(), "xlsx"),
        ("record.csv", b"sample,result\nS-1,pass\n", "csv"),
        ("record.json", json.dumps({"sample": {"id": "S-1"}}).encode(), "json"),
        ("record.eml", email.as_bytes(), "email"),
    ]


def test_all_required_formats_have_deterministic_resolvable_locators():
    for filename, content, kind in fixture_files():
        first = parse(content, filename)
        second = parse(content, filename)
        assert first == second
        assert first["items"]
        item = first["items"][0]
        assert item["locator"]["kind"] == kind
        assert resolve_locator(first, item["locator"], item["content_hash"]) == item
        assert resolve_locator(first, item["locator"], "0" * 64) is None


def test_json_uses_rfc6901_escaping():
    artifact = parse(b'{"a/b":{"~key":1}}', "source.json")
    assert artifact["items"][0]["locator"]["pointer"] == "/a~1b/~0key"
