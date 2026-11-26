"""Ekstrak kode wilayah administrasi level 4 Kabupaten Nganjuk dari PDF Kepmen.

Sumber: Lampiran Kepmen 300.2.2-2138 Tahun 2025 (bagian C.o.18).
Menjadikan hasil ekstraksi satu file CSV terpisah.

Butuh `pdftotext` (poppler-utils) untuk membaca PDF.
Jalankan: python extract_kode_wilayah.py
"""

import csv
import re
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
PDF_PATH = BASE / "Lampiran-Kepmen 300.2.2-2138 Tahun 2025.pdf"
OUTPUT_PATH = BASE / "kode_wilayah_nganjuk_level4.csv"

SECTION_START = "C.o.18) Kabupaten Nganjuk"
SECTION_END = "C.o.19)"  # bagian kabupaten berikutnya

RE_KECAMATAN = re.compile(r"^\s*(35\.18\.\d{2})\s+\d{1,2}\s+(.+)$")
RE_LEVEL4 = re.compile(r"^\s*(35\.18\.\d{2}\.\d{4})\s+\d{1,3}\s+(.+)$")


def pdf_to_lines(pdf_path: Path) -> list[str]:
    """Ubah PDF menjadi baris-baris teks dengan layout tabel tetap terjaga."""
    try:
        result = subprocess.run(
            ["pdftotext", "-layout", str(pdf_path), "-"],
            capture_output=True,
            text=True,
            check=True,
        )
    except FileNotFoundError:
        sys.exit("Error: 'pdftotext' tidak ditemukan. Install poppler-utils terlebih dahulu.")
    return result.stdout.splitlines()


def clean_name(text: str) -> str:
    """Ambil nama dari kolom tabel, buang kolom keterangan di sebelah kanan."""
    return re.split(r"\s{2,}", text, maxsplit=1)[0].strip()


def extract(pdf_path: Path) -> list[dict]:
    lines = pdf_to_lines(pdf_path)

    start = next((i for i, line in enumerate(lines) if line.startswith(SECTION_START)), None)
    end = next((i for i, line in enumerate(lines) if line.startswith(SECTION_END)), None)
    if start is None or end is None or end <= start:
        sys.exit("Error: bagian Kabupaten Nganjuk tidak ditemukan di dalam PDF.")

    kecamatan: dict[str, str] = {}
    for line in lines[start:end]:
        match = RE_KECAMATAN.match(line)
        if match:
            kecamatan[match.group(1)] = clean_name(match.group(2))

    rows: list[dict] = []
    for line in lines[start:end]:
        match = RE_LEVEL4.match(line)
        if not match:
            continue

        code = match.group(1)
        name = clean_name(match.group(2))
        if not name:
            continue

        # 1xxx = kelurahan, 2xxx = desa
        suffix = code.rsplit(".", 1)[1]
        rows.append(
            {
                "kode_wilayah": code,
                "provinsi": "Jawa Timur",
                "kabupaten": "Nganjuk",
                "kecamatan": kecamatan.get(code.rsplit(".", 1)[0], ""),
                "kelurahan_desa": name,
                "jenis": "Kelurahan" if suffix.startswith("1") else "Desa",
            }
        )

    return rows


def main() -> None:
    rows = extract(PDF_PATH)
    if not rows:
        sys.exit("Error: tidak ada kode level 4 yang berhasil diekstrak.")

    with OUTPUT_PATH.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    total_kelurahan = sum(row["jenis"] == "Kelurahan" for row in rows)
    print(f"Berhasil ekstrak {len(rows)} kode level 4 "
          f"({total_kelurahan} kelurahan, {len(rows) - total_kelurahan} desa)")
    print(f"Disimpan ke: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
