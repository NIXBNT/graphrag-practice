#!/usr/bin/env python3
"""Generate the deterministic, fictional two-tenant mixed-format corpus."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import re
import shutil
import tempfile
import zipfile
from datetime import UTC, datetime
from email.message import EmailMessage
from email.policy import SMTP
from pathlib import Path

from docx import Document
from openpyxl import Workbook
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
SCENARIO = ROOT / "corpus/scenarios/release-2026.07.1.json"
EXPECTATIONS = ROOT / "corpus/expectations/release-2026.07.1.json"
DEFAULT_OUTPUT = ROOT / "corpus/generated/release-2026.07.1"
GOLDEN = ROOT / "corpus/golden"
FIXED_ZIP_TIME = (2026, 7, 1, 0, 0, 0)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def normalize_zip(path: Path) -> None:
    """Make DOCX/XLSX container ordering and timestamps reproducible."""
    with zipfile.ZipFile(path, "r") as source:
        members = [(item.filename, source.read(item.filename)) for item in source.infolist()]
    members = [
        (
            name,
            re.sub(
                rb"(<dcterms:modified[^>]*>)[^<]*(</dcterms:modified>)",
                rb"\g<1>2026-07-01T00:00:00Z\g<2>",
                content,
            )
            if name == "docProps/core.xml"
            else content,
        )
        for name, content in members
    ]
    with tempfile.NamedTemporaryFile(suffix=path.suffix, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as target:
            for name, content in sorted(members):
                item = zipfile.ZipInfo(name, FIXED_ZIP_TIME)
                item.compress_type = zipfile.ZIP_DEFLATED
                item.external_attr = 0o600 << 16
                target.writestr(item, content)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def write_pdf(path: Path, title: str, lines: list[str]) -> None:
    canvas = Canvas(str(path), pagesize=A4, invariant=1, pageCompression=1)
    canvas.setTitle(title)
    canvas.setAuthor("Governed Evidence deterministic corpus generator")
    canvas.setSubject("MOCK DATA / NON-PRODUCTION")
    _, height = A4
    y = height - 55
    canvas.setFont("Helvetica-Bold", 15)
    canvas.drawString(45, y, title)
    y -= 22
    canvas.setFont("Helvetica-Bold", 10)
    canvas.drawString(45, y, "MOCK DATA / NON-PRODUCTION")
    y -= 25
    canvas.setFont("Helvetica", 10)
    for line in lines:
        if y < 55:
            canvas.showPage()
            y = height - 55
            canvas.setFont("Helvetica", 10)
        canvas.drawString(45, y, line[:105])
        y -= 15
    canvas.save()


def write_docx(path: Path, title: str, paragraphs: list[str]) -> None:
    document = Document()
    props = document.core_properties
    fixed = datetime(2026, 7, 1, tzinfo=UTC)
    props.title = title
    props.author = "Governed Evidence deterministic corpus generator"
    props.created = fixed
    props.modified = fixed
    document.add_heading(title, 0)
    document.add_paragraph("MOCK DATA / NON-PRODUCTION", style="Subtitle")
    for paragraph in paragraphs:
        document.add_paragraph(paragraph)
    document.save(path)
    normalize_zip(path)


def write_xlsx(path: Path, tenant_id: str, count: int, isolation: bool) -> None:
    book = Workbook()
    sheet = book.active
    sheet.title = "Calibration register"
    sheet.append(["tenant_id", "instrument_id", "calibrated_on", "due_on", "status", "site"])
    for index in range(1, count + 1):
        instrument = "INST-007" if index == 7 else f"INST-{index:03d}"
        status = "GAP" if not isolation and index == 7 else "CURRENT"
        due = "2026-06-15" if status == "GAP" else "2027-01-15"
        sheet.append([tenant_id, instrument, "2026-01-15", due, status, "Harbour Polymer Laboratory"])
    book.properties.creator = "Governed Evidence deterministic corpus generator"
    book.properties.created = datetime(2026, 7, 1)
    book.properties.modified = datetime(2026, 7, 1)
    book.save(path)
    normalize_zip(path)


def write_csv(path: Path, tenant_id: str, count: int, isolation: bool) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["tenant_id", "batch_id", "material_lot", "polymer_pct", "coating_method"])
        for index in range(1, count + 1):
            lot = "LOT-POLY-042" if index == 1 else f"LOT-POLY-{index:03d}"
            if not isolation and index == 2:
                lot = "LOT-POLY-042A"
            writer.writerow([tenant_id, f"BATCH-{index:03d}", lot, f"{12 + index % 5}.0", "Coating SOP"])


def write_json(path: Path, tenant_id: str, count: int, isolation: bool) -> None:
    records = []
    for index in range(1, count + 1):
        records.append(
            {
                "assay_id": f"ASSAY-{index:03d}",
                "endpoint": "catheter surface assay",
                "result": 71.2 if (not isolation and index == 4) else round(93.0 + (index % 5), 1),
                "specification_min": 90.0,
                "status": "OOS" if (not isolation and index == 4) else "PASS",
                "tenant_id": tenant_id,
            }
        )
    path.write_text(
        json.dumps({"classification": "MOCK DATA / NON-PRODUCTION", "records": records}, indent=2, sort_keys=True)
        + "\n"
    )


def write_eml(path: Path, tenant_name: str, isolation: bool) -> None:
    message = EmailMessage(policy=SMTP)
    message["From"] = "avery.chen@example.invalid"
    message["To"] = "evidence.steward@example.invalid"
    message["Date"] = "Wed, 01 Jul 2026 10:00:00 +1000"
    message["Message-ID"] = f"<{'isolation' if isolation else 'demo'}-approval@example.invalid>"
    message["Subject"] = "Approval: catheter surface assay"
    status = "on time" if isolation else "late by 3 days"
    message.set_content(
        f"MOCK DATA / NON-PRODUCTION\n\nTenant: {tenant_name}\nApprover: Avery Chen\nApproval was {status}.\n"
    )
    path.write_bytes(message.as_bytes(policy=SMTP))


def artifact_record(path: Path, artifact_id: str, tenant_id: str, anomalies: list[str]) -> dict[str, object]:
    return {
        "artifact_id": artifact_id,
        "tenant_id": tenant_id,
        "format": path.suffix.lstrip("."),
        "path": str(path.relative_to(path.parents[1])),
        "sha256": sha256(path),
        "bytes": path.stat().st_size,
        "anomalies": anomalies,
        "classification": "MOCK DATA / NON-PRODUCTION",
    }


def generate(output: Path, clean: bool, update_golden: bool) -> Path:
    scenario = json.loads(SCENARIO.read_text())
    expected = json.loads(EXPECTATIONS.read_text())
    random.seed(scenario["seed"])
    if clean and output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True, exist_ok=True)
    artifacts: list[dict[str, object]] = []

    for tenant in scenario["tenants"]:
        isolation = tenant["artifact_prefix"] == "isolation"
        directory = output / tenant["artifact_prefix"]
        directory.mkdir(exist_ok=True)
        prefix = tenant["artifact_prefix"]

        sop_v1 = directory / "coating-sop-v1.pdf"
        write_pdf(
            sop_v1,
            "Coating SOP v1",
            [f"Tenant: {tenant['name']}", "Instrument: INST-007", "Status: SUPERSEDED", "Replaced by Coating SOP v2"],
        )
        artifacts.append(
            artifact_record(
                sop_v1, f"{prefix}-coating-sop-v1", tenant["id"], [] if isolation else ["superseded-coating-sop"]
            )
        )

        sop_v2 = directory / "coating-sop-v2.pdf"
        write_pdf(
            sop_v2,
            "Coating SOP v2",
            [
                f"Tenant: {tenant['name']}",
                "Corrected parse: section 4.2 material lot is LOT-POLY-042",
                "Baseline review required",
                "Status: ACTIVE",
            ],
        )
        artifacts.append(
            artifact_record(
                sop_v2,
                f"{prefix}-coating-sop-v2",
                tenant["id"],
                [] if isolation else ["superseded-coating-sop", "corrected-parse-baseline-review"],
            )
        )

        deviation = directory / "deviation-oos.docx"
        write_docx(
            deviation,
            "Deviation DEV-004",
            [
                f"Tenant: {tenant['name']}",
                "Material lot recorded: LOT-POLY-042.",
                "OOS assay ASSAY-004 was linked to this deviation.",
                "Disposition: investigation complete; approval pending.",
            ],
        )
        artifacts.append(
            artifact_record(
                deviation,
                f"{prefix}-deviation-oos",
                tenant["id"],
                [] if isolation else ["material-lot-mismatch", "out-of-specification-with-deviation"],
            )
        )

        calibrations = directory / "calibration-register.xlsx"
        write_xlsx(calibrations, tenant["id"], tenant["records"]["calibrations"], isolation)
        artifacts.append(
            artifact_record(
                calibrations, f"{prefix}-calibrations", tenant["id"], [] if isolation else ["equipment-calibration-gap"]
            )
        )

        formulations = directory / "formulations.csv"
        write_csv(formulations, tenant["id"], tenant["records"]["formulations"], isolation)
        artifacts.append(
            artifact_record(
                formulations, f"{prefix}-formulations", tenant["id"], [] if isolation else ["material-lot-mismatch"]
            )
        )

        assays = directory / "assays.json"
        write_json(assays, tenant["id"], tenant["records"]["assays"], isolation)
        artifacts.append(
            artifact_record(
                assays, f"{prefix}-assays", tenant["id"], [] if isolation else ["out-of-specification-with-deviation"]
            )
        )

        approval = directory / "approval.eml"
        write_eml(approval, tenant["name"], isolation)
        artifacts.append(
            artifact_record(approval, f"{prefix}-late-approval", tenant["id"], [] if isolation else ["late-approval"])
        )

    manifest = {
        "release": scenario["release"],
        "seed": scenario["seed"],
        "classification": scenario["classification"],
        "scenario_sha256": sha256(SCENARIO),
        "expectations_sha256": sha256(EXPECTATIONS),
        "artifacts": sorted(artifacts, key=lambda item: str(item["artifact_id"])),
    }
    manifest_path = output / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")

    if len(artifacts) != expected["expected_artifact_count"]:
        raise RuntimeError(f"Unexpected rendered artifact count: {len(artifacts)}")

    if update_golden:
        golden_artifacts = GOLDEN / "artifacts"
        if GOLDEN.exists():
            shutil.rmtree(GOLDEN)
        golden_artifacts.mkdir(parents=True)
        selected = []
        by_id = {str(item["artifact_id"]): item for item in artifacts}
        for artifact_id in expected["golden_artifact_ids"]:
            record = dict(by_id[artifact_id])
            source = output / str(record["path"])
            target = golden_artifacts / source.name
            shutil.copyfile(source, target)
            record["path"] = f"artifacts/{target.name}"
            selected.append(record)
        (GOLDEN / "manifest.json").write_text(
            json.dumps({"release": scenario["release"], "artifacts": selected}, indent=2, sort_keys=True) + "\n"
        )
    return manifest_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--clean", action="store_true")
    parser.add_argument("--update-golden", action="store_true")
    args = parser.parse_args()
    manifest = generate(args.output.resolve(), args.clean, args.update_golden)
    print(manifest)


if __name__ == "__main__":
    main()
