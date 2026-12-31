"""Check the extracted release, including the windowed executable's exit status."""

import hashlib
import subprocess
import tempfile
import zipfile
from pathlib import Path

from PIL import Image

from build_windows import PUBLISH, ROOT, version

archive = PUBLISH / f"Picora-{version()}-windows-x64.zip"
assert archive.with_suffix(".zip.sha256").read_text().split()[0] == hashlib.sha256(archive.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory(prefix="Picora test é ") as folder:
    base = Path(folder)
    with zipfile.ZipFile(archive) as z:
        z.extractall(base)
    photo = base / "a, b #é.png"
    Image.new("RGB", (20, 10), "blue").save(photo)
    comic = base / "comic book.cbz"
    with zipfile.ZipFile(comic, "w") as z:
        z.write(photo, "pages/page 1.png")
    report = base / "result.txt"
    subprocess.run([base / "Picora" / "Picora.exe", "--check", photo, comic,
                    ROOT / "data" / "picora.svg", "--report", report],
                   cwd=base, timeout=90, check=True)
    result = report.read_text(encoding="utf-8")
    print(result)
    assert result.count("ok   ") == 3 and result.endswith("0 failed\n")
