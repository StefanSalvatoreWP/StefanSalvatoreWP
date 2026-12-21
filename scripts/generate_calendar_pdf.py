"""Generate Seasonal_Animation_Calendar.pdf directly from config/seasonal_events.json."""

from __future__ import annotations

import argparse
import html
import shutil
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from seasonal_core import (  # noqa: E402
    ROOT_DIR,
    active_span_for_date,
    build_schedule,
    event_dates_for_year,
    find_next_transition,
    load_config,
    local_today,
    resolve_event,
)
from svg_builder import render_mini_preview_svg  # noqa: E402

BROWSER_CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
]

PARTICLE_LABELS = {
    "doom_embers": "Hex Sigils & Emerald Embers",
    "snow_stars": "Snowflakes & Golden Stars",
    "fireworks": "Radial Firework Bursts",
    "snow": "Drifting Ice Crystals",
    "lanterns": "Floating Sky Lanterns",
    "hearts": "Neon Heart Pulses",
    "petals": "Cherry Blossom Petals",
    "prism_orbs": "Pastel Prism Rings",
    "aurora": "Bioluminescent Aurora Waves",
    "solar_motes": "Solar Plasma Motes",
    "sun_sparks": "8-Ray Sun & Tri-Color Sparks",
    "embers": "Warm Rising Copper Embers",
    "haunted_orbs": "Haunted Violet & Slime Orbs",
    "diya_sparks": "Mandala Rings & Diya Sparks",
    "data_streaks": "Cyber Data Streaks",
}


def _esc(val: str) -> str:
    return html.escape(val, quote=True)


def _fmt_date(d: date) -> str:
    return f"{d.strftime('%b')} {d.day:02d}, {d.year}"


def _fmt_short(d: date) -> str:
    return f"{d.strftime('%b')} {d.day:02d}"


def _find_browser() -> str:
    for candidate in BROWSER_CANDIDATES:
        if Path(candidate).is_file():
            return candidate
    for binary in ("msedge", "microsoft-edge", "google-chrome", "chromium", "chromium-browser"):
        found = shutil.which(binary)
        if found:
            return found
    raise FileNotFoundError("No Chromium/Edge executable found for PDF export.")


def _rule_summary(event: dict) -> str:
    rule = event["rule"]
    t = rule["type"]
    if t == "fixed":
        return f"Fixed ({event['date_label']})"
    if t == "movable_map":
        return "Movable (2026–2030 map)"
    if t == "easter_window":
        return "Algorithmic (Good Fri – Easter Mon)"
    if t == "nth_weekday":
        return "Algorithmic (4th Thu–Sat of Nov)"
    return "Fallback (unclaimed dates)"


def _build_timeline_bar(config: dict, year: int) -> str:
    start = date(year, 1, 1)
    end = date(year, 12, 31)
    total_days = (end - start).days + 1
    segments = build_schedule(config, start, end)

    slices = []
    for seg in segments:
        pct = seg.days / total_days * 100.0
        col = seg.event["palette"]["primary"]
        title = _esc(f"{seg.event['name']}: {_fmt_short(seg.start)} – {_fmt_short(seg.end)} ({seg.days}d)")
        slices.append(
            f'<div class="tl-seg" style="width:{pct:.3f}%; background:{col};" title="{title}"></div>'
        )
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    labels = "".join(f'<span>{m}</span>' for m in months)
    return (
        f'<div class="tl-wrap">'
        f'<div class="tl-bar">{"".join(slices)}</div>'
        f'<div class="tl-months">{labels}</div>'
        f'</div>'
    )


def _build_schedule_rows(config: dict, start_year: int) -> str:
    # Full 12-month cycle starting Dec 18 of start_year (Doomsday!) through Dec 17 next year
    cycle_start = date(start_year, 12, 18)
    cycle_end = date(start_year + 1, 12, 17)
    segments = build_schedule(config, cycle_start, cycle_end)
    rows = []
    for idx, seg in enumerate(segments):
        ev = seg.event
        p = ev["palette"]
        nxt_ev = segments[(idx + 1) % len(segments)].event
        nxt_date = seg.end + timedelta(days=1)
        swatches = "".join(
            f'<span class="swatch" style="background:{p[k]};" title="{p[k]}"></span>'
            for k in ("primary", "secondary", "accent")
        )
        is_doomsday = idx == 0
        row_cls = ' class="active-row"' if is_doomsday else ""
        active_pill = '<span class="pill-active">ACTIVE</span>' if is_doomsday else ""
        rows.append(
            f'<tr{row_cls}>'
            f'<td class="mono nowrap">{_fmt_date(seg.start)}</td>'
            f'<td class="mono nowrap">{_fmt_date(seg.end)}</td>'
            f'<td class="center mono">{seg.days}d</td>'
            f'<td class="nowrap"><strong>{_esc(ev["name"])}</strong> {active_pill} <span class="muted tiny">· P{ev["priority"]}</span></td>'
            f'<td class="nowrap">{swatches}<span class="mono tiny muted">{p["primary"]} / {p["secondary"]}</span></td>'
            f'<td class="small nowrap">{_esc(PARTICLE_LABELS.get(ev["particle_style"], ev["particle_style"]))}</td>'
            f'<td class="small nowrap"><span style="color:{nxt_ev["palette"]["primary"]}; font-weight:700;">●</span> {_esc(nxt_ev["short_name"])} <span class="mono tiny muted">({_fmt_short(nxt_date)})</span></td>'
            f'</tr>'
        )
    return "\n".join(rows)


def _build_event_index_rows(config: dict) -> str:
    rows = []
    for ev in config["events"]:
        p = ev["palette"]
        swatches = "".join(
            f'<span class="swatch" style="background:{p[k]};" title="{p[k]}"></span>'
            for k in ("primary", "secondary", "accent")
        )
        rows.append(
            f'<tr>'
            f'<td class="nowrap"><strong>{_esc(ev["name"])}</strong></td>'
            f'<td class="small nowrap muted">{_esc(ev["category"])}</td>'
            f'<td class="mono small nowrap">{_esc(_rule_summary(ev))}</td>'
            f'<td class="center mono small">P{ev["priority"]}</td>'
            f'<td class="nowrap">{swatches}<span class="mono tiny muted">{p["primary"]}</span></td>'
            f'<td class="small nowrap">{_esc(PARTICLE_LABELS.get(ev["particle_style"], ev["particle_style"]))}</td>'
            f'</tr>'
        )
    return "\n".join(rows)


def _build_theme_cards(events: list[dict]) -> str:
    cards = []
    for ev in events:
        p = ev["palette"]
        mini_svg = render_mini_preview_svg(ev)
        swatches = "".join(
            f'<div class="hex-chip"><span class="swatch-lg" style="background:{p[k]};"></span><span class="mono tiny">{p[k]}</span></div>'
            for k in ("primary", "secondary", "accent", "bg_deep")
        )
        cards.append(
            f'<div class="theme-card" style="border-top: 3px solid {p["primary"]};">'
            f'<div class="card-head">'
            f'<div><div class="card-title">{_esc(ev["name"])}</div>'
            f'<div class="mono tiny muted nowrap">{_esc(ev["date_label"])} · P{ev["priority"]}</div></div>'
            f'<div class="card-badge" style="color:{p["bg_deep"]}; background:{p["primary"]};">{_esc(ev["badge_label"])}</div>'
            f'</div>'
            f'<div class="mini-preview">{mini_svg}</div>'
            f'<p class="card-desc">{_esc(ev["description"])}</p>'
            f'<div class="card-meta">'
            f'<span><strong>FX:</strong> {_esc(PARTICLE_LABELS.get(ev["particle_style"], ev["particle_style"]))}</span>'
            f'<span><strong>Speed:</strong> Bolt {ev["bolt_speed_s"]}s / Edge {ev["edge_speed_s"]}s</span>'
            f'<span><strong>Stats Theme:</strong> {_esc(ev["summary_card_theme"])}</span>'
            f'</div>'
            f'<div class="swatch-row">{swatches}</div>'
            f'</div>'
        )
    return "\n".join(cards)


def _build_movable_table(config: dict) -> str:
    years = [2026, 2027, 2028, 2029, 2030]
    movable_events = [
        ev for ev in config["events"]
        if ev["rule"]["type"] in ("movable_map", "easter_window", "nth_weekday")
    ]
    rows = []
    for ev in movable_events:
        cells = []
        for yr in years:
            spans = event_dates_for_year(ev, yr)
            if spans:
                s, e = spans[0]
                cells.append(f'<td class="mono small center">{_fmt_short(s)} – {_fmt_short(e)}</td>')
            else:
                cells.append('<td class="muted center">—</td>')
        rows.append(
            f'<tr>'
            f'<td><span class="dot" style="background:{ev["palette"]["primary"]};"></span><strong>{_esc(ev["name"])}</strong><br/><span class="tiny muted">{_esc(_rule_summary(ev))}</span></td>'
            f'{"".join(cells)}'
            f'</tr>'
        )
    return "\n".join(rows)


def build_html(config: dict, as_of: date) -> str:
    meta = config["meta"]
    active = resolve_event(config, as_of)
    span = active_span_for_date(config, as_of, active["id"])
    next_date, next_ev = find_next_transition(config, as_of, active["id"])
    p = active["palette"]
    cycle_year = as_of.year if (as_of.month, as_of.day) >= (12, 18) else as_of.year - 1

    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>{_esc(meta["profile_name"])} — Seasonal Lightning Animation Calendar</title>
<style>
  @page {{
    size: A4 landscape;
    margin: 10mm 12mm 10mm 12mm;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
    color: #0f172a;
    background: #ffffff;
    font-size: 9.5pt;
    line-height: 1.42;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  .mono {{ font-family: 'Cascadia Code', 'Fira Code', Consolas, monospace; }}
  .small {{ font-size: 8.2pt; }}
  .tiny {{ font-size: 7.3pt; }}
  .muted {{ color: #475569; }}
  .center {{ text-align: center; }}
  .nowrap {{ white-space: nowrap; }}
  .page-break {{ page-break-before: always; }}

  /* Cover Hero */
  .hero {{
    background: linear-gradient(135deg, {p["bg_deep"]} 0%, {p["bg_mid"]} 55%, #07120e 100%);
    color: #f8fafc;
    border-radius: 14px;
    padding: 13px 20px;
    border: 2px solid {p["primary"]};
    position: relative;
    overflow: hidden;
    margin-bottom: 8px;
  }}
  .hero-kicker {{
    display: inline-block;
    font-size: 7.8pt;
    font-weight: 700;
    letter-spacing: 1.4px;
    text-transform: uppercase;
    color: {p["primary"]};
    background: rgba(0,0,0,0.42);
    border: 1px solid {p["primary"]};
    border-radius: 999px;
    padding: 3px 10px;
    margin-bottom: 8px;
  }}
  .hero h1 {{
    margin: 2px 0 4px 0;
    font-size: 21pt;
    letter-spacing: -0.3px;
    color: #ffffff;
  }}
  .hero p {{
    margin: 0;
    color: #cbd5e1;
    font-size: 9.5pt;
    max-width: 780px;
  }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
    margin-top: 10px;
  }}
  .kpi {{
    background: rgba(255,255,255,0.06);
    border: 1px solid rgba(255,255,255,0.16);
    border-radius: 8px;
    padding: 8px 11px;
  }}
  .kpi-label {{
    font-size: 6.9pt;
    text-transform: uppercase;
    letter-spacing: 1px;
    color: #94a3b8;
  }}
  .kpi-val {{
    font-size: 10.2pt;
    font-weight: 700;
    color: #ffffff;
    margin-top: 2px;
  }}

  h2 {{
    font-size: 11.4pt;
    margin: 9px 0 4px 0;
    padding-bottom: 3px;
    border-bottom: 2px solid #0f172a;
    display: flex;
    justify-content: space-between;
    align-items: baseline;
  }}
  h2 span.sub {{
    font-size: 8pt;
    font-weight: 600;
    color: #64748b;
  }}

  /* Timeline */
  .tl-wrap {{
    margin: 6px 0 12px 0;
  }}
  .tl-bar {{
    display: flex;
    width: 100%;
    height: 18px;
    border-radius: 6px;
    overflow: hidden;
    border: 1px solid #cbd5e1;
  }}
  .tl-seg {{ height: 100%; }}
  .tl-months {{
    display: grid;
    grid-template-columns: repeat(12, 1fr);
    font-size: 7.4pt;
    color: #475569;
    font-weight: 600;
    margin-top: 3px;
    text-align: center;
  }}

  /* Tables */
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 8.2pt;
  }}
  th {{
    background: #0f172a;
    color: #f8fafc;
    text-align: left;
    padding: 5px 7px;
    font-size: 7.4pt;
    letter-spacing: 0.4px;
    text-transform: uppercase;
  }}
  td {{
    padding: 2.8px 6px;
    border-bottom: 1px solid #e2e8f0;
    vertical-align: middle;
  }}
  table.index-tbl td {{
    padding: 2.1px 6px;
    font-size: 7.7pt;
  }}
  tr:nth-child(even) td {{ background: #f8fafc; }}
  tr.active-row td {{
    background: #ecfdf5 !important;
    border-top: 1.5px solid {p["accent"]};
    border-bottom: 1.5px solid {p["accent"]};
  }}
  .pill-active {{
    display: inline-block;
    font-size: 6.5pt;
    font-weight: 800;
    color: #052e16;
    background: #4ade80;
    border-radius: 999px;
    padding: 1px 6px;
    margin-left: 4px;
    vertical-align: middle;
  }}
  .swatch {{
    display: inline-block;
    width: 11px;
    height: 11px;
    border-radius: 3px;
    border: 1px solid rgba(15,23,42,0.22);
    margin-right: 3px;
    vertical-align: middle;
  }}
  .dot {{
    display: inline-block;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    margin-right: 5px;
    vertical-align: middle;
  }}

  /* Theme Cards */
  .card-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 9px;
    margin-top: 6px;
  }}
  .theme-card {{
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    padding: 8px 9px;
    background: #ffffff;
    page-break-inside: avoid;
  }}
  .card-head {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 4px;
    margin-bottom: 5px;
  }}
  .card-title {{
    font-size: 8.0pt;
    font-weight: 800;
    color: #0f172a;
    line-height: 1.18;
  }}
  .card-badge {{
    font-size: 5.9pt;
    font-weight: 800;
    letter-spacing: 0.4px;
    border-radius: 4px;
    padding: 2px 4px;
    white-space: nowrap;
  }}
  .mini-preview svg {{
    width: 100%;
    height: auto;
    display: block;
    border-radius: 6px;
  }}
  .card-desc {{
    margin: 5px 0 5px 0;
    font-size: 7.2pt;
    color: #334155;
    line-height: 1.32;
  }}
  .card-meta {{
    display: flex;
    flex-direction: column;
    gap: 1.5px;
    font-size: 6.9pt;
    color: #475569;
    border-top: 1px dashed #cbd5e1;
    padding-top: 4px;
    margin-bottom: 5px;
  }}
  .swatch-row {{
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 3px;
  }}
  .hex-chip {{
    display: flex;
    align-items: center;
    gap: 4px;
    background: #f1f5f9;
    border-radius: 4px;
    padding: 1.5px 4px;
  }}
  .swatch-lg {{
    width: 9px;
    height: 9px;
    border-radius: 2px;
    border: 1px solid rgba(15,23,42,0.2);
    flex-shrink: 0;
  }}

  /* Ops Box */
  .ops-grid {{
    display: grid;
    grid-template-columns: 1.15fr 1fr;
    gap: 12px;
    margin-top: 10px;
  }}
  .ops-box {{
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    padding: 10px 12px;
    background: #f8fafc;
    page-break-inside: avoid;
  }}
  .ops-box h3 {{
    margin: 0 0 5px 0;
    font-size: 9.2pt;
    color: #0f172a;
  }}
  .ops-box ul {{
    margin: 0;
    padding-left: 16px;
    font-size: 8pt;
    color: #334155;
  }}
  .ops-box li {{ margin-bottom: 3px; }}
  code {{
    background: #e2e8f0;
    padding: 1px 4px;
    border-radius: 3px;
    font-family: 'Cascadia Code', Consolas, monospace;
    font-size: 7.4pt;
  }}
  .foot {{
    margin-top: 10px;
    font-size: 7.3pt;
    color: #64748b;
    display: flex;
    justify-content: space-between;
    border-top: 1px solid #e2e8f0;
    padding-top: 5px;
  }}
</style>
</head>
<body>
  <!-- PAGE 1: OVERVIEW & FULL TIMELINE -->
  <div class="hero">
    <div class="hero-kicker">● ACTIVE TODAY: {_esc(active["name"])} · {_fmt_short(span[0])} – {_fmt_short(span[1])}</div>
    <h1>{_esc(meta["profile_name"])} — Seasonal Lightning Animation Calendar</h1>
    <p>Complete reference of automated SVG lightning themes, animated edge-line beams, seasonal particle motifs, exact date windows, and upcoming transitions for <strong>{_esc(meta["github_username"])}/README.md</strong>.</p>
    <div class="kpi-grid">
      <div class="kpi">
        <div class="kpi-label">Generated On</div>
        <div class="kpi-val mono">{_fmt_date(as_of)}</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Next Automatic Switch</div>
        <div class="kpi-val">{_esc(next_ev["short_name"])} ({_fmt_short(next_date)})</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Total Seasonal Themes</div>
        <div class="kpi-val">{len(config["events"])} Themes (Full 365d)</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Automation Schedule</div>
        <div class="kpi-val mono">{_esc(meta["cron_local_label"])}</div>
      </div>
    </div>
  </div>

  <h2>Annual Animation Strip ({cycle_year + 1}) <span class="sub">Color-coded by Primary Lightning Color (Resolved Priority Order)</span></h2>
  {_build_timeline_bar(config, cycle_year + 1)}

  <h2>Seasonal Theme Index ({len(config["events"])} Themes) <span class="sub">Rules, Priorities, Primary Colors &amp; Particle Motifs</span></h2>
  <table class="small index-tbl">
    <thead>
      <tr>
        <th>Theme Name</th>
        <th>Category</th>
        <th>Schedule Rule</th>
        <th class="center">Priority</th>
        <th>Palette</th>
        <th>Animated FX Motif</th>
      </tr>
    </thead>
    <tbody>
      {_build_event_index_rows(config)}
    </tbody>
  </table>
  <div class="foot">
    <span>Source of Truth: <code>config/seasonal_events.json</code></span>
    <span>Precedence: Priority 110 (Movable Festivals) &gt; 100 (Major/Special Holidays) &gt; 50 (Seasons) &gt; 10 (Cyber Storm Fallback)</span>
    <span>Page 1 / 5</span>
  </div>

  <!-- PAGE 2: COMPLETE DAY-BY-DAY CHANGE SCHEDULE -->
  <div class="page-break"></div>
  <h2>Complete Transition Schedule ({cycle_year}–{cycle_year + 1} Cycle) <span class="sub">All Automatic Date Switches Starting from Doomsday Celebration (Active Dec 21, 2026)</span></h2>
  <table class="small">
    <thead>
      <tr>
        <th>Start Date</th>
        <th>End Date</th>
        <th class="center">Days</th>
        <th>Event Theme &amp; Priority</th>
        <th>Lightning Palette</th>
        <th>Animated FX Motif</th>
        <th>Switches To</th>
      </tr>
    </thead>
    <tbody>
      {_build_schedule_rows(config, cycle_year)}
    </tbody>
  </table>
  <div class="foot">
    <span>Daily Check: <code>5 16 * * *</code> UTC (00:05 Asia/Manila UTC+8) via GitHub Actions</span>
    <span>Active cycle covers Dec 18, {cycle_year} – Dec 17, {cycle_year + 1} (365 consecutive days, zero gaps)</span>
    <span>Page 2 / 5</span>
  </div>

  <!-- PAGE 3: THEME CARD SHOWCASE (1-8) -->
  <div class="page-break"></div>
  <h2>Theme &amp; Lightning Showcase (1–8 of {len(config["events"])}) <span class="sub">Live Color Swatches, Edge Beams &amp; Mini Lightning Previews</span></h2>
  <div class="card-grid">
    {_build_theme_cards(config["events"][:8])}
  </div>
  <div class="foot">
    <span>All SVG animations run pure CSS <code>@keyframes</code> inside <code>&lt;img src="./assets/*.svg"&gt;</code> — zero JS, 100% GitHub README compatible.</span>
    <span>Page 3 / 5</span>
  </div>

  <!-- PAGE 4: THEME CARD SHOWCASE (9-16) -->
  <div class="page-break"></div>
  <h2>Theme &amp; Lightning Showcase (9–{len(config["events"])} of {len(config["events"])}) <span class="sub">Live Color Swatches, Edge Beams &amp; Mini Lightning Previews</span></h2>
  <div class="card-grid">
    {_build_theme_cards(config["events"][8:])}
  </div>
  <div class="foot">
    <span>All SVG animations run pure CSS <code>@keyframes</code> inside <code>&lt;img src="./assets/*.svg"&gt;</code> — zero JS, 100% GitHub README compatible.</span>
    <span>Page 4 / 5</span>
  </div>

  <!-- PAGE 5: MOVABLE DATES (2026-2030) & AUTOMATION GUIDE -->
  <div class="page-break"></div>
  <h2>Movable Festival Dates Reference (2026–2030) <span class="sub">Automatically Selected in Asia/Manila (UTC+8)</span></h2>
  <table>
    <thead>
      <tr>
        <th style="width:26%;">Festival &amp; Rule</th>
        <th class="center">2026</th>
        <th class="center">2027</th>
        <th class="center">2028</th>
        <th class="center">2029</th>
        <th class="center">2030</th>
      </tr>
    </thead>
    <tbody>
      {_build_movable_table(config)}
    </tbody>
  </table>

  <div class="ops-grid">
    <div class="ops-box">
      <h3>How Automatic Switching Works</h3>
      <ul>
        <li><strong>Workflow:</strong> <code>.github/workflows/seasonal-theme.yml</code> runs automatically every day at <code>5 16 * * *</code> UTC (<strong>00:05 PHT / UTC+8</strong>).</li>
        <li><strong>Zero-dependency generator:</strong> <code>scripts/update_theme.py</code> resolves the active theme for the current Manila date, regenerates all 10 animated SVG assets in <code>assets/</code>, and updates dynamic URLs in <code>README.md</code> (typing SVG, badges, summary cards, streak card, footer).</li>
        <li><strong>Safe commits:</strong> The workflow commits and pushes only when <code>README.md</code> or <code>assets/</code> actually change (e.g., on transition dates).</li>
        <li><strong>Overlap rule:</strong> Higher priority wins automatically; alphabetical ID breaks ties. Note: in 2029, Lunar New Year (P110) overlaps Valentine's (P100), so Lunar New Year takes priority Feb 12–16.</li>
        <li><strong>2031+ note:</strong> Easter and Gratitude Gold compute forever; update <code>movable_map.ranges</code> in <code>config/seasonal_events.json</code> for Lunar New Year &amp; Diwali beyond 2030.</li>
      </ul>
    </div>
    <div class="ops-box">
      <h3>Manual Preview &amp; Local CLI Commands</h3>
      <ul>
        <li><strong>Check active theme for today:</strong><br/><code>python scripts/update_theme.py --check</code></li>
        <li><strong>Preview any specific event instantly:</strong><br/><code>python scripts/update_theme.py --event christmas</code></li>
        <li><strong>Simulate any calendar date:</strong><br/><code>python scripts/update_theme.py --date 2027-02-06</code></li>
        <li><strong>Trigger via GitHub Actions UI:</strong><br/>Actions → <em>Seasonal Lightning README Theme</em> → <em>Run workflow</em> (supports optional <code>event_id</code> or <code>date_override</code>).</li>
        <li><strong>Regenerate this PDF after editing JSON:</strong><br/><code>python scripts/generate_calendar_pdf.py</code></li>
      </ul>
    </div>
  </div>

  <div class="ops-box" style="margin-top:12px;">
    <h3>Generated Animated SVG Assets (10 Files in <code>assets/</code>)</h3>
    <ul>
      <li><code>hero-banner.svg</code> (1200×320): Obsidian backdrop, cyber grid, dual chasing neon edge beams, 6 jagged lightning bolts, corner L-brackets, seasonal particle system, active event pill &amp; tagline.</li>
      <li><code>status-strip.svg</code> (1200×70): Live telemetry strip showing current active event window, 4 hex color swatches, next upcoming event with countdown, and auto-switch schedule.</li>
      <li><code>edge-divider.svg</code> (1200×44): Opposite-traveling lightning conduit pulses, jagged side arcs, and glowing center diamond bolt emblem between sections.</li>
      <li><code>edge-rail-top.svg</code> / <code>edge-rail-bottom.svg</code> (1200×16): High-voltage animated neon rails framing the Coding Bot GIF and Top Projects showcase.</li>
      <li><code>section-about.svg</code>, <code>section-stack.svg</code>, <code>section-projects.svg</code>, <code>section-stats.svg</code> (1200×62): Cyber HUD section headers with chasing bottom edge beam and flickering bolt glyph.</li>
      <li><code>footer-banner.svg</code> (1200×126): Obsidian wave footer with animated glowing crest, side corner lightning bolts, and seasonal edition signature.</li>
    </ul>
  </div>

  <div class="foot">
    <span>{_esc(meta["profile_name"])} GitHub Profile README System · Automated Seasonal Lightning Engine</span>
    <span>Generated from live config on {_fmt_date(as_of)}</span>
    <span>Page 5 / 5</span>
  </div>
</body>
</html>'''


def export_pdf(html_content: str, output_path: Path) -> None:
    browser = _find_browser()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="seasonal_pdf_") as tmp:
        html_path = Path(tmp) / "calendar.html"
        html_path.write_text(html_content, encoding="utf-8")
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            f"--print-to-pdf={output_path.resolve()}",
            html_path.resolve().as_uri(),
        ]
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    if not output_path.is_file() or output_path.stat().st_size == 0:
        raise RuntimeError(f"PDF export failed: {output_path} missing or empty")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Seasonal_Animation_Calendar.pdf.")
    parser.add_argument("--date", help="Reference date (YYYY-MM-DD); defaults to Asia/Manila today.")
    parser.add_argument(
        "--output",
        default=str(ROOT_DIR / "Seasonal_Animation_Calendar.pdf"),
        help="Destination PDF file path.",
    )
    args = parser.parse_args()

    config = load_config()
    as_of = date.fromisoformat(args.date) if args.date else local_today(config)
    html_content = build_html(config, as_of)
    out = Path(args.output)
    export_pdf(html_content, out)
    print(f"Generated PDF: {out} ({out.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
