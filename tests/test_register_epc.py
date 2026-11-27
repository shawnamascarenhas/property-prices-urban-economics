import csv
import hashlib
import io
import zipfile

from scripts.register_epc import canonical_column, register


def make_epc_archive(path):
    output = io.StringIO(newline="")
    writer = csv.DictWriter(
        output,
        fieldnames=[
            "LMK-KEY",
            "ADDRESS1",
            "POSTCODE",
            "LODGEMENT-DATE",
            "TOTAL-FLOOR-AREA",
            "PROPERTY-TYPE",
            "CURRENT-ENERGY-RATING",
            "CONSTRUCTION-AGE-BAND",
        ],
    )
    writer.writeheader()
    writer.writerow(
        {
            "LMK-KEY": "certificate-1",
            "ADDRESS1": "1 Example Road",
            "POSTCODE": "SW1A 1AA",
            "LODGEMENT-DATE": "2021-06-01",
            "TOTAL-FLOOR-AREA": "75.4",
            "PROPERTY-TYPE": "Flat",
            "CURRENT-ENERGY-RATING": "C",
            "CONSTRUCTION-AGE-BAND": "England and Wales: 2007-2011",
        }
    )
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("domestic/certificates.csv", output.getvalue())
        archive.writestr("domestic/schema.json", "{}")


def test_canonical_column():
    assert canonical_column("total-floor-area") == "TOTAL_FLOOR_AREA"


def test_register_epc_archive_is_idempotent(tmp_path):
    source = tmp_path / "domestic-London.zip"
    output_dir = tmp_path / "raw"
    make_epc_archive(source)

    first = register([source], output_dir)
    second = register([source], output_dir)

    assert first["total_certificate_rows"] == 1
    assert second["total_certificate_rows"] == 1
    assert len(second["files"]) == 1
    record = second["files"][0]
    assert record["sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
    assert record["certificate_profiles"][0]["validation_status"] == "passed"
    assert (output_dir / source.name).read_bytes() == source.read_bytes()

