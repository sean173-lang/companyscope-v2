"""Download the pinned public Companies House annual statistics workbook."""
from __future__ import annotations

import hashlib
import os
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
URL = "https://assets.publishing.service.gov.uk/media/6a3d1a97eaee00074150f4df/Companies_register_activities_April_2025_to_March_2026.xlsx"
SHA256 = "1122b57e284a72c603944c305d04800a5afd1896fff784d72bab9017e5b6e0f9"
DESTINATION = ROOT / "data/raw/Companies_register_activities_April_2025_to_March_2026.xlsx"


def main() -> None:
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(URL, headers={"User-Agent": "CompanyScope-Round1-Dataset/1.0"})
    digest = hashlib.sha256()
    fd, temporary = tempfile.mkstemp(prefix="companies-house-", dir=DESTINATION.parent)
    try:
        with os.fdopen(fd, "wb") as output, urllib.request.urlopen(request, timeout=60) as response:
            if response.status != 200:
                raise RuntimeError(f"Official source returned HTTP {response.status}")
            while chunk := response.read(1024 * 1024):
                digest.update(chunk)
                output.write(chunk)
        if digest.hexdigest() != SHA256:
            raise RuntimeError("Downloaded workbook checksum differs from the reviewed source")
        with zipfile.ZipFile(temporary) as workbook:
            if "xl/workbook.xml" not in workbook.namelist() or "xl/sharedStrings.xml" not in workbook.namelist():
                raise RuntimeError("Downloaded file is not the expected Excel workbook")
        os.chmod(temporary, 0o644)
        os.replace(temporary, DESTINATION)
    except Exception:
        Path(temporary).unlink(missing_ok=True)
        raise
    print(f"Saved verified official workbook: {DESTINATION}")


if __name__ == "__main__":
    main()
