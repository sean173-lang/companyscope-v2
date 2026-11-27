"""Download the latest MoJ archive and keep only solicitor-firm data.

The ZIP also contains individual solicitor and trainee rows. They are filtered
out in memory and never written to disk by this script.
"""

from __future__ import annotations

import csv
import hashlib
import io
import os
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
URL = "https://assets.publishing.service.gov.uk/media/69c2b01e380a2a73a7cf9dde/criminal_legal_aid_data_share_2025.zip"
DESTINATION = ROOT / "data/raw/criminal_legal_aid_solicitor_firms_2025.csv"
SOURCE_FIELDS = {
    "year": "financial_year",
    "pseudonymised_id": "firm_id",
    "region": "region",
    "firm_constitution_type": "constitution_type",
    "firm_size": "firm_size_category",
    "firm_overall_turnover_band": "overall_turnover_band",
    "firm_specialisation": "criminal_work_specialisation",
    "fee_income_band": "criminal_legal_aid_fee_income_band",
    "total_workload": "total_claim_workload",
    "total_fees": "total_claim_fees_gbp",
    "agfs_workload": "agfs_workload",
    "agfs_fees": "agfs_fees_gbp",
    "lgfs_workload": "lgfs_workload",
    "lgfs_fees": "lgfs_fees_gbp",
    "cl_workload": "cl_workload",
    "cl_fees": "cl_fees_gbp",
    "vhcc_workload": "vhcc_workload",
    "vhcc_fees": "vhcc_fees_gbp",
    "cps_fees": "cps_fees_gbp",
    "joiners": "joiners",
    "last_active_year": "last_active_year",
    "returner": "returner",
}


def main() -> None:
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(URL, headers={"User-Agent": "CompanyScope-Round1-Research/1.0"})
    archive = bytearray()
    digest = hashlib.sha256()
    with urllib.request.urlopen(request, timeout=60) as response:
        if response.status != 200:
            raise RuntimeError(f"Source download returned HTTP {response.status}")
        while chunk := response.read(1024 * 1024):
            digest.update(chunk)
            archive.extend(chunk)

    fd, temporary = tempfile.mkstemp(prefix="round1-dataset-", dir=DESTINATION.parent)
    count = 0
    try:
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            csv_names = [name for name in zipped.namelist() if name.lower().endswith(".csv")]
            if len(csv_names) != 1:
                raise RuntimeError("Expected exactly one CSV in official archive")
            with zipped.open(csv_names[0]) as raw:
                reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
                required = set(SOURCE_FIELDS) | {"category"}
                missing = required - set(reader.fieldnames or [])
                if missing:
                    raise RuntimeError(
                        f"Official data archive schema changed: {', '.join(sorted(missing))}"
                    )
                with os.fdopen(fd, "w", encoding="utf-8", newline="") as output:
                    writer = csv.DictWriter(
                        output, fieldnames=list(SOURCE_FIELDS.values()), lineterminator="\n"
                    )
                    writer.writeheader()
                    for row in reader:
                        if row.get("category") == "Solicitor firms":
                            writer.writerow(
                                {target: row[source] for source, target in SOURCE_FIELDS.items()}
                            )
                            count += 1
        if count == 0:
            raise RuntimeError("Official data archive contained no solicitor-firm rows")
        os.chmod(temporary, 0o644)
        os.replace(temporary, DESTINATION)
    except Exception:
        Path(temporary).unlink(missing_ok=True)
        raise

    print(f"Saved {count:,} firm-year rows ({DESTINATION.stat().st_size:,} bytes).")
    print(f"Source ZIP SHA-256: {digest.hexdigest()}")
    print(f"Source: {URL}")


if __name__ == "__main__":
    main()
