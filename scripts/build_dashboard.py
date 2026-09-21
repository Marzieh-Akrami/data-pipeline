"""Render a self-contained HTML dashboard from the warehouse.

No web server and no CDN: the data is embedded as JSON and the charts are drawn
with a little inline canvas code, so the single .html file can be opened (or
shipped) anywhere.

    python scripts/build_dashboard.py
"""
from __future__ import annotations

import json
from pathlib import Path

from pipeline.config import WAREHOUSE
from pipeline.load import connect
from pipeline.report import anomaly_days, daily_series, monthly_summary, run_history

OUT = Path(__file__).resolve().parents[1] / "dashboard" / "index.html"

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Weather Analytics Dashboard</title>
<style>
  :root { --bg:#0d1117; --panel:#151b23; --line:#232c38; --ink:#e8eef5; --muted:#8496a8;
          --a:#5bc0eb; --a2:#f2b544; --a3:#e0567a; }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--ink); font:15px/1.6 "Segoe UI",system-ui,sans-serif; }
  header { padding:22px 28px; border-bottom:1px solid var(--line); display:flex; justify-content:space-between; align-items:baseline; }
  h1 { font-size:19px; margin:0; }
  .sub { color:var(--muted); font-size:13px; }
  main { padding:22px 28px; display:grid; gap:20px; grid-template-columns:repeat(2,1fr); }
  .card { background:var(--panel); border:1px solid var(--line); border-radius:14px; padding:18px; }
  .card.wide { grid-column:1 / -1; }
  h2 { font-size:13px; text-transform:uppercase; letter-spacing:.6px; color:var(--muted); margin:0 0 14px; }
  .kpis { display:grid; grid-template-columns:repeat(4,1fr); gap:14px; }
  .kpi { background:var(--panel); border:1px solid var(--line); border-radius:14px; padding:16px 18px; }
  .kpi .n { font-size:26px; font-weight:700; }
  .kpi .l { color:var(--muted); font-size:12px; text-transform:uppercase; letter-spacing:.5px; }
  canvas { width:100%; display:block; }
  table { width:100%; border-collapse:collapse; font-size:14px; }
  th, td { text-align:left; padding:8px 6px; border-bottom:1px solid var(--line); }
  th { color:var(--muted); font-weight:500; font-size:12px; text-transform:uppercase; }
  .pill { padding:1px 8px; border-radius:20px; border:1px solid var(--line); font-size:12px; }
  .pill.ok { color:#7ee0b8; border-color:#24564b; }
  .pill.failed { color:#e0567a; border-color:#5a2530; }
  @media (max-width:820px){ main { grid-template-columns:1fr; } .kpis { grid-template-columns:repeat(2,1fr); } }
</style>
</head>
<body>
<header>
  <div><h1>Weather Analytics Dashboard</h1>
  <div class="sub">Generated from the SQLite warehouse by <code>scripts/build_dashboard.py</code> · __GENERATED__</div></div>
  <div class="sub">Source: __SOURCE__</div>
</header>
<main>
  <section class="kpis" id="kpis"></section>
  <section class="card wide"><h2>Daily temperature &amp; 7-day average</h2><canvas id="series" height="220"></canvas></section>
  <section class="card"><h2>Monthly average temperature (°C)</h2><canvas id="months" height="220"></canvas></section>
  <section class="card"><h2>Monthly precipitation (mm)</h2><canvas id="precip" height="220"></canvas></section>
  <section class="card wide"><h2>Pipeline runs</h2><div id="runs"></div></section>
</main>
<script>
const DATA = __DATA__;
const $ = (id) => document.getElementById(id);
const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();

function drawLine(canvas, points, opts) {
  const ctx = canvas.getContext('2d');
  const W = canvas.width = canvas.clientWidth * devicePixelRatio;
  const H = canvas.height = (opts.height || 220) * devicePixelRatio;
  ctx.clearRect(0, 0, W, H);
  const pad = 34 * devicePixelRatio;
  const vals = points.map(p => p.y);
  const min = Math.min(...vals), max = Math.max(...vals);
  const sx = (i) => pad + (i / Math.max(1, points.length - 1)) * (W - pad * 2);
  const sy = (y) => H - pad - ((y - min) / Math.max(1e-9, max - min)) * (H - pad * 2);
  ctx.strokeStyle = css('--line'); ctx.lineWidth = devicePixelRatio;
  for (let g = 0; g <= 4; g++) { const y = pad + g * (H - pad*2)/4; ctx.beginPath(); ctx.moveTo(pad, y); ctx.lineTo(W-pad, y); ctx.stroke(); }
  ctx.fillStyle = css('--muted'); ctx.font = `${11*devicePixelRatio}px system-ui`;
  ctx.fillText(max.toFixed(1), 4, pad); ctx.fillText(min.toFixed(1), 4, H - pad + 4);
  ctx.beginPath();
  points.forEach((p, i) => { const x = sx(i), y = sy(p.y); i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); });
  ctx.strokeStyle = opts.color || css('--a'); ctx.lineWidth = (opts.width || 2) * devicePixelRatio; ctx.stroke();
}

function drawBars(canvas, bars, opts) {
  const ctx = canvas.getContext('2d');
  const W = canvas.width = canvas.clientWidth * devicePixelRatio;
  const H = canvas.height = (opts.height || 220) * devicePixelRatio;
  ctx.clearRect(0, 0, W, H);
  const pad = 34 * devicePixelRatio;
  const max = Math.max(...bars.map(b => b.y), 1);
  const bw = (W - pad * 2) / bars.length;
  ctx.fillStyle = css('--muted'); ctx.font = `${10*devicePixelRatio}px system-ui`;
  bars.forEach((b, i) => {
    const h = (b.y / max) * (H - pad * 2);
    const x = pad + i * bw + bw * 0.15, y = H - pad - h;
    ctx.fillStyle = opts.color || css('--a2');
    ctx.fillRect(x, y, bw * 0.7, h);
    ctx.fillStyle = css('--muted');
    ctx.fillText(b.label, x, H - pad + 14 * devicePixelRatio);
  });
}

const t = DATA.totals;
$('kpis').innerHTML = [
  ['Days loaded', t.days.toLocaleString()],
  ['Avg temperature', t.avg_temp + ' °C'],
  ['Anomaly days', t.anomalies],
  ['Pipeline runs', t.runs],
].map(([l, n]) => `<div class="kpi"><div class="n">${n}</div><div class="l">${l}</div></div>`).join('');

drawLine($('series'), DATA.series.map(d => ({ x: d.date, y: d.temp_c })), { color: css('--a'), width: 1.5 });
drawLine($('series'), DATA.series.map(d => ({ x: d.date, y: d.temp_c_ma7 })), { color: css('--a3'), width: 2.5, height: 220 });
drawBars($('months'), DATA.months.map(m => ({ label: m.label, y: m.avg_temp })), { color: css('--a2') });
drawBars($('precip'), DATA.months.map(m => ({ label: m.label, y: m.total_precip })), { color: css('--a') });

$('runs').innerHTML = '<table><thead><tr><th>Source</th><th>Started</th><th>Extracted</th><th>Valid</th><th>Rejected</th><th>Loaded</th><th>Status</th></tr></thead><tbody>'
  + DATA.runs.map(r => `<tr><td>${r.source}</td><td>${r.started_at.slice(0,19)}</td><td>${r.extracted}</td><td>${r.valid}</td><td>${r.rejected}</td><td>${r.loaded}</td><td><span class="pill ${r.status}">${r.status}</span></td></tr>`).join('')
  + '</tbody></table>';
</script>
</body>
</html>
"""


def build(warehouse=WAREHOUSE) -> Path:
    conn = connect(warehouse)
    series = daily_series(conn)
    months = monthly_summary(conn)
    runs = run_history(conn)
    anomalies = anomaly_days(conn, limit=50)

    import pandas as pd

    totals = {
        "days": int(len(series)),
        "avg_temp": round(float(series["temp_c"].mean()), 1) if len(series) else 0,
        "anomalies": int(len(anomalies)),
        "runs": int(len(runs)),
    }
    data = {
        "totals": totals,
        "series": [
            {"date": r.date, "temp_c": r.temp_c, "temp_c_ma7": r.temp_c_ma7}
            for r in series.itertuples(index=False)
        ],
        "months": [
            {"label": f"{int(m.year)}-{int(m.month):02d}", "avg_temp": m.avg_temp, "total_precip": m.total_precip}
            for m in months.itertuples(index=False)
        ],
        "runs": runs.to_dict(orient="records"),
    }
    conn.close()

    from datetime import datetime, timezone
    html = (TEMPLATE
            .replace("__DATA__", json.dumps(data))
            .replace("__GENERATED__", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))
            .replace("__SOURCE__", runs.iloc[0]["source"] if len(runs) else "n/a"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    return OUT


if __name__ == "__main__":
    path = build()
    print(f"wrote {path}")
