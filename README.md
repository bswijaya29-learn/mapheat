# mapheat
poject ini bertujuan agar masyarakat  mampu melihat suhu yang ada di indoensia melalui website dengan menampilkan peta indonesia  

# Kode Wilayah Nganjuk → Prakiraan Cuaca BMKG

## Alur kerja

1. `extract_kode_wilayah.py` membaca PDF
   `Lampiran-Kepmen 300.2.2-2138 Tahun 2025.pdf` (bagian **C.o.18) Kabupaten Nganjuk**)
   dan menulis semua kode wilayah **level 4** ke satu file terpisah:
   `kode_wilayah_nganjuk_level4.csv`.

   Hasil: **284 kode** (20 kelurahan + 264 desa) dari 20 kecamatan.

2. `get_cuaca_bmkg.py` membaca file kode tersebut dan meminta data ke endpoint publik BMKG:

   ```
   https://api.bmkg.go.id/publik/prakiraan-cuaca?adm4=<kode_wilayah>
   ```

   Output:
   - `cuaca_nganjuk_bmkg.csv` — satu baris per kode per periode waktu
   - `cuaca_nganjuk_bmkg.json` — respons API mentah per kode

## Cara menjalankan

```bash
# membutuhkan pdftotext (poppler-utils) terpasang
python extract_kode_wilayah.py

# butuh requests (pip install requests)
python get_cuaca_bmkg.py
```

Opsi `get_cuaca_bmkg.py`: `--input`, `--csv`, `--json`, `--delay`, `--workers`,
`--limit`, `--no-resume`.

API BMKG membatasi jumlah request (HTTP 429), jadi skrip membuat jeda 1,5 detik
antar request, menangani `Retry-After`, dan menyimpan hasil secara bertahap.
Jika masih ada kode yang gagal, jalankan lagi script yang sama: hasil lama
dibaca ulang (`--resume` bawaan) sehingga hanya kode yang belum ada yang diambil.

Contoh uji cepat untuk 5 kode saja:

```bash
python get_cuaca_bmkg.py --limit 5 --delay 1.5
```

## Format `kode_wilayah_nganjuk_level4.csv`

| kolom | keterangan |
| --- | --- |
| `kode_wilayah` | kode adm4, contoh `35.18.13.1001` |
| `provinsi`, `kabupaten`, `kecamatan` | hierarki wilayah |
| `kelurahan_desa` | nama dari PDF |
| `jenis` | `Kelurahan` (kode akhiran `1xxx`) atau `Desa` (`2xxx`) |

## Format `cuaca_nganjuk_bmkg.csv`

Kolom lokasi (`kode_wilayah`, `provinsi`, `kotkab`, `kecamatan`, `desa`, `lat`, `lon`)
ditambah kolom cuaca per periode: `local_datetime`, `utc_datetime`,
`analysis_date`, `time_index`, `t` (suhu °C), `hu` (kelembapan %),
`tcc` (tutupan awan %), `tp` (presipitasi mm), `weather_desc`, `ws` (kecepatan angin),
`wd`/`wd_deg` (arah angin), `vs`, dll.
