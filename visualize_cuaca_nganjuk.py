#!/usr/bin/env python3
"""Generate an interactive Nganjuk weather map (real basemap + heatmap + airflow).

Usage:
  python3 visualize_cuaca_nganjuk.py
  python3 visualize_cuaca_nganjuk.py --input cuaca_nganjuk_bmkg.csv --output cuaca_nganjuk_map.html --open
"""

from __future__ import annotations

import argparse
import csv
import json
import webbrowser
from pathlib import Path


NGANJUK_BOUNDARY = {
    "type": "Feature",
    "properties": {"name": "Kabupaten Nganjuk"},
    "geometry": {
        "type": "Polygon",
        "coordinates": [[
            [111.7521896, -7.8010134], [111.7281113, -7.7793111], [111.7254562, -7.7709589],
            [111.7298355, -7.7545833], [111.7329406, -7.7263016], [111.7526321, -7.70547],
            [111.756134, -7.6839122], [111.768013, -7.665842], [111.7829361, -7.6504359],
            [111.7866516, -7.6023516], [111.792221, -7.5961337], [111.7946548, -7.5731692],
            [111.8041992, -7.5454788], [111.8178787, -7.5485129], [111.8386764, -7.5416779],
            [111.8370819, -7.5308022], [111.8467636, -7.5046248], [111.8424987, -7.4977803],
            [111.8217621, -7.4929332], [111.8180771, -7.4731688], [111.800415, -7.4610981],
            [111.8148727, -7.4506807], [111.8209991, -7.4395546], [111.8494949, -7.4391245],
            [111.8609771, -7.4359383], [111.87397, -7.4409756], [111.9053573, -7.4333224],
            [111.940361, -7.4401211], [111.9585724, -7.4296431], [111.958023, -7.413319],
            [111.97126, -7.4049796], [111.9837189, -7.4074182], [111.9986725, -7.4033827],
            [112.0203552, -7.4075865], [112.0241851, -7.395594], [112.0353622, -7.4018368],
            [112.0487518, -7.3944348], [112.0692901, -7.3970155], [112.0715789, -7.4061593],
            [112.0626449, -7.4172916], [112.0693588, -7.4349345], [112.0808944, -7.4522103],
            [112.0765609, -7.458702], [112.0794754, -7.4735855], [112.1000213, -7.4628557],
            [112.1279449, -7.4579786], [112.1568679, -7.4655832], [112.1683959, -7.4917144],
            [112.1520919, -7.5061096], [112.1507873, -7.5292477], [112.1362991, -7.534203],
            [112.1193084, -7.553018], [112.1113433, -7.5666942], [112.1151123, -7.5819959],
            [112.1096038, -7.6012363], [112.1030883, -7.6094693], [112.1011886, -7.6351747],
            [112.0968322, -7.6465243], [112.0854797, -7.6581453], [112.0831604, -7.6712636],
            [112.0758667, -7.6787566], [112.0750885, -7.7036046], [112.0590667, -7.7235207],
            [112.0281066, -7.7253064], [112.020607, -7.7425408], [112.0202179, -7.7631735],
            [112.002243, -7.752345], [111.9981613, -7.7310657], [111.9881286, -7.7238669],
            [111.9822082, -7.7104224], [111.9830475, -7.6871051], [111.9795379, -7.6831082],
            [111.9542541, -7.6795658], [111.9314728, -7.7100996], [111.9277877, -7.7227835],
            [111.8995132, -7.7411651], [111.8798141, -7.7649502], [111.8622055, -7.7765454],
            [111.8251114, -7.8110976], [111.8140411, -7.8129963], [111.8132934, -7.8226551],
            [111.799202, -7.8365673], [111.7857284, -7.833311], [111.7764816, -7.8202652],
            [111.7688293, -7.8241138], [111.7521896, -7.8010134]
        ]]
    },
}


def load_weather(csv_path: Path):
    rows = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for r in reader:
            try:
                lat = float(r["lat"])
                lon = float(r["lon"])
                t = float(r["t"])
                ws = float(r.get("ws") or 0)
                wd = float(r.get("wd_deg") or 0)
            except Exception:
                continue
            rows.append({
                "kode": r.get("kode_wilayah", ""),
                "kecamatan": r.get("kecamatan", ""),
                "desa": r.get("desa", ""),
                "lat": round(lat, 6),
                "lon": round(lon, 6),
                "time": r.get("local_datetime", ""),
                "t": t,
                "ws": ws,
                "wd": wd,
                "weather": r.get("weather_desc", ""),
            })
    if not rows:
        raise SystemExit(f"Tidak ada data terbaca dari {csv_path}")

    # Unique locations in stable order
    loc_map = {}
    for r in rows:
        k = r["kode"]
        if k not in loc_map:
            loc_map[k] = {
                "kode": k, "kecamatan": r["kecamatan"], "desa": r["desa"],
                "lat": r["lat"], "lon": r["lon"],
            }
    locs = list(loc_map.values())
    loc_idx = {l["kode"]: i for i, l in enumerate(locs)}

    times = sorted({r["time"] for r in rows})
    by_time = {t: [None] * len(locs) for t in times}
    for r in rows:
        i = loc_idx.get(r["kode"])
        if i is None or r["time"] not in by_time:
            continue
        by_time[r["time"]][i] = [r["t"], r["ws"], r["wd"], r["weather"]]

    for t in times:
        arr = by_time[t]
        for i, v in enumerate(arr):
            if v is None:
                arr[i] = [0, 0, 0, ""]

    return {
        "times": times,
        "locs": [[l["kecamatan"], l["desa"], l["lat"], l["lon"]] for l in locs],
        "byTime": by_time,
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Peta Cuaca Nganjuk - BMKG</title>
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin="" />
  <style>
    :root { --bg:#0b1220; --panel:#111827; --panel2:#1f2937; --text:#e5e7eb; --muted:#94a3b8; --border:#334155; }
    * { box-sizing: border-box; }
    body { margin:0; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; background:var(--bg); color:var(--text); }
    .wrap { max-width: 1280px; margin:0 auto; padding: 16px; }
    h1 { margin:0 0 4px; font-size: 28px; }
    .sub { color:var(--muted); font-size: 13px; margin-bottom: 14px; }
    .stats { display:grid; grid-template-columns: repeat(4,minmax(0,1fr)); gap:10px; margin-bottom:14px; }
    .stat { background:var(--panel); border:1px solid var(--border); border-radius:10px; padding:10px 12px; }
    .stat .v { font-size: 20px; font-weight:700; }
    .stat .l { font-size:12px; color:var(--muted); }
    .card { background:var(--panel); border:1px solid var(--border); border-radius:12px; overflow:hidden; }
    .card-h { padding:12px 14px; border-bottom:1px solid var(--border); display:flex; justify-content:space-between; gap:10px; align-items:center; font-weight:600; }
    .card-b { padding:14px; }
    .controls { display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin-bottom:12px; }
    .btn { background:var(--panel2); color:var(--text); border:1px solid var(--border); padding:8px 12px; border-radius:999px; cursor:pointer; font-size:13px; }
    .btn.active { background:#0ea5e9; color:#082f49; border-color:#0ea5e9; font-weight:600; }
    .spacer { flex:1; }
    select { background:var(--panel2); color:var(--text); border:1px solid var(--border); border-radius:8px; padding:7px 10px; font-size:13px; }
    #map { height: 640px; width: 100%; border-radius:10px; border:1px solid var(--border); }
    .legend { margin-top:10px; display:flex; flex-wrap:wrap; gap:10px 14px; align-items:center; color:var(--muted); font-size:12px; }
    .sw { width:12px; height:12px; border-radius:3px; display:inline-block; vertical-align:middle; margin-right:4px; border:1px solid rgba(255,255,255,.15); }
    .note { margin-top:10px; color:var(--muted); font-size:12px; line-height:1.45; }
    .leaflet-popup-content-wrapper, .leaflet-popup-tip { background:#111827; color:#e5e7eb; }
    .leaflet-popup-content { margin:10px 12px; font-size:12px; line-height:1.45; }
    @media (max-width: 800px) { .stats { grid-template-columns: repeat(2, minmax(0,1fr)); } #map { height: 520px; } }
  </style>
</head>
<body>
  <div class="wrap">
    <h1>Peta Cuaca Kabupaten Nganjuk</h1>
    <div class="sub" id="subtitle"></div>
    <div class="stats">
      <div class="stat"><div class="v" id="sAvgT">-</div><div class="l">Rata-rata suhu</div></div>
      <div class="stat"><div class="v" id="sRangeT">-</div><div class="l">Rentang suhu</div></div>
      <div class="stat"><div class="v" id="sAvgW">-</div><div class="l">Rata-rata angin</div></div>
      <div class="stat"><div class="v" id="sMaxW">-</div><div class="l">Angin maksimum</div></div>
    </div>
    <div class="card">
      <div class="card-h">
        <span>Visualisasi Spasial</span>
        <span id="timeLabel" style="color:#94a3b8;font-size:12px;font-weight:400"></span>
      </div>
      <div class="card-b">
        <div class="controls">
          <span style="font-size:13px;color:#94a3b8;font-weight:600">Mode:</span>
          <button class="btn active" id="btnTemp">Suhu (Heatmap)</button>
          <button class="btn" id="btnWind">Kecepatan Angin (Airflow)</button>
          <div class="spacer"></div>
          <label style="font-size:13px;color:#94a3b8">Waktu:
            <select id="timeSel"></select>
          </label>
        </div>
        <div id="map"></div>
        <div class="legend" id="legend"></div>
        <div class="note" id="note"></div>
      </div>
    </div>
  </div>

  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>
  <script src="https://unpkg.com/leaflet.heat@0.2.0/dist/leaflet-heat.js"></script>
  <script>
    const DATA = __DATA__;
    const BOUNDARY = __BOUNDARY__;

    const times = DATA.times;
    const locs = DATA.locs; // [kecamatan, desa, lat, lon]
    const byTime = DATA.byTime;
    let mode = 'temp';
    let timeIdx = 0;
    let heatLayer = null;
    let pointLayer = null;
    let windCanvas = null;
    let windCtx = null;
    let raf = null;
    let particles = [];
    let current = null;

    function lerp(a,b,t){return a+(b-a)*t;}
    function clamp01(x){return Math.max(0,Math.min(1,x));}
    function heatColor(t,minT,maxT){
      const u = clamp01((t-minT)/Math.max(1,maxT-minT));
      const stops = [[37,99,235],[6,182,212],[34,197,94],[234,179,8],[239,68,68]];
      const s=u*(stops.length-1), i=Math.floor(s), f=s-i;
      const a=stops[Math.min(i,stops.length-1)], b=stops[Math.min(i+1,stops.length-1)];
      return `rgb(${Math.round(lerp(a[0],b[0],f))},${Math.round(lerp(a[1],b[1],f))},${Math.round(lerp(a[2],b[2],f))})`;
    }
    function windColor(ws,minW,maxW){
      const u = clamp01((ws-minW)/Math.max(1,maxW-minW));
      const stops = [[148,163,184],[56,189,248],[59,130,246],[168,85,247]];
      const s=u*(stops.length-1), i=Math.floor(s), f=s-i;
      const a=stops[Math.min(i,stops.length-1)], b=stops[Math.min(i+1,stops.length-1)];
      return `rgb(${Math.round(lerp(a[0],b[0],f))},${Math.round(lerp(a[1],b[1],f))},${Math.round(lerp(a[2],b[2],f))})`;
    }

    const map = L.map('map', { preferCanvas: true }).setView([-7.61, 111.93], 11);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '&copy; OpenStreetMap contributors'
    }).addTo(map);

    const boundaryLayer = L.geoJSON(BOUNDARY, {
      style: { color: '#f8fafc', weight: 2, fillColor: '#38bdf8', fillOpacity: 0.04 }
    }).addTo(map);
    try { map.fitBounds(boundaryLayer.getBounds(), { padding: [20,20] }); } catch(e) {}

    function compute() {
      const recs = byTime[times[timeIdx]] || [];
      let tMin=Infinity,tMax=-Infinity,tSum=0,wsMin=Infinity,wsMax=-Infinity,wsSum=0;
      const pts = locs.map((l,i) => {
        const r = recs[i] || [0,0,0,''];
        const t=+r[0], ws=+r[1], wd=+r[2], weather=r[3]||'';
        if (t<tMin) tMin=t; if (t>tMax) tMax=t; tSum+=t;
        if (ws<wsMin) wsMin=ws; if (ws>wsMax) wsMax=ws; wsSum+=ws;
        return { kec:l[0], desa:l[1], lat:l[2], lon:l[3], t, ws, wd, weather };
      });
      const n = pts.length || 1;
      current = { pts, stats: { tMin, tMax, tAvg:tSum/n, wsMin, wsMax, wsAvg:wsSum/n } };
    }

    function renderStats() {
      const s = current.stats;
      document.getElementById('timeLabel').textContent = times[timeIdx] + ' WIB';
      document.getElementById('sAvgT').textContent = s.tAvg.toFixed(1) + '°C';
      document.getElementById('sRangeT').textContent = s.tMin.toFixed(0) + '–' + s.tMax.toFixed(0) + '°C';
      document.getElementById('sAvgW').textContent = s.wsAvg.toFixed(1) + ' km/j';
      document.getElementById('sMaxW').textContent = s.wsMax.toFixed(1) + ' km/j';
    }

    function clearLayers() {
      if (heatLayer) { map.removeLayer(heatLayer); heatLayer = null; }
      if (pointLayer) { map.removeLayer(pointLayer); pointLayer = null; }
      stopWind();
    }

    function renderTemp() {
      clearLayers();
      const { pts, stats } = current;
      const heatData = pts.map(p => {
        const intensity = clamp01((p.t - stats.tMin) / Math.max(1, stats.tMax - stats.tMin));
        return [p.lat, p.lon, 0.25 + intensity * 0.9];
      });
      heatLayer = L.heatLayer(heatData, {
        radius: 22, blur: 18, maxZoom: 13, minOpacity: 0.35,
        gradient: {0.0:'#2563eb', 0.25:'#06b6d4', 0.5:'#22c55e', 0.75:'#eab308', 1.0:'#ef4444'}
      }).addTo(map);

      pointLayer = L.layerGroup(pts.map(p => {
        const c = heatColor(p.t, stats.tMin, stats.tMax);
        return L.circleMarker([p.lat, p.lon], {
          radius: 5, color: c, weight: 1, fillColor: c, fillOpacity: 0.75
        }).bindPopup(`<b>${p.desa}</b>, ${p.kec}<br>Suhu: ${p.t}°C<br>Angin: ${p.ws} km/j<br>Arah: ${p.wd}°<br>Cuaca: ${p.weather || '-'}`);
      })).addTo(map);

      const vals = [stats.tMin, lerp(stats.tMin,stats.tMax,0.25), lerp(stats.tMin,stats.tMax,0.5), lerp(stats.tMin,stats.tMax,0.75), stats.tMax];
      document.getElementById('legend').innerHTML = '<span style="font-weight:600;color:#cbd5e1">Legenda suhu (°C):</span>' +
        vals.map(v => `<span><span class="sw" style="background:${heatColor(v,stats.tMin,stats.tMax)}"></span>${Math.round(v)}°C</span>`).join('');
      document.getElementById('note').textContent = 'Mode heatmap menampilkan sebaran suhu desa/kelurahan pada waktu terpilih. Klik titik untuk detail.';
    }

    function renderWind() {
      clearLayers();
      const { pts, stats } = current;
      pointLayer = L.layerGroup(pts.map(p => {
        const c = windColor(p.ws, stats.wsMin, stats.wsMax);
        const r = 4 + (p.ws / Math.max(1, stats.wsMax)) * 6;
        return L.circleMarker([p.lat, p.lon], {
          radius: r, color: c, weight: 1, fillColor: c, fillOpacity: 0.55
        }).bindPopup(`<b>${p.desa}</b>, ${p.kec}<br>Suhu: ${p.t}°C<br>Angin: ${p.ws} km/j<br>Arah: ${p.wd}°<br>Cuaca: ${p.weather || '-'}`);
      })).addTo(map);

      const vals = [stats.wsMin, lerp(stats.wsMin,stats.wsMax,0.5), stats.wsMax];
      document.getElementById('legend').innerHTML = '<span style="font-weight:600;color:#cbd5e1">Legenda angin (km/j):</span>' +
        vals.map(v => `<span><span class="sw" style="background:${windColor(v,stats.wsMin,stats.wsMax)}"></span>${v.toFixed(1)}</span>`).join('') +
        '<span>Garis bergerak menunjukkan arah aliran angin.</span>';
      document.getElementById('note').textContent = 'Mode airflow menganimasikan partikel mengikuti arah angin (wd_deg, derajat asal diubah ke arah tujuan) dan kecepatan relatif (ws). Basemap memerlukan koneksi internet.';
      startWind();
    }

    function ensureWindCanvas() {
      if (windCanvas) return;
      windCanvas = L.DomUtil.create('canvas', 'wind-overlay');
      windCanvas.style.position = 'absolute';
      windCanvas.style.top = '0';
      windCanvas.style.left = '0';
      windCanvas.style.pointerEvents = 'none';
      windCanvas.style.zIndex = '400';
      map.getPanes().overlayPane.appendChild(windCanvas);
      windCtx = windCanvas.getContext('2d');
      resizeWindCanvas();
      map.on('moveend zoomend resize', () => { resizeWindCanvas(); resetParticles(); });
      map.on('move', drawWindFrame);
    }

    function resizeWindCanvas() {
      if (!windCanvas) return;
      const size = map.getSize();
      const dpr = window.devicePixelRatio || 1;
      windCanvas.width = Math.round(size.x * dpr);
      windCanvas.height = Math.round(size.y * dpr);
      windCanvas.style.width = size.x + 'px';
      windCanvas.style.height = size.y + 'px';
      windCtx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function resetParticles() {
      const size = map.getSize();
      particles = [];
      for (let i = 0; i < 900; i++) {
        particles.push({
          x: Math.random() * size.x,
          y: Math.random() * size.y,
          life: 20 + Math.random() * 50
        });
      }
    }

    function sampleWindAtContainer(x, y) {
      // find nearest weather point in container space (sample subset for performance)
      const pts = current.pts;
      let best = pts[0], bd = Infinity;
      for (let k = 0; k < 50; k++) {
        const p = pts[(Math.random() * pts.length) | 0];
        const cp = map.latLngToContainerPoint([p.lat, p.lon]);
        const dx = cp.x - x, dy = cp.y - y;
        const d = dx*dx + dy*dy;
        if (d < bd) { bd = d; best = p; }
      }
      return best;
    }

    function drawWindFrame() {
      if (!windCtx || mode !== 'wind') return;
      const size = map.getSize();
      windCtx.clearRect(0, 0, size.x, size.y);
    }

    function startWind() {
      ensureWindCanvas();
      resizeWindCanvas();
      resetParticles();
      if (raf) cancelAnimationFrame(raf);
      const size = () => map.getSize();
      function tick() {
        if (mode !== 'wind') return;
        const s = size();
        windCtx.clearRect(0, 0, s.x, s.y);
        windCtx.lineWidth = 1.1;
        for (let i = 0; i < particles.length; i++) {
          const p = particles[i];
          const wf = sampleWindAtContainer(p.x, p.y);
          const dirRad = ((wf.wd + 180) % 360) * Math.PI / 180; // to-direction
          const spd = 0.4 + (wf.ws / Math.max(1, current.stats.wsMax)) * 2.2;
          const nx = p.x + Math.sin(dirRad) * spd;
          const ny = p.y - Math.cos(dirRad) * spd;
          const alpha = Math.max(0, Math.min(0.75, p.life / 50));
          windCtx.globalAlpha = alpha;
          windCtx.strokeStyle = 'rgb(56,189,248)';
          windCtx.beginPath();
          windCtx.moveTo(p.x, p.y);
          windCtx.lineTo(nx, ny);
          windCtx.stroke();
          p.x = nx; p.y = ny; p.life -= 1;
          if (p.life <= 0 || p.x < -10 || p.x > s.x+10 || p.y < -10 || p.y > s.y+10) {
            particles[i] = { x: Math.random()*s.x, y: Math.random()*s.y, life: 20 + Math.random()*50 };
          }
        }
        windCtx.globalAlpha = 1;
        raf = requestAnimationFrame(tick);
      }
      raf = requestAnimationFrame(tick);
    }

    function stopWind() {
      if (raf) { cancelAnimationFrame(raf); raf = null; }
      if (windCtx && windCanvas) {
        const size = map.getSize();
        windCtx.clearRect(0, 0, size.x, size.y);
      }
    }

    function render() {
      compute();
      renderStats();
      if (mode === 'temp') renderTemp(); else renderWind();
    }

    function init() {
      document.getElementById('subtitle').textContent =
        `Heatmap suhu dan animasi aliran angin per desa/kelurahan pada peta asli Kabupaten Nganjuk. Sumber: BMKG (${DATA.locs.length} lokasi, ${times.length} waktu, ${times[0]} – ${times[times.length-1]} WIB).`;
      const sel = document.getElementById('timeSel');
      times.forEach((t, i) => {
        const o = document.createElement('option');
        o.value = String(i);
        o.textContent = t + ' WIB';
        sel.appendChild(o);
      });
      sel.addEventListener('change', e => { timeIdx = +e.target.value; render(); });
      document.getElementById('btnTemp').addEventListener('click', () => {
        mode = 'temp';
        document.getElementById('btnTemp').classList.add('active');
        document.getElementById('btnWind').classList.remove('active');
        render();
      });
      document.getElementById('btnWind').addEventListener('click', () => {
        mode = 'wind';
        document.getElementById('btnWind').classList.add('active');
        document.getElementById('btnTemp').classList.remove('active');
        render();
      });
      render();
    }

    init();
  </script>
</body>
</html>
"""


def build_html(data: dict) -> str:
    html = HTML_TEMPLATE
    html = html.replace("__DATA__", json.dumps(data, separators=(",", ":")))
    html = html.replace("__BOUNDARY__", json.dumps(NGANJUK_BOUNDARY, separators=(",", ":")))
    return html


def main():
    parser = argparse.ArgumentParser(description="Generate Nganjuk weather heatmap + airflow map HTML")
    parser.add_argument("--input", default="cuaca_nganjuk_bmkg.csv", help="Input BMKG CSV file")
    parser.add_argument("--output", default="cuaca_nganjuk_map.html", help="Output HTML file")
    parser.add_argument("--open", action="store_true", help="Open output in default browser")
    args = parser.parse_args()

    base = Path(__file__).resolve().parent
    csv_path = (base / args.input).resolve() if not Path(args.input).is_absolute() else Path(args.input)
    out_path = (base / args.output).resolve() if not Path(args.output).is_absolute() else Path(args.output)

    if not csv_path.exists():
        raise SystemExit(f"File input tidak ditemukan: {csv_path}")

    data = load_weather(csv_path)
    html = build_html(data)
    out_path.write_text(html, encoding="utf-8")
    print(f"OK: peta dibuat -> {out_path}")
    print(f"Lokasi: {len(data['locs'])}, Waktu: {len(data['times'])}")
    print("Buka file HTML di browser. Basemap OpenStreetMap membutuhkan koneksi internet.")

    if args.open:
        webbrowser.open(out_path.as_uri())


if __name__ == "__main__":
    main()
