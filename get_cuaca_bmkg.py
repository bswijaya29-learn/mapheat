"""Ambil prakiraan cuaca BMKG untuk tiap kode wilayah level 4 Kabupaten Nganjuk.

Kode wilayah dibaca dari kode_wilayah_nganjuk_level4.csv (hasil extract_kode_wilayah.py).
Setiap kode diminta ke endpoint publik BMKG:
    https://api.bmkg.go.id/publik/prakiraan-cuaca?adm4=<kode>

Hasil disimpan sebagai CSV (data cuaca yang sudah diratakan) dan JSON (mentah).
Permintaan dibatasi kecepatannya dan otomatis melanjutkan hasil yang sudah ada,
karena API BMKG memberi HTTP 429 bila terlalu banyak request sekaligus.

Jalankan: python get_cuaca_bmkg.py
"""

import argparse
import csv
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests

BASE = Path(__file__).resolve().parent
DEFAULT_INPUT = BASE / "kode_wilayah_nganjuk_level4.csv"
DEFAULT_CSV = BASE / "cuaca_nganjuk_bmkg.csv"
DEFAULT_JSON = BASE / "cuaca_nganjuk_bmkg.json"

API_URL = "https://api.bmkg.go.id/publik/prakiraan-cuaca"
HEADERS = {"User-Agent": "nganjuk-cuaca-bmkg/1.0 (script prakiraan cuaca)"}

WEATHER_FIELDS = [
    "datetime", "utc_datetime", "local_datetime", "analysis_date", "time_index",
    "t", "hu", "tcc", "tp", "weather", "weather_desc", "weather_desc_en",
    "wd", "wd_deg", "wd_to", "ws", "vs", "vs_text", "image",
]
CSV_FIELDS = [
    "kode_wilayah", "provinsi", "kotkab", "kecamatan", "desa", "lat", "lon",
    *WEATHER_FIELDS,
]


class RateLimiter:
    """Batasi satu permintaan setiap `delay` detik (dipakai bersama semua worker)."""

    def __init__(self, delay: float) -> None:
        self.delay = delay
        self.last = 0.0
        self.lock = threading.Lock()

    def wait(self) -> None:
        with self.lock:
            sisa = self.delay - (time.monotonic() - self.last)
            if sisa > 0:
                time.sleep(sisa)
            self.last = time.monotonic()


def read_codes(path: Path, limit: int | None = None) -> list[dict]:
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    if not rows:
        sys.exit(f"Error: file {path} kosong.")
    if limit is not None:
        rows = rows[:limit]
    return rows


def load_existing(path: Path, resume: bool) -> dict[str, dict]:
    if not resume or not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}
    return payload.get("data", {}) if isinstance(payload, dict) else {}


def fetch_one(code: str, limiter: RateLimiter, retries: int = 5,
              timeout: int = 30) -> tuple[str, dict | None, str | None]:
    """Ambil satu respons API. Mengembalikan (kode, payload JSON, error)."""
    for attempt in range(retries):
        limiter.wait()
        try:
            response = requests.get(
                API_URL, params={"adm4": code}, headers=HEADERS, timeout=timeout
            )
            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After", "")
                jeda = (int(retry_after) if retry_after.isdigit()
                        else min(30 * (attempt + 1), 120))
                print(f"  {code}: 429, jeda {jeda}s sebelum mencoba lagi", flush=True)
                time.sleep(jeda)
                continue
            response.raise_for_status()
            payload = response.json()
            if not payload.get("data"):
                raise ValueError("data kosong dari BMKG")
            return code, payload, None
        except Exception as error:  # noqa: BLE001 - retry untuk semua jenis error
            if attempt == retries - 1:
                return code, None, str(error)
            time.sleep(min(5 * (attempt + 1), 30))
    return code, None, "tidak tercapai"


def flatten(code: str, payload: dict) -> list[dict]:
    """Ratakan cuaca per periode waktu menjadi baris-baris CSV."""
    lokasi = payload["data"][0].get("lokasi", {})
    base = {
        "kode_wilayah": code,
        "provinsi": lokasi.get("provinsi", ""),
        "kotkab": lokasi.get("kotkab", ""),
        "kecamatan": lokasi.get("kecamatan", ""),
        "desa": lokasi.get("desa", ""),
        "lat": lokasi.get("lat", ""),
        "lon": lokasi.get("lon", ""),
    }
    rows = []
    for group in payload["data"][0].get("cuaca", []):
        for forecast in group:
            row = dict(base)
            row.update({field: forecast.get(field) for field in WEATHER_FIELDS})
            rows.append(row)
    return rows


def save_results(locations: list[dict], results: dict[str, dict],
                 csv_path: Path, json_path: Path) -> int:
    """Tulis ulang CSV dan JSON dari seluruh hasil yang terkumpul sejauh ini."""
    with csv_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for loc in locations:
            payload = results.get(loc["kode_wilayah"])
            if payload:
                writer.writerows(flatten(loc["kode_wilayah"], payload))

    json_path.write_text(
        json.dumps({"sumber": API_URL, "data": results}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return sum(len(flatten(code, p)) for code, p in results.items())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="file kode wilayah (CSV)")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV, help="output CSV cuaca")
    parser.add_argument("--json", type=Path, default=DEFAULT_JSON, help="output JSON mentah")
    parser.add_argument("--delay", type=float, default=1.5,
                        help="jeda minimum antar permintaan (detik)")
    parser.add_argument("--workers", type=int, default=1, help="jumlah worker paralel")
    parser.add_argument("--limit", type=int, default=None, help="batasi jumlah kode (untuk uji)")
    parser.add_argument("--no-resume", action="store_true",
                        help="abaikan hasil lama dan ambil ulang semuanya")
    args = parser.parse_args()

    locations = read_codes(args.input, args.limit)
    results = load_existing(args.json, not args.no_resume)
    todo = [loc for loc in locations if loc["kode_wilayah"] not in results]
    print(f"Total {len(locations)} kode | sudah ada {len(results)} | akan diambil {len(todo)}",
          flush=True)

    errors: dict[str, str] = {}
    if todo:
        limiter = RateLimiter(args.delay)
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as executor:
            futures = {
                executor.submit(fetch_one, loc["kode_wilayah"], limiter): loc["kode_wilayah"]
                for loc in todo
            }
            for done, future in enumerate(as_completed(futures), start=1):
                code, payload, error = future.result()
                if payload:
                    results[code] = payload
                else:
                    errors[code] = error
                if done % 20 == 0 or done == len(futures):
                    save_results(locations, results, args.csv, args.json)
                    print(f"  {done}/{len(futures)} selesai "
                          f"({len(results)} lokasi tersimpan, {len(errors)} gagal)", flush=True)

    total_rows = save_results(locations, results, args.csv, args.json)
    print(f"Berhasil: {len(results)}/{len(locations)} lokasi, {total_rows} baris prakiraan cuaca")
    print(f"CSV : {args.csv}")
    print(f"JSON: {args.json}")
    if errors:
        print(f"Gagal ({len(errors)} kode):")
        for code, error in sorted(errors.items()):
            print(f"  {code}: {error}")
        print("Jalankan ulang script ini untuk melanjutkan kode yang gagal.")


if __name__ == "__main__":
    main()
